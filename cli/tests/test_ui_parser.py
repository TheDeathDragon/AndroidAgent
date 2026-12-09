from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from android_agent_cli.ui_parser import filter_ui_nodes, parse_hierarchy_xml, resolve_tap_targets

SAMPLE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<hierarchy rotation="0">
  <node index="0" text="" resource-id="" class="android.widget.FrameLayout" package="com.android.settings" content-desc="" checkable="false" checked="false" clickable="false" enabled="true" focusable="false" focused="false" scrollable="false" long-clickable="false" password="false" selected="false" bounds="[0,0][1080,2400]">
    <node index="0" text="Settings" resource-id="com.android.settings:id/title" class="android.widget.TextView" package="com.android.settings" content-desc="" checkable="false" checked="false" clickable="false" enabled="true" focusable="false" focused="false" scrollable="false" long-clickable="false" password="false" selected="false" bounds="[48,100][400,180]" />
    <node index="1" text="" resource-id="com.android.settings:id/row_wifi" class="android.widget.LinearLayout" package="com.android.settings" content-desc="" checkable="false" checked="false" clickable="true" enabled="true" focusable="true" focused="false" scrollable="false" long-clickable="false" password="false" selected="false" bounds="[0,200][1080,360]">
      <node index="0" text="Wi-Fi" resource-id="android:id/title" class="android.widget.TextView" package="com.android.settings" content-desc="" checkable="false" checked="false" clickable="false" enabled="true" focusable="false" focused="false" scrollable="false" long-clickable="false" password="false" selected="false" bounds="[48,220][300,280]" />
      <node index="1" text="HomeNet" resource-id="android:id/summary" class="android.widget.TextView" package="com.android.settings" content-desc="" checkable="false" checked="false" clickable="false" enabled="true" focusable="false" focused="false" scrollable="false" long-clickable="false" password="false" selected="false" bounds="[48,290][400,340]" />
      <node index="2" text="" resource-id="com.android.settings:id/wifi_switch" class="android.widget.Switch" package="com.android.settings" content-desc="Toggle Wi-Fi" checkable="true" checked="true" clickable="true" enabled="true" focusable="true" focused="false" scrollable="false" long-clickable="false" password="false" selected="false" bounds="[900,240][1040,320]" />
    </node>
    <node index="2" text="Save" resource-id="com.android.settings:id/btn_save_1" class="android.widget.Button" package="com.android.settings" content-desc="" checkable="false" checked="false" clickable="true" enabled="true" focusable="true" focused="false" scrollable="false" long-clickable="false" password="false" selected="false" bounds="[100,500][400,600]" />
    <node index="3" text="Save Draft" resource-id="com.android.settings:id/btn_save_2" class="android.widget.Button" package="com.android.settings" content-desc="" checkable="false" checked="false" clickable="true" enabled="true" focusable="true" focused="false" scrollable="false" long-clickable="false" password="false" selected="false" bounds="[500,500][900,600]" />
  </node>
</hierarchy>
"""

WINDOWS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<hierarchy rotation="0" width="1080" height="2400" windows="3">
  <window index="0" id="12" type="system" layer="3" title="Status bar" package="com.android.systemui" active="false" focused="false" bounds="[0,0][1080,96]">
    <node index="0" text="" resource-id="" class="android.widget.FrameLayout" package="com.android.systemui" content-desc="" checkable="false" checked="false" clickable="false" enabled="true" focusable="true" focused="false" scrollable="false" long-clickable="false" password="false" selected="false" bounds="[0,0][1080,96]">
      <node index="0" text="" resource-id="com.android.systemui:id/clock" class="android.widget.TextView" package="com.android.systemui" content-desc="12:30" checkable="false" checked="false" clickable="true" enabled="true" focusable="true" focused="false" scrollable="false" long-clickable="false" password="false" selected="false" bounds="[40,20][200,80]" />
    </node>
  </window>
  <window index="1" id="30" type="input_method" layer="2" title="" package="com.android.inputmethod.latin" active="false" focused="false" bounds="[0,1600][1080,2400]">
    <node index="0" text="" resource-id="" class="android.widget.FrameLayout" package="com.android.inputmethod.latin" content-desc="" checkable="false" checked="false" clickable="false" enabled="true" focusable="true" focused="false" scrollable="false" long-clickable="false" password="false" selected="false" bounds="[0,1600][1080,2400]">
      <node index="0" text="" resource-id="com.android.inputmethod.latin:id/key_q" class="android.widget.Button" package="com.android.inputmethod.latin" content-desc="q" checkable="false" checked="false" clickable="true" enabled="true" focusable="true" focused="false" scrollable="false" long-clickable="false" password="false" selected="false" bounds="[0,1700][108,1850]" />
      <node index="1" text="" resource-id="com.android.inputmethod.latin:id/key_enter" class="android.widget.Button" package="com.android.inputmethod.latin" content-desc="Search" checkable="false" checked="false" clickable="true" enabled="true" focusable="true" focused="false" scrollable="false" long-clickable="false" password="false" selected="false" bounds="[900,2200][1080,2350]" />
    </node>
  </window>
  <window index="2" id="7" type="application" layer="1" title="Settings" package="com.android.settings" active="true" focused="true" bounds="[0,0][1080,2400]">
    <node index="0" text="" resource-id="" class="android.widget.FrameLayout" package="com.android.settings" content-desc="" checkable="false" checked="false" clickable="false" enabled="true" focusable="true" focused="false" scrollable="false" long-clickable="false" password="false" selected="false" bounds="[0,0][1080,2400]">
      <node index="0" text="Search" resource-id="com.android.settings:id/search_bar" class="android.widget.EditText" package="com.android.settings" content-desc="" checkable="false" checked="false" clickable="true" enabled="true" focusable="true" focused="false" scrollable="false" long-clickable="false" password="false" selected="false" bounds="[40,200][1040,320]" />
    </node>
  </window>
</hierarchy>
"""


class TestUiParser(unittest.TestCase):
    def test_bounds_center_short_id_and_label_hoisting(self) -> None:
        snap = parse_hierarchy_xml(SAMPLE_XML)
        self.assertEqual(snap.rotation, 0)
        self.assertEqual(snap.screen_size(), (1080, 2400))

        wifi_row = next(n for n in snap.nodes if n.res_id == "row_wifi")
        self.assertEqual((wifi_row.cx, wifi_row.cy), (540, 280))
        # Hoists non-clickable child labels while stopping at the nested clickable switch.
        self.assertEqual(wifi_row.label, "Wi-Fi - HomeNet")
        self.assertNotIn("Toggle Wi-Fi", wifi_row.label)

        switch = next(n for n in snap.nodes if n.res_id == "wifi_switch")
        self.assertEqual(switch.label, "Toggle Wi-Fi")
        self.assertEqual(switch.act, "click+check")

    def test_selector_walks_up_to_clickable_ancestor_and_deduplicates(self) -> None:
        snap = parse_hierarchy_xml(SAMPLE_XML)
        targets = resolve_tap_targets(snap, text="HomeNet")
        self.assertEqual(len(targets), 1)
        self.assertEqual(targets[0].res_id, "row_wifi")
        self.assertEqual((targets[0].cx, targets[0].cy), (540, 280))

    def test_selector_ambiguous_vs_exact_and_zero_matches(self) -> None:
        snap = parse_hierarchy_xml(SAMPLE_XML)
        ambig = resolve_tap_targets(snap, text="Save")
        self.assertEqual(len(ambig), 2)

        exact = resolve_tap_targets(snap, text="Save", exact=True)
        self.assertEqual(len(exact), 1)
        self.assertEqual(exact[0].res_id, "btn_save_1")

        none = resolve_tap_targets(snap, text="NonExistentButton")
        self.assertEqual(none, [])

    def test_filter_ui_nodes_default_interactive_vs_all(self) -> None:
        snap = parse_hierarchy_xml(SAMPLE_XML)
        interactive = filter_ui_nodes(snap)
        self.assertEqual([n.res_id for n in interactive], ["row_wifi", "wifi_switch", "btn_save_1", "btn_save_2"])

        all_nodes = filter_ui_nodes(snap, include_all=True)
        self.assertEqual(len(all_nodes), 8)

    def test_active_window_dump_has_no_windows(self) -> None:
        snap = parse_hierarchy_xml(SAMPLE_XML)
        self.assertFalse(snap.multi_window)
        self.assertEqual(snap.windows, [])
        self.assertTrue(all(n.win is None for n in snap.nodes))
        self.assertEqual(snap.nodes[0].to_row(0, ("i", "win"))["win"], "-")

    def test_all_windows_dump_tags_nodes_with_their_window(self) -> None:
        snap = parse_hierarchy_xml(WINDOWS_XML)
        self.assertTrue(snap.multi_window)
        self.assertEqual(snap.screen_size(), (1080, 2400))
        self.assertEqual([(w.index, w.type, w.node_count) for w in snap.windows], [(0, "system", 2), (1, "ime", 3), (2, "app", 2)])
        app = snap.windows[2]
        self.assertEqual((app.title, app.pkg, app.window_id, app.layer), ("Settings", "com.android.settings", 7, 1))
        self.assertTrue(app.active and app.focused)
        self.assertEqual(app.to_row(), {"win": 2, "type": "app", "title": "Settings", "pkg": "com.android.settings", "layer": 1, "active": True, "nodes": 2})
        self.assertEqual(snap.windows[1].to_row()["title"], "-")

        self.assertEqual([n.win for n in snap.nodes], [0, 0, 1, 1, 1, 2, 2])
        # Each window's root is a tree root: no parent link crosses a window boundary.
        self.assertEqual([n.node_id for n in snap.nodes if n.parent_id is None], [0, 2, 5])
        search = next(n for n in snap.nodes if n.res_id == "search_bar")
        self.assertEqual(snap.nodes[search.parent_id].pkg, "com.android.settings")

        # "Search" is both the app's search field and the keyboard's action key.
        targets = resolve_tap_targets(snap, text="Search")
        self.assertEqual([(t.win, t.res_id) for t in targets], [(1, "key_enter"), (2, "search_bar")])

    def test_window_type_filter_keeps_node_ids_dense(self) -> None:
        snap = parse_hierarchy_xml(WINDOWS_XML, window_type="ime")
        self.assertTrue(snap.multi_window)
        self.assertEqual([(w.index, w.type) for w in snap.windows], [(1, "ime")])
        self.assertEqual([n.node_id for n in snap.nodes], [0, 1, 2])
        self.assertEqual([n.parent_id for n in snap.nodes], [None, 0, 0])
        self.assertEqual({n.win for n in snap.nodes}, {1})
        self.assertEqual([n.res_id for n in filter_ui_nodes(snap)], ["key_q", "key_enter"])

        none = parse_hierarchy_xml(WINDOWS_XML, window_type="overlay")
        self.assertTrue(none.multi_window)
        self.assertEqual((none.windows, none.nodes), ([], []))

    def test_labels_and_tap_targets_stay_inside_their_window(self) -> None:
        # Two windows, each a clickable unlabeled container over one text child.
        def window(index: int, kind: str, text: str) -> str:
            attrs = 'checkable="false" checked="false" enabled="true" focusable="true" focused="false" scrollable="false" long-clickable="false" password="false" selected="false"'
            return (
                f'<window index="{index}" id="{index}" type="{kind}" layer="{9 - index}" title="" package="p{index}" active="false" focused="false" bounds="[0,0][100,100]">'
                f'<node index="0" text="" resource-id="p{index}:id/row" class="android.view.View" package="p{index}" content-desc="" clickable="true" {attrs} bounds="[0,{index * 100}][100,{index * 100 + 100}]">'
                f'<node index="0" text="{text}" resource-id="" class="android.widget.TextView" package="p{index}" content-desc="" clickable="false" {attrs} bounds="[10,{index * 100 + 10}][90,{index * 100 + 90}]"/>'
                "</node></window>"
            )

        xml = '<hierarchy rotation="0" width="100" height="200" windows="2">' + window(0, "system", "Top") + window(1, "application", "Bottom") + "</hierarchy>"
        snap = parse_hierarchy_xml(xml)
        rows = [n for n in snap.nodes if n.res_id == "row"]
        self.assertEqual([(r.win, r.label) for r in rows], [(0, "Top"), (1, "Bottom")])
        target = resolve_tap_targets(snap, text="Bottom")
        self.assertEqual([(t.win, t.cy) for t in target], [(1, 150)])

    def test_fallback_window_survives_a_type_filter(self) -> None:
        xml = (
            '<hierarchy rotation="0" width="100" height="100" windows="1">'
            '<window index="0" id="-1" type="active" layer="0" title="" package="p" active="true" focused="true" bounds="[0,0][100,100]"/>'
            "</hierarchy>"
        )
        for window_type in (None, "app", "ime"):
            snap = parse_hierarchy_xml(xml, window_type=window_type)
            self.assertEqual([w.type for w in snap.windows], ["active"], window_type)

    def test_unknown_window_type_and_empty_window_are_kept(self) -> None:
        xml = (
            '<hierarchy rotation="1" width="2400" height="1080" windows="2">'
            '<window index="0" id="3" type="type_9" layer="5" title="" package="" active="false" focused="false" bounds="[0,0][10,10]"/>'
            '<window index="1" id="4" type="split_screen_divider" layer="4" title="" package="" active="false" focused="false" bounds="[0,0][10,10]"/>'
            "</hierarchy>"
        )
        snap = parse_hierarchy_xml(xml)
        self.assertEqual([(w.type, w.node_count) for w in snap.windows], [("type_9", 0), ("divider", 0)])
        self.assertEqual(snap.nodes, [])


if __name__ == "__main__":
    unittest.main()
