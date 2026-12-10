@file:Suppress("DEPRECATION")
@file:SuppressLint("PrivateApi", "DiscouragedPrivateApi")

package la.shiro.agent

import android.annotation.SuppressLint
import android.app.UiAutomation
import android.graphics.Point
import android.graphics.Rect
import android.hardware.display.DisplayManagerGlobal
import android.view.accessibility.AccessibilityNodeInfo
import android.view.accessibility.AccessibilityWindowInfo
import android.util.Xml
import org.xmlpull.v1.XmlSerializer
import java.io.StringWriter

class UiHierarchy(private val uiAutomation: UiAutomation) {

    private val dumpLock = Any()
    private var serviceConfigured: Boolean = false
    private var windowsEnabled: Boolean = false

    // allWindows=false dumps the active window only, in the original <hierarchy><node> shape.
    // allWindows=true dumps every interactive window (app, IME, system bars, overlays), each
    // tree wrapped in a <window> element, top-most first.
    fun dump(compressed: Boolean, allWindows: Boolean = false): String {
        synchronized(dumpLock) {
            configureServiceLocked(allWindows)
            val display = DisplayManagerGlobal.getInstance().getRealDisplay(0)
            val rotation: Int = display.rotation
            val size = Point()
            display.getRealSize(size)
            if (allWindows) {
                return buildWindowsXml(rotation, size.x, size.y, compressed)
            }
            val root: AccessibilityNodeInfo = uiAutomation.rootInActiveWindow
                ?: return "<?xml version=\"1.0\" encoding=\"UTF-8\"?><hierarchy rotation=\"$rotation\" width=\"${size.x}\" height=\"${size.y}\"/>"
            return try {
                buildXml(root, rotation, size.x, size.y, compressed)
            } finally {
                root.recycle()
            }
        }
    }

    // The service flags are set once: setServiceInfo clears UiAutomation's node cache, and the
    // next walk then fetches every node over IPC (200-300 ms for Settings instead of 3-8 ms).
    // Toggling FLAG_INCLUDE_NOT_IMPORTANT_VIEWS per request did that whenever two clients, or
    // one client's tools, asked for different `compressed` values. Unimportant views are
    // therefore always fetched and `compressed` is applied while walking (see isOmitted).
    // FLAG_RETRIEVE_INTERACTIVE_WINDOWS joins on the first all-windows dump and stays on.
    private fun configureServiceLocked(allWindows: Boolean) {
        val needWindows = allWindows && !windowsEnabled
        if (serviceConfigured && !needWindows) return
        val serviceInfo = uiAutomation.serviceInfo ?: return
        var flags = serviceInfo.flags or FLAG_INCLUDE_NOT_IMPORTANT_VIEWS
        if (allWindows || windowsEnabled) {
            flags = flags or FLAG_RETRIEVE_INTERACTIVE_WINDOWS
        }
        serviceInfo.flags = flags
        uiAutomation.serviceInfo = serviceInfo
        serviceConfigured = true
        if (allWindows) windowsEnabled = true
    }

    private fun buildXml(root: AccessibilityNodeInfo, rotation: Int, width: Int, height: Int, compressed: Boolean): String {
        val writer = StringWriter()
        val serializer: XmlSerializer = Xml.newSerializer()
        serializer.setOutput(writer)
        serializer.startDocument("UTF-8", true)
        serializer.startTag(NS, "hierarchy")
        serializer.attribute(NS, "rotation", rotation.toString())
        serializer.attribute(NS, "width", width.toString())
        serializer.attribute(NS, "height", height.toString())
        dumpNode(root, serializer, 0, width, height, compressed)
        serializer.endTag(NS, "hierarchy")
        serializer.endDocument()
        return writer.toString()
    }

    private fun buildWindowsXml(rotation: Int, width: Int, height: Int, compressed: Boolean): String {
        val windows: List<AccessibilityWindowInfo> = try {
            uiAutomation.windows.sortedByDescending { it.layer }
        } catch (_: Throwable) {
            emptyList()
        }
        val writer = StringWriter()
        val serializer: XmlSerializer = Xml.newSerializer()
        serializer.setOutput(writer)
        serializer.startDocument("UTF-8", true)
        serializer.startTag(NS, "hierarchy")
        serializer.attribute(NS, "rotation", rotation.toString())
        serializer.attribute(NS, "width", width.toString())
        serializer.attribute(NS, "height", height.toString())
        if (windows.isEmpty()) {
            // Some ROMs hand UiAutomation an empty window list. Report the active window as
            // the only one (type "active") so selectors keep working instead of seeing nothing.
            val root: AccessibilityNodeInfo? = uiAutomation.rootInActiveWindow
            serializer.attribute(NS, "windows", if (root == null) "0" else "1")
            if (root != null) {
                try {
                    val bounds = Rect()
                    root.getBoundsInScreen(bounds)
                    startWindowTag(serializer, 0, -1, "active", 0, null, true, true, bounds, root.packageName)
                    dumpNode(root, serializer, 0, width, height, compressed)
                    serializer.endTag(NS, "window")
                } finally {
                    root.recycle()
                }
            }
        } else {
            serializer.attribute(NS, "windows", windows.size.toString())
            var next = 0
            try {
                while (next < windows.size) {
                    dumpWindow(windows[next], serializer, next, width, height, compressed)
                    next++
                }
            } finally {
                // dumpWindow recycles the window it was given; if it threw, the ones after it
                // were never handed over.
                for (i in next + 1 until windows.size) {
                    try { windows[i].recycle() } catch (_: Throwable) {}
                }
            }
        }
        serializer.endTag(NS, "hierarchy")
        serializer.endDocument()
        return writer.toString()
    }

    private fun dumpWindow(
        window: AccessibilityWindowInfo,
        serializer: XmlSerializer,
        index: Int,
        width: Int,
        height: Int,
        compressed: Boolean
    ) {
        // A window can go away between getWindows() and the walk; its root is then null or
        // throws, and the window is reported without nodes rather than failing the dump.
        val root: AccessibilityNodeInfo? = try {
            window.root
        } catch (_: Throwable) {
            null
        }
        try {
            val bounds = Rect()
            window.getBoundsInScreen(bounds)
            startWindowTag(
                serializer,
                index,
                window.id,
                windowTypeName(window.type),
                window.layer,
                window.title,
                window.isActive,
                window.isFocused,
                bounds,
                root?.packageName
            )
            if (root != null) {
                dumpNode(root, serializer, 0, width, height, compressed)
            }
            serializer.endTag(NS, "window")
        } finally {
            try { root?.recycle() } catch (_: Throwable) {}
            try { window.recycle() } catch (_: Throwable) {}
        }
    }

    private fun startWindowTag(
        serializer: XmlSerializer,
        index: Int,
        id: Int,
        type: String,
        layer: Int,
        title: CharSequence?,
        active: Boolean,
        focused: Boolean,
        bounds: Rect,
        packageName: CharSequence?
    ) {
        serializer.startTag(NS, "window")
        serializer.attribute(NS, "index", index.toString())
        serializer.attribute(NS, "id", id.toString())
        serializer.attribute(NS, "type", type)
        serializer.attribute(NS, "layer", layer.toString())
        serializer.attribute(NS, "title", sanitize(title))
        serializer.attribute(NS, "package", sanitize(packageName))
        serializer.attribute(NS, "active", active.toString())
        serializer.attribute(NS, "focused", focused.toString())
        serializer.attribute(NS, "bounds", "[${bounds.left},${bounds.top}][${bounds.right},${bounds.bottom}]")
    }

    private fun windowTypeName(type: Int): String = when (type) {
        AccessibilityWindowInfo.TYPE_APPLICATION -> "application"
        AccessibilityWindowInfo.TYPE_INPUT_METHOD -> "input_method"
        AccessibilityWindowInfo.TYPE_SYSTEM -> "system"
        AccessibilityWindowInfo.TYPE_ACCESSIBILITY_OVERLAY -> "accessibility_overlay"
        AccessibilityWindowInfo.TYPE_SPLIT_SCREEN_DIVIDER -> "split_screen_divider"
        TYPE_MAGNIFICATION_OVERLAY -> "magnification_overlay"
        else -> "type_$type"
    }

    private fun dumpNode(
        node: AccessibilityNodeInfo,
        serializer: XmlSerializer,
        index: Int,
        width: Int,
        height: Int,
        compressed: Boolean
    ) {
        serializer.startTag(NS, "node")
        serializer.attribute(NS, "index", index.toString())
        serializer.attribute(NS, "text", sanitize(node.text))
        serializer.attribute(NS, "resource-id", sanitize(node.viewIdResourceName))
        serializer.attribute(NS, "class", sanitize(node.className))
        serializer.attribute(NS, "package", sanitize(node.packageName))
        serializer.attribute(NS, "content-desc", sanitize(node.contentDescription))
        serializer.attribute(NS, "checkable", node.isCheckable.toString())
        serializer.attribute(NS, "checked", node.isChecked.toString())
        serializer.attribute(NS, "clickable", node.isClickable.toString())
        serializer.attribute(NS, "enabled", node.isEnabled.toString())
        serializer.attribute(NS, "focusable", node.isFocusable.toString())
        serializer.attribute(NS, "focused", node.isFocused.toString())
        serializer.attribute(NS, "scrollable", node.isScrollable.toString())
        serializer.attribute(NS, "long-clickable", node.isLongClickable.toString())
        serializer.attribute(NS, "password", node.isPassword.toString())
        serializer.attribute(NS, "selected", node.isSelected.toString())
        val bounds = Rect()
        node.getBoundsInScreen(bounds)
        bounds.intersect(0, 0, width, height)
        serializer.attribute(NS, "bounds", "[${bounds.left},${bounds.top}][${bounds.right},${bounds.bottom}]")
        dumpChildren(node, serializer, IntArray(1), width, height, compressed)
        serializer.endTag(NS, "node")
    }

    // `next` numbers children within the emitted parent. An omitted node's children take its
    // place in that numbering, as they do in the tree the framework builds without
    // FLAG_INCLUDE_NOT_IMPORTANT_VIEWS (ViewGroup.addChildrenForAccessibility). Invisible
    // children still use up an index, as before.
    private fun dumpChildren(
        parent: AccessibilityNodeInfo,
        serializer: XmlSerializer,
        next: IntArray,
        width: Int,
        height: Int,
        compressed: Boolean
    ) {
        val childCount: Int = parent.childCount
        for (i in 0 until childCount) {
            val child: AccessibilityNodeInfo? = parent.getChild(i)
            if (child == null) {
                next[0]++
                continue
            }
            try {
                if (compressed && isOmitted(child)) {
                    dumpChildren(child, serializer, next, width, height, true)
                } else {
                    val index = next[0]++
                    if (child.isVisibleToUser) {
                        dumpNode(child, serializer, index, width, height, compressed)
                    }
                }
            } finally {
                child.recycle()
            }
        }
    }

    // A view the framework leaves out of a compressed tree: not important for accessibility.
    // Virtual nodes are never judged: a provider builds them itself, often without the
    // importance bit, while the framework counts any view with a provider as important. So a
    // host with virtual children (Compose, ExploreByTouchHelper) is kept; an empty provider
    // host is indistinguishable from a plain view and is left out. When the ids cannot be
    // read the node is kept.
    private fun isOmitted(node: AccessibilityNodeInfo): Boolean {
        if (node.isImportantForAccessibility) return false
        return try {
            !isVirtual(node.sourceNodeId) && (0 until node.childCount).none { isVirtual(node.getChildId(it)) }
        } catch (_: Throwable) {
            false
        }
    }

    // UNDEFINED_ITEM_ID marks a node with no source, such as a view detached before it was read.
    private fun isVirtual(nodeId: Long): Boolean {
        val virtualId: Int = AccessibilityNodeInfo.getVirtualDescendantId(nodeId)
        return virtualId != HOST_VIEW_ID && virtualId != UNDEFINED_ITEM_ID
    }

    // Walks code points, not chars: a surrogate pair (emoji, rare CJK) is a legal XML
    // character, while each half on its own is not. Only lone surrogates and control
    // characters are replaced.
    private fun sanitize(cs: CharSequence?): String {
        if (cs == null) return ""
        val s = cs.toString()
        val sb = StringBuilder(s.length)
        var i = 0
        while (i < s.length) {
            val ch = s[i]
            if (Character.isHighSurrogate(ch) && i + 1 < s.length && Character.isLowSurrogate(s[i + 1])) {
                sb.append(ch).append(s[i + 1])
                i += 2
                continue
            }
            sb.append(if (isValidXmlChar(ch)) ch else '.')
            i++
        }
        return sb.toString()
    }

    private fun isValidXmlChar(ch: Char): Boolean {
        val code: Int = ch.code
        return code == 0x9 || code == 0xA || code == 0xD ||
                code in 0x20..0xD7FF ||
                code in 0xE000..0xFFFD
    }

    companion object {
        private const val NS: String = ""
        private const val FLAG_INCLUDE_NOT_IMPORTANT_VIEWS: Int = 2
        private const val FLAG_RETRIEVE_INTERACTIVE_WINDOWS: Int = 0x40
        // AccessibilityNodeProvider.HOST_VIEW_ID: the virtual id part of a real view's node.
        private const val HOST_VIEW_ID: Int = -1
        private const val UNDEFINED_ITEM_ID: Int = Int.MAX_VALUE
        // AccessibilityWindowInfo.TYPE_MAGNIFICATION_OVERLAY, added in API 30 (minSdk is 29).
        private const val TYPE_MAGNIFICATION_OVERLAY: Int = 6
    }
}
