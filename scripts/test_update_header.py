import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

from update_header import FIXTURE_NAMES, get_pins, render, truncate_name


class HeaderTests(unittest.TestCase):
    def test_empty_state(self):
        output = render([])
        ET.fromstring(output)
        self.assertIn("No pinned repositories yet", output)
        self.assertIn("public pins will appear here", output)

    def test_max_six_and_order(self):
        names = ["Repo" + str(i) for i in range(8)]
        output = render(names)
        ET.fromstring(output)
        positions = [output.index(">Repo" + str(i) + "<") for i in range(6)]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("Repo5", output)
        self.assertNotIn("Repo6", output)

    def test_zero_three_six_fixtures(self):
        for count in (0, 3, 6):
            output = render(FIXTURE_NAMES[:count], fixture=True)
            ET.fromstring(output)
            self.assertIn("sample fixture", output)
            if count:
                self.assertIn(FIXTURE_NAMES[count - 1], output)
            else:
                self.assertIn("No pinned repositories yet", output)

    def test_escaped_and_truncated(self):
        output = render(["weird<&repo>\"'", "a" * 100])
        ET.fromstring(output)
        self.assertIn("weird&lt;&amp;repo&gt;&quot;&apos;", output)
        self.assertIn("a" * 25 + "...", output)
        self.assertNotIn("a" * 26, output)

    def test_control_characters_removed(self):
        output = render(["good\x00name\x07", "line\nbreak"])
        ET.fromstring(output)
        self.assertIn("goodname", output)
        self.assertIn("linebreak", output)

    def test_fixture_marker_only_for_fixture(self):
        self.assertIn("sample fixture", render(["A"], fixture=True))
        self.assertNotIn("sample fixture", render(["A"], fixture=False))

    def test_template_headline_and_url(self):
        output = render([], fixture=True)
        self.assertIn('<title id="title">Hello, I\'m Garvaansh</title>', output)
        self.assertIn("www.notansh.is-a.dev", output)
        self.assertNotIn("open to projects", output)
        self.assertNotIn("GARVAANSH GUPTA", output)
        self.assertEqual(output.count("www.notansh.is-a.dev"), 1)
        self.assertNotIn('x="863"', output)

    def test_compact_height_and_cat_positions(self):
        output = render([], fixture=True)
        self.assertIn('viewBox="0 0 900 276" width="900" height="276"', output)
        self.assertIn('width="898" height="274"', output)
        self.assertIn("backend systems · system design", output)
        # Bottom cats move up with the shorter card, clear of terminal rows.
        self.assertIn('id="cat-black" class="motion" transform="translate(108 208) scale(3)"', output)
        self.assertIn('id="cat-tabby" class="motion" transform="translate(818 208) scale(3)"', output)
        self.assertNotIn("translate(108 228)", output)
        self.assertNotIn("translate(818 212)", output)
        # Terminal room for six rows and the fixture note stays inside the panel.
        self.assertIn('<rect x="581" y="67" width="284" height="170"', output)
        rows = render(FIXTURE_NAMES[:6], fixture=True)
        self.assertIn(">SystemsLab<", rows)

    def test_reduced_motion_uses_static_layer_without_transform_rules(self):
        output = render([], fixture=True)
        reduced = output.split("@media (prefers-reduced-motion: reduce)")[1].split("</style>")[0]
        self.assertIn(".motion { display: none; }", reduced)
        self.assertIn(".still { display: inline; }", reduced)
        self.assertNotIn("transform", reduced)
        self.assertNotIn("transform: none", output)
        # No CSS keyframe animation remains; motion is native SMIL.
        self.assertNotIn("@keyframes", output)
        self.assertNotIn("animation:", output)
        self.assertNotIn("var(--", output)

    def test_typewriter_is_smil_and_within_target_duration(self):
        output = render([], fixture=True)
        motion, still = output.split('id="headline-still"', 1)
        motion = motion.split('id="headline"', 1)[1]
        glyph_anims = re.findall(
            r'<path fill="#[0-9A-F]+" d="[^"]+"><animate attributeName="opacity" begin="0s" '
            r'dur="([0-9.]+)s" values="0;1" keyTimes="([^"]+)" calcMode="discrete" fill="freeze"/></path>',
            motion,
        )
        self.assertEqual(len(glyph_anims), 18)
        durations = {a[0] for a in glyph_anims}
        self.assertEqual(durations, {"2.8"})
        self.assertTrue(2.5 <= float("2.8") <= 3.0)
        starts = sorted(float(a[1].split(";")[1]) * 2.8 for a in glyph_anims)
        self.assertGreaterEqual(starts[0], 0.1)
        self.assertLessEqual(starts[-1], 2.4)
        self.assertEqual(starts, sorted(set(starts)))
        # Carets are in the motion layer only, hidden by default, ending at the loop end.
        self.assertEqual(motion.count("<rect x="), 18)
        still_headline = still.split('<text x="36"')[0]
        self.assertEqual(still_headline.count("<animate"), 0)
        still_glyphs = re.findall(r'<path fill="#[0-9A-F]+" d="[^"]+"/>', still_headline)
        self.assertEqual(len(still_glyphs), 18)

    def test_cat_smil_animations_are_independent(self):
        output = render([], fixture=True)
        self.assertIn('values="1 1;1 .94;1 1" keyTimes="0;0.5;1" dur="3.2s"', output)
        self.assertIn('dur="3.6s" begin="0.8s"', output)
        self.assertIn('dur="4.6s" begin="1.3s"', output)
        self.assertIn('dur="4.9s" begin="2.1s"', output)
        self.assertIn('dur="5.8s" begin="2.7s"', output)
        self.assertIn('type="rotate"', output)

    def test_truncate_boundary(self):
        self.assertEqual(truncate_name("a" * 28), "a" * 28)
        self.assertEqual(truncate_name("a" * 29), "a" * 25 + "...")

    def test_private_repos_are_omitted(self):
        payload = {
            "data": {
                "user": {
                    "pinnedItems": {
                        "nodes": [
                            {"name": "visible", "isPrivate": False},
                            {"name": "private", "isPrivate": True},
                            None,
                        ]
                    }
                }
            }
        }
        with patch("update_header.urlopen", return_value=io.BytesIO(json.dumps(payload).encode())):
            self.assertEqual(get_pins("test", "token"), ["visible"])

    def test_live_pins_preserve_order_filter_bad_nodes_and_cap_at_six(self):
        nodes = [
            {"name": f"Repo{i}", "isPrivate": False} for i in range(7)
        ]
        nodes.insert(1, {"name": "secret", "isPrivate": True})
        nodes.insert(2, {"name": "ambiguous", "isPrivate": None})
        nodes.append(None)
        payload = {"data": {"user": {"pinnedItems": {"nodes": nodes}}}}
        with patch("update_header.urlopen", return_value=io.BytesIO(json.dumps(payload).encode())):
            self.assertEqual(get_pins("test", "token"), [f"Repo{i}" for i in range(6)])

    def test_live_pins_handle_empty_and_xml_sensitive_names(self):
        cases = [
            ({"data": {"user": {"pinnedItems": {"nodes": []}}}}, []),
            ({"data": {"user": {"pinnedItems": {"nodes": [
                {"name": "x<&>\"'", "isPrivate": False},
                {"name": "long" * 20, "isPrivate": False},
            ]}}}}, ["x<&>\"'", "long" * 20]),
        ]
        for payload, expected in cases:
            with self.subTest(expected=expected), patch(
                "update_header.urlopen", return_value=io.BytesIO(json.dumps(payload).encode())
            ):
                names = get_pins("test", "token")
                self.assertEqual(names, expected)
                ET.fromstring(render(names, fixture=False))

    def test_malformed_response_shapes_fail_clearly(self):
        payloads = [b"not json", b"{}", b'{"data":{"user":null}}',
                    b'{"data":{"user":{"pinnedItems":{"nodes":"bad"}}}}']
        for payload in payloads:
            with self.subTest(payload=payload), patch(
                "update_header.urlopen", return_value=io.BytesIO(payload)
            ), self.assertRaises(RuntimeError):
                get_pins("test", "token")

    def test_graphql_error(self):
        with patch("update_header.urlopen", return_value=io.BytesIO(b'{"errors":[{}]}')):
            with self.assertRaises(RuntimeError):
                get_pins("test", "token")

    def test_request_failure_is_sanitized(self):
        with patch("update_header.urlopen", side_effect=TimeoutError("private detail")):
            with self.assertRaisesRegex(RuntimeError, "TimeoutError") as caught:
                get_pins("test", "token")
        self.assertNotIn("private detail", str(caught.exception))

    def test_failed_live_refresh_preserves_existing_output(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "header.svg"
            output.write_text("last known good", encoding="utf-8")
            argv = ["update_header.py", "--live", "--login", "test", "--output", str(output)]
            with patch.object(sys, "argv", argv), patch.dict(
                "os.environ", {"GITHUB_TOKEN": "mock-token"}
            ), patch("update_header.get_pins", side_effect=RuntimeError("request failed")):
                with self.assertRaises(SystemExit) as caught:
                    from update_header import main
                    main()
            self.assertEqual(caught.exception.code, 1)
            self.assertEqual(output.read_text(encoding="utf-8"), "last known good")


if __name__ == "__main__":
    unittest.main()
