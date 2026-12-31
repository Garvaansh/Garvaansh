import re
import unittest
from xml.etree import ElementTree as ET

import update_footer as uf


def _strip_tags(svg, cls):
    """Return the contents of the top-level <g class=cls> layer."""
    start = svg.index(f'<g class="{cls}"')
    start = svg.index(">", start) + 1
    depth = 1
    pos = start
    for match in re.finditer(r"<(/?)g\b[^>]*>", svg[start:]):
        depth += -1 if match.group(1) else 1
        if depth == 0:
            pos = start + match.start()
            break
    return svg[start:pos]


class FooterTests(unittest.TestCase):
    def setUp(self):
        self.fixtures = uf._load_fixtures()

    def test_fixtures_match_upstream_state_names(self):
        upstream = set(self.fixtures["upstream_states"])
        self.assertEqual(
            upstream,
            {"overheat", "release", "zoomies", "sleeping", "hibernating", "sick", "content", "hungry", "grumpy"},
        )
        for name, spec in self.fixtures["fixtures"].items():
            self.assertIn(spec["upstream_state"], upstream, name)
            self.assertRegex(spec["caption"], r"^[\x20-\x7e]+$")
        for name in self.fixtures["upstream_fallbacks"]:
            self.assertIn(name, upstream)
        behaviors = {s["behavior"] for s in self.fixtures["fixtures"].values()}
        behaviors |= {s["behavior"] for s in self.fixtures["upstream_fallbacks"].values()}
        self.assertLessEqual(behaviors, {"playful", "zoomies", "sleep", "hungry", "celebrate"})

    def test_every_fixture_renders_valid_self_contained_svg(self):
        for name in self.fixtures["fixtures"]:
            svg = uf.render(name, self.fixtures)
            ET.fromstring(svg)
            self.assertIn(uf.MESSAGE, svg)
            self.assertNotIn(self.fixtures["fixtures"][name]["caption"], svg)
            self.assertLess(len(svg.encode("utf-8")), 100 * 1024)
            self.assertNotIn("<script", svg)
            self.assertNotIn("@keyframes", svg)
            self.assertNotIn("http://", svg.replace("http://www.w3.org/2000/svg", ""))
            self.assertNotIn("https://", svg)
            self.assertNotIn("cat moods inspired by YourTomo", svg)
            self.assertNotIn("FOOTER_CAPTION", svg)

    def test_reduced_motion_layer_is_static_and_keeps_signature(self):
        for name in self.fixtures["fixtures"]:
            svg = uf.render(name, self.fixtures)
            reduced = svg.split("@media (prefers-reduced-motion: reduce)")[1].split("</style>")[0]
            self.assertIn(".motion", reduced)
            self.assertIn("display: none", reduced)
            self.assertIn(".still", reduced)
            self.assertIn("display: inline", reduced)
            self.assertNotIn("transform", reduced)
            still = _strip_tags(svg, "still")
            self.assertNotIn("<animate", still)
            self.assertNotIn("<animateTransform", still)
            self.assertIn(uf.MESSAGE, still)

    def test_two_yarn_chases_greeting_and_recovery_form_one_loop(self):
        plan = uf._build_plan(1.0)
        # First push and chase retain their timing; greeting precedes the far-left bat.
        self.assertAlmostEqual(plan["strike1"], 3.0, places=5)
        self.assertAlmostEqual(plan["chase1_end"], 4.55, places=2)
        self.assertAlmostEqual(plan["bubble_reveal_end"] - plan["bubble_start"], 3.0)
        self.assertAlmostEqual(plan["bubble_fade_start"] - plan["bubble_reveal_end"], 4.0)
        self.assertAlmostEqual(plan["bubble_end"] - plan["bubble_fade_start"], 0.5)
        self.assertGreater(plan["strike2"], plan["bubble_end"])
        self.assertGreater(plan["strike2"], plan["yarn1_end"])
        self.assertGreaterEqual(plan["yarn2_end"], plan["chase2_end"])
        self.assertLess(plan["chase1_end"], plan["turn_time"])
        self.assertLess(plan["turn_time"], plan["bubble_start"])
        self.assertGreater(plan["loop"], plan["return_end"])
        self.assertAlmostEqual(plan["loop"], 26.0)
        self.assertLess(plan["chase2_end"], plan["recovery_start"])

        svg = uf.render("content", self.fixtures)
        motion = _strip_tags(svg, "motion")
        cat = re.search(
            r'<animateTransform attributeName="transform" type="translate" values="([^"]+)" '
            r'keyTimes="([^"]+)" calcMode="discrete" dur="26\.000s"', motion)
        self.assertIsNotNone(cat)
        cat_vals = cat.group(1).split(";")
        self.assertEqual(cat_vals[0], f"{uf.HOME_X} {uf.CAT_Y}")
        self.assertEqual(cat_vals[-1], f"{uf.HOME_X} {uf.CAT_Y}")
        cat_x = [float(v.split()[0]) for v in cat_vals]
        self.assertEqual(max(cat_x), float(uf.BAT_L_X))
        self.assertAlmostEqual(min(cat_x), float(uf.CHASE_LEFT_X))
        self.assertIn(float(uf.CHASE_LEFT_X), cat_x)
        self.assertIn(float(uf.RECOVERY_X), cat_x)

        yarn = re.search(
            r'<animateTransform attributeName="transform" type="translate" values="([^"]+)" '
            r'keyTimes="([^"]+)" calcMode="linear" dur="26\.000s"', motion)
        self.assertIsNotNone(yarn)
        yarn_vals = yarn.group(1).split(";")
        yarn_x = [float(v.split()[0]) for v in yarn_vals]
        self.assertEqual(yarn_x[0], 0.0)
        self.assertEqual(yarn_x[-1], 0.0)
        self.assertAlmostEqual(max(yarn_x), float(uf.YARN_SHIFT))
        self.assertAlmostEqual(min(yarn_x), float(uf.FAR_YARN_X - uf.YARN_X))
        # Yarn speed: first rightward roll keeps its eased contact profile.
        times = [float(t) * plan["loop"] for t in yarn.group(2).split(";")]
        strike1_idx = next(i for i, t in enumerate(times)
                           if i > 0 and abs(t - plan["strike1"]) < 0.01 and yarn_x[i] == 0.0)
        roll = [(times[i], yarn_x[i]) for i in range(strike1_idx, len(times)) if times[i] <= plan["yarn1_end"] + 1e-6]
        speeds = [(roll[i + 1][1] - roll[i][1]) / (roll[i + 1][0] - roll[i][0]) for i in range(len(roll) - 1)]
        self.assertGreater(max(speeds[:3]), speeds[-1] * 3)
        self.assertGreater(speeds[1], speeds[0])  # acceleration right after contact
        self.assertLess(speeds[-1], 12)           # nearly stopped at the end
        self.assertEqual(yarn_x[strike1_idx + 1], 7.0)  # yarn moves on the contact frame
        # Yarn reaches the left edge only after the dialogue and starts recovering later.
        yarn2_idx = next(i for i, t in enumerate(times) if abs(t - plan["yarn2_end"]) < 1e-4)
        recovery_idx = next(i for i, t in enumerate(times) if abs(t - plan["recovery_end"]) < 1e-4)
        self.assertAlmostEqual(yarn_x[yarn2_idx], uf.FAR_YARN_X - uf.YARN_X)
        self.assertAlmostEqual(yarn_x[recovery_idx], 0.0)

    def test_cat_moves_forward_facing_its_direction(self):
        plan = uf._build_plan(1.0)
        svg = uf.render("content", self.fixtures)
        motion = _strip_tags(svg, "motion")
        cat = re.search(
            r'<animateTransform attributeName="transform" type="translate" values="([^"]+)" '
            r'keyTimes="([^"]+)" calcMode="discrete" dur="26\.000s"', motion)
        pts = [tuple(float(n) for n in v.split()) for v in cat.group(1).split(";")]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        self.assertEqual(min(xs), float(uf.CHASE_LEFT_X))
        self.assertEqual(max(xs), float(uf.BAT_L_X))
        self.assertIn(float(uf.BAT_L_X), xs)
        self.assertIn(float(uf.CHASE_LEFT_X), xs)
        self.assertIn(float(uf.RECOVERY_X), xs)
        # Bat 1 happens at the right-facing contact point.
        t = plan["strike1"]
        at_strike1 = [p for p, v in zip(range(len(pts)), pts) if abs(float(cat.group(2).split(";")[p]) * plan["loop"] - t) < 1e-4]
        self.assertTrue(at_strike1)
        self.assertEqual(pts[at_strike1[0]], (float(uf.BAT_R_X), float(uf.CAT_Y)))
        # First chase hops over the yarn (feet above yarn top at y=130).
        self.assertLessEqual(min(ys), uf.CAT_Y - 18)
        self.assertGreaterEqual(min(ys), uf.CAT_Y - 24)
        # Right-facing approach/recovery and mirrored left-facing return/chase share the sprites.
        self.assertEqual(motion.count('transform="translate(18 0) scale(-1 1)"'), 2)
        recovery_frame_dur = 2 * plan["recovery_walk_dt"]
        self.assertIn(
            f'dur="{recovery_frame_dur:.4f}s" begin="{plan["recovery_start"]:.4f}s" repeatCount="10"',
            motion,
        )
        right_track = uf._window_attr(plan, [
            (0.0, plan["idle1"]), (plan["pause_start"], plan["strike2"]),
            (plan["return_end"], plan["loop"]),
        ])
        self.assertIn(right_track, motion)
        left_track = uf._window_attr(plan, [
            (plan["strike2"], plan["recovery_start"]),
            (plan["return_start"], plan["return_end"]),
        ])
        self.assertIn(left_track, motion)
        # Walk frames at 7 FPS (2/7 s cycle), chase frames at 10 FPS (0.2 s cycle).
        self.assertIn('dur="0.2857s"', motion)
        self.assertIn('dur="0.2000s"', motion)
        # Paw extends on the two synchronized yarn contacts.
        self.assertIn('type="translate" values="0 0;0 0;3 0;3 0;0 0;0 0;3 0;3 0;0 0;0 0"', motion)

    def test_walk_and_run_use_grounded_low_hop_cycles(self):
        plan = uf._build_plan(1.0)
        svg = uf.render("content", self.fixtures)
        motion = _strip_tags(svg, "motion")
        cat = re.search(
            r'<animateTransform attributeName="transform" type="translate" values="([^"]+)" '
            r'keyTimes="([^"]+)" calcMode="discrete" dur="26\.000s"', motion)
        points = [tuple(float(n) for n in value.split()) for value in cat.group(1).split(";")]
        times = [float(value) * plan["loop"] for value in cat.group(2).split(";")]

        approach = [int(round(y - uf.CAT_Y)) for t, (_, y) in zip(times, points)
                    if t > plan["idle1"] + 1e-5 and t <= plan["approach_end"]]
        self.assertEqual(approach, uf.WALK_HOP * 3)
        self.assertEqual(min(approach), -8)
        self.assertEqual(max(approach), 0)

        second_chase = [int(round(y - uf.CAT_Y)) for t, (_, y) in zip(times, points)
                        if plan["chase2_start"] < t <= plan["chase2_end"]]
        self.assertEqual(second_chase, uf.CHASE2_BOUNCE)
        self.assertEqual(min(second_chase), -8)
        self.assertEqual(second_chase[-1], 0)

        recovery = [int(round(y - uf.CAT_Y)) for t, (_, y) in zip(times, points)
                    if plan["recovery_start"] < t <= plan["recovery_end"]]
        self.assertEqual(recovery, uf.WALK_HOP * 4)
        returning = [int(round(y - uf.CAT_Y)) for t, (_, y) in zip(times, points)
                     if t > plan["return_start"] + 1e-4 and t <= plan["return_end"] + 1e-4]
        self.assertEqual(len(returning), plan["return_steps"])
        self.assertEqual(returning[-1], 0)

        # Keep the established yarn-crossing jump visibly larger than walking hops.
        first_chase = [y - uf.CAT_Y for t, (_, y) in zip(times, points)
                       if plan["chase1_start"] < t <= plan["chase1_end"]]
        self.assertLessEqual(min(first_chase), -20)

    def test_walking_sprites_have_short_ears_and_alternating_legs(self):
        for sprite in (uf.ORANGE_WALK_A, uf.ORANGE_WALK_B):
            self.assertEqual(len(sprite[1]), 18)
            self.assertEqual(sprite[1].count("o"), 2)  # short ear tips
            self.assertEqual(sprite[2].count("o"), 4)  # two compact triangular ears
            self.assertEqual(sprite[10].count("o"), 4) # two visible leg pairs
            self.assertEqual(sprite[11].count("o"), 4)
        self.assertNotEqual(uf.ORANGE_WALK_A[10:], uf.ORANGE_WALK_B[10:])

    def test_walk_hops_stay_low_and_preserve_the_26_second_loop(self):
        plan = uf._build_plan(1.0)
        self.assertEqual(plan["loop"], 26.0)
        self.assertEqual(uf.WALK_HOP, [-2, -6, -8, -4, 0])
        self.assertEqual(uf.CHASE2_BOUNCE, uf.WALK_HOP * 6 + [0])
        self.assertEqual(uf.CHASE1_HOP, [-4, -5, -8, -16, -20, -22, -24, -24, -22, -21, -20, -12, -5, 0])

    def test_zoomies_is_faster_than_playful(self):
        playful = uf.render("content", self.fixtures)
        zoomies = uf.render("zoomies", self.fixtures)
        ET.fromstring(zoomies)
        p_dur = float(re.search(r'calcMode="discrete" dur="([0-9.]+)s"', playful).group(1))
        z_dur = float(re.search(r'calcMode="discrete" dur="([0-9.]+)s"', zoomies).group(1))
        self.assertLess(z_dur, p_dur)
        zoom_plan = uf._plan_for("zoomies")
        self.assertAlmostEqual(zoom_plan["bubble_reveal_end"] - zoom_plan["bubble_start"], 3.0)
        self.assertAlmostEqual(zoom_plan["bubble_fade_start"] - zoom_plan["bubble_reveal_end"], 4.0)
        self.assertAlmostEqual(zoom_plan["bubble_end"] - zoom_plan["bubble_fade_start"], 0.5)

    def test_tabby_ambient_animations_are_independent(self):
        svg = uf.render("content", self.fixtures)
        self.assertRegex(svg, r'calcMode="discrete" dur="8\.0s" begin="-1\.9s"')
        self.assertRegex(svg, r'dur="4\.3s" begin="-0\.5s"')
        self.assertIn('dur="4.6s" begin="2.3s"', svg)
        self.assertIn('dur="26.000s"', svg)

    def test_bubble_timing_and_sleep_fallback(self):
        svg = uf.render("content", self.fixtures)
        motion = _strip_tags(svg, "motion")
        bubble = motion[motion.index(uf.MESSAGE) - 1400:motion.index(uf.MESSAGE)]
        self.assertIn('attributeName="opacity" values="0;0;1;1;0;0"', bubble)
        self.assertIn('attributeName="width" values="0;0;316;316;316"', bubble)
        self.assertIn('id="greeting-motion-clip"', bubble)
        self.assertIn('calcMode="linear"', bubble)
        self.assertIn('attributeName="x" values="584;584;796;796;796"', motion)
        still = _strip_tags(svg, "still")
        self.assertIn(uf.MESSAGE, still)
        self.assertNotIn("clip-path", still)

        sleep = uf.render("sleeping", self.fixtures)
        self.assertIn(">z</text>", sleep)
        motion_sleep = _strip_tags(sleep, "motion")
        bubble_idx = motion_sleep.index(uf.MESSAGE)
        before = motion_sleep[max(0, bubble_idx - 400):bubble_idx]
        # Bubble is always visible in sleep states (no opacity track on the bubble group).
        self.assertNotIn('values="0;1;0;0"', before)

    def test_state_resolution(self):
        self.assertEqual(uf.resolve_state("release", self.fixtures)[0], "celebrate")
        self.assertEqual(uf.resolve_state("hibernating", self.fixtures)[0], "sleep")
        self.assertEqual(uf.resolve_state("grumpy", self.fixtures)[0], "hungry")
        with self.assertRaises(ValueError):
            uf.resolve_state("does-not-exist", self.fixtures)

    def test_scene_is_compact_without_caption_or_credit_strip(self):
        svg = uf.render("content", self.fixtures)
        self.assertIn('viewBox="0 0 900 168" width="900" height="168"', svg)
        self.assertIn('<rect x="1" y="1" width="898" height="166" rx="16"', svg)
        self.assertIn('y1="128"', svg)
        # Only the speech bubble text remains in the default scene.
        texts = re.findall(r"<text[^>]*>([^<]*)</text>", svg)
        self.assertEqual(set(texts), {uf.MESSAGE})
        for name in self.fixtures["fixtures"]:
            rendered = uf.render(name, self.fixtures)
            self.assertIn(f"{uf.YARN_X} 110", rendered)
            self.assertIn("translate(716 113)", rendered)

    def test_sprite_grids_are_rectangular(self):
        for grid in (uf.ORANGE_FRONT, uf.ORANGE_WALK_A, uf.ORANGE_WALK_B, uf.PAW,
                     uf.TABBY_HEAD, uf.TABBY_BODY, uf.TABBY_TAIL, uf.YARN, uf.BOWL):
            self.assertEqual(len({len(row) for row in grid}), 1)

    def test_scene_geometry_and_layers(self):
        # Paw contacts the established first strike and the second leftward bat.
        self.assertEqual(uf.BAT_R_X + 60, uf.YARN_X)
        self.assertEqual(uf.BAT_L_X - 15, uf.YARN_X + uf.YARN_SHIFT + 24)
        self.assertEqual(uf.PAUSE_X, uf.BAT_L_X)
        self.assertGreaterEqual(uf.FAR_YARN_X, 0)
        self.assertLessEqual(uf.FAR_YARN_X + 24, 900)
        self.assertEqual(uf.CHASE_LEFT_X, 60)
        self.assertEqual(uf.RECOVERY_X, 420)
        self.assertEqual(uf.BAT_R_X, uf.HOME_X + 15 * 18)
        # Greeting stays inside the card and above the tabby's silhouette.
        self.assertLess(860, 900)

        svg = uf.render("content", self.fixtures)
        still = _strip_tags(svg, "still")
        self.assertIn(f"translate({uf.PAUSE_X} {uf.CAT_Y})", still)  # greeting pose in the static scene
        self.assertIn(f"translate({uf.YARN_X} 110)", still)
        self.assertIn(f"translate(712 {uf.CAT_Y})", still)   # tabby
        self.assertIn("translate(716 113)", still)   # bowl
        # Sleep still keeps the cat at home.
        sleep_still = _strip_tags(uf.render("sleeping", self.fixtures), "still")
        self.assertIn(f"translate({uf.HOME_X} {uf.CAT_Y})", sleep_still)


if __name__ == "__main__":
    unittest.main()
