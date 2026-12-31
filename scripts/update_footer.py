"""Render the self-contained Midnight Plum footer SVG.

The footer is a visual renderer only. It reads local state fixtures from
scripts/footer-fixtures.json, which mirror the upstream YourTomo state names.
No GitHub activity is fetched here; the activity provider is a later phase.

Motion uses native SMIL (the same technique the YourTomo banner relies on for
GitHub README image embeds). A complete static scene is kept in a separate
layer and shown when prefers-reduced-motion is set.
"""
import argparse
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "scripts/footer-template.svg"
OUTPUT = ROOT / "assets/footer.svg"
FIXTURES = ROOT / "scripts/footer-fixtures.json"

MESSAGE = "tell your cat I said pspsps."
GROUND_Y = 128
HOME_X = 96
YARN_X = 426          # yarn rest position (start and end of the loop)
YARN_SHIFT = 153      # rightward roll distance after the first bat
BAT_R_X = YARN_X - 60  # right-facing cat: extended paw touches the yarn left edge
BAT_L_X = YARN_X + YARN_SHIFT + 39  # left-facing cat: extended paw touches the yarn right edge
PAUSE_X = BAT_L_X      # sit facing the visitor after the first chase
FAR_YARN_X = 27        # yarn's 24 px width stays fully inside the card
CHASE_LEFT_X = 60
RECOVERY_X = 420
CAT_Y = 86  # 128 - 14 * 3
SCALE = 3

# --------------------------------------------------------------------------
# Pixel art grids. "." is transparent. All rows in a grid have equal length.
# --------------------------------------------------------------------------
ORANGE_COLORS = {
    "o": "#573024", "O": "#E49A58", "d": "#B85E31",
    "l": "#FFD3A0", "p": "#E99AAA", "e": "#38231D", "w": "#FFD3A0",
}
TABBY_COLORS = {
    "o": "#342B39", "T": "#B8ADB8", "d": "#776A80",
    "l": "#EEE3EC", "p": "#D590AE", "e": "#29202F",
}
YARN_COLORS = {"y": "#AA4D88", "l": "#EAB8D2", "d": "#6E2B4C"}
BOWL_COLORS = {"b": "#6E2B4C", "l": "#EAB8D2", "f": "#D7854B", "d": "#48263C"}

ORANGE_FRONT = [
    "................",
    "....oO....oO....",
    "...oOOo..oOOo...",
    "..oOOOOOOOOOOo..",
    ".oOOOOOOOOOOOOo.",
    ".oOOeOOOOOOeOOo.",
    ".oOOOlOOOOlOOOo.",
    ".oOOOOOppOOOOOo.",
    "woOOOOOOOOOOOOow",
    ".oOOdOOOOOOdOOo.",
    "..oOOOOOOOOOOo..",
    "..oOOdOOOOdOOo..",
    "...oOOOOOOOOo...",
    "...oOo....oOo...",
    "....oo....oo....",
]

ORANGE_WALK_A = [
    "..................",
    "...........o...o..",
    "..........oOo.oOo.",
    "..oOOo...oOOOOOOo.",
    ".oOOOOo.oOOOOOOOo.",
    "oOOOOOOoOOOOeOOOo.",
    ".oOOOOOOOOOOOOOOo.",
    "..oOOOOOOOOOOOOOo.",
    "...oOOOOOOOOOOOo..",
    "...oOOdOOdOOOOo...",
    "....oOo....oOo....",
    ".....oo....oo.....",
]

ORANGE_WALK_B = [
    "..................",
    "...........o...o..",
    "..........oOo.oOo.",
    "..oOOo...oOOOOOOo.",
    ".oOOOOo.oOOOOOOOo.",
    "oOOOOOOoOOOOeOOOo.",
    ".oOOOOOOOOOOOOOOo.",
    "..oOOOOOOOOOOOOOo.",
    "...oOOOOOOOOOOOo..",
    "...oOOdOOdOOOOo...",
    "...oOo....oOo.....",
    "....oo....oo......",
]

PAW = [
    "oOOOo",
    "oOOOo",
    ".ooo.",
]

TABBY_HEAD = [
    "................",
    "....oT....oT....",
    "...oTTo..oTTo...",
    "..oTTTTTTTTTTo..",
    ".oTTTTTTTTTTTTo.",
    ".oTTdTTTTTTdTTo.",
    ".oTTTTeTTTeTTTo.",
    ".oTTlTTppTTlTTo.",
    ".oTTTTTTTTTTTTo.",
]

TABBY_BODY = [
    "..oTTTTTTTTTTo..",
    "..oTTdTTTTdTTo..",
    "..oTTTTTTTTTTo..",
    "...oTTTTTTTTo...",
    "...oTTTTTTTTo...",
    "...oTTdTTdTTo...",
    "...oTo....oTo...",
    "....oo....oo....",
]

TABBY_TAIL = [
    "..oTT..",
    ".oT..To",
    "oT...To",
    "oT..oTo",
    ".oTToT.",
    "..oTT..",
]

YARN = [
    "..yyy...",
    ".ylyyy..",
    "ylyylyy.",
    "yyylyyy.",
    ".yyyyy..",
    "..yyy...",
]

BOWL = [
    "..bbbbbbbbbb..",
    ".bllllllllllb.",
    ".bffffffffffb.",
    "..bddddddddb..",
    "...bbbbbbbb...",
]


def _check_grids():
    for name, grid in {
        "ORANGE_FRONT": ORANGE_FRONT, "ORANGE_WALK_A": ORANGE_WALK_A,
        "ORANGE_WALK_B": ORANGE_WALK_B, "PAW": PAW, "TABBY_HEAD": TABBY_HEAD,
        "TABBY_BODY": TABBY_BODY, "TABBY_TAIL": TABBY_TAIL, "YARN": YARN, "BOWL": BOWL,
    }.items():
        widths = {len(row) for row in grid}
        if len(widths) != 1:
            raise ValueError(f"Sprite {name} has uneven rows: {widths}")


_check_grids()


def art(grid, colors):
    """Convert a pixel grid into one compact path per colour."""
    runs = {}
    for y, row in enumerate(grid):
        x = 0
        while x < len(row):
            ch = row[x]
            if ch == ".":
                x += 1
                continue
            end = x
            while end < len(row) and row[end] == ch:
                end += 1
            runs.setdefault(ch, []).append(f"M{x} {y}h{end - x}v1h{-(end - x)}z")
            x = end
    return "".join(
        f'<path fill="{colors[ch]}" d="{"".join(parts)}"/>' for ch, parts in runs.items()
    )


def _t(value, total):
    return f"{min(max(value / total, 0.0), 1.0):.6f}"


# --------------------------------------------------------------------------
# Shared scene pieces
# --------------------------------------------------------------------------
STARS = [
    (70, 26, "#EAB8D2"), (152, 52, "#AA4D88"), (244, 16, "#EAB8D2"),
    (612, 6, "#EAB8D2"), (700, 62, "#AA4D88"), (792, 56, "#EAB8D2"),
    (852, 68, "#AA4D88"),
]


def _stars(motion):
    out = []
    for i, (x, y, fill) in enumerate(STARS):
        if motion:
            dur = 2.4 + (i % 3) * 0.7
            begin = 0.2 + i * 0.45
            out.append(
                f'<rect x="{x}" y="{y}" width="3" height="3" fill="{fill}">'
                f'<animate attributeName="opacity" values="1;0.3;1" keyTimes="0;0.5;1" '
                f'dur="{dur:.1f}s" begin="{begin:.2f}s" repeatCount="indefinite"/></rect>'
            )
        else:
            out.append(f'<rect x="{x}" y="{y}" width="3" height="3" fill="{fill}" opacity="0.85"/>')
    return "".join(out)


def _yarn_at(x):
    return (
        f'<g transform="translate({x} 110) scale({SCALE})" shape-rendering="crispEdges">'
        f'{art(YARN, YARN_COLORS)}</g>'
    )


def _yarn():
    return _yarn_at(YARN_X)


def _bowl():
    return f'<g transform="translate(716 113) scale({SCALE})" shape-rendering="crispEdges">{art(BOWL, BOWL_COLORS)}</g>'


def _bubble(motion, window=None):
    """Greeting bubble with a lightweight SVG-native typewriter reveal."""
    if motion and window is not None:
        start, reveal_end, fade_start, end, loop = window
        anim = (
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
            f'keyTimes="0;{_t(start, loop)};{_t(start + 0.01, loop)};{_t(fade_start, loop)};{_t(end, loop)};1" '
            f'calcMode="linear" dur="{loop:.3f}s" repeatCount="indefinite"/>'
        )
        reveal = (
            '<rect x="536" y="19" width="0" height="20">'
            f'<animate attributeName="width" values="0;0;316;316;316" '
            f'keyTimes="0;{_t(start, loop)};{_t(reveal_end, loop)};{_t(fade_start, loop)};1" '
            f'calcMode="linear" dur="{loop:.3f}s" repeatCount="indefinite"/>'
            '</rect>'
        )
        clip_markup = f'<clipPath id="greeting-motion-clip" clipPathUnits="userSpaceOnUse">{reveal}</clipPath>'
        clip_attr = ' clip-path="url(#greeting-motion-clip)"'
        cursor_times = [0.0, start]
        cursor_values = ["0", "1"]
        t = start + 0.5
        visible = False
        while t < fade_start:
            visible = not visible
            cursor_times.append(t)
            cursor_values.append("1" if visible else "0")
            t += 0.5
        cursor_times += [fade_start, end, loop]
        cursor_values += ["0", "0", "0"]
        cursor = (
            '<rect y="23" width="2" height="13" fill="#EAB8D2">'
            f'<animate attributeName="x" values="584;584;796;796;796" '
            f'keyTimes="0;{_t(start, loop)};{_t(reveal_end, loop)};{_t(fade_start, loop)};1" '
            f'calcMode="linear" dur="{loop:.3f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="{";".join(cursor_values)}" '
            f'keyTimes="{";".join(_t(value, loop) for value in cursor_times)}" '
            f'calcMode="discrete" dur="{loop:.3f}s" repeatCount="indefinite"/>'
            '</rect>'
        )
    else:
        anim = ""
        reveal = '<rect x="536" y="19" width="316" height="20"/>'
        clip_markup = ""
        clip_attr = ""
        cursor = ""
    return (
        f'<g>{anim}'
        f'<rect x="520" y="14" width="340" height="32" rx="10" fill="#2B0C1C" stroke="#6E2B4C"/>'
        f'<polygon points="608,45 628,45 618,56" fill="#2B0C1C" stroke="#6E2B4C"/>'
        f'<rect x="608" y="44" width="20" height="3" fill="#2B0C1C"/>'
        f'{clip_markup}'
        f'<text x="690" y="35" text-anchor="middle" fill="#EAB8D2" font-size="13" class="mono"{clip_attr}>{MESSAGE}</text>'
        f'{cursor}'
        f'</g>'
    )


# --------------------------------------------------------------------------
# Grey tabby (ambient, independent loop)
# --------------------------------------------------------------------------
TABBY_LOOP = 8.0
TABBY_BEGIN = "-1.9s"


def _tabby_head_anim():
    """Discrete head poses: idle, lower, eat bobs, raise, idle."""
    step = 1 / 7
    keys = [(0.0, "0 0"), (1.4, "0 0"), (1.5, "-1 1"), (1.6, "-1 2"), (1.7, "0 3")]
    t, i = 1.78, 0
    while t < 3.6:
        keys.append((round(t, 4), "-1 2" if i % 2 == 0 else "0 3"))
        i += 1
        t += step
    keys += [(3.78, "-1 1"), (3.9, "0 0"), (TABBY_LOOP, "0 0")]
    kt = ";".join(_t(k, TABBY_LOOP) for k, _ in keys)
    vals = ";".join(v for _, v in keys)
    return (
        f'<animateTransform attributeName="transform" type="translate" values="{vals}" '
        f'keyTimes="{kt}" calcMode="discrete" dur="{TABBY_LOOP:.1f}s" begin="{TABBY_BEGIN}" '
        f'repeatCount="indefinite"/>'
    )


def _tabby_chew_anim():
    step = 1 / 7
    keys = [(0.0, "0"), (1.9, "0")]
    t, on = 1.9 + step, True
    while t < 3.66:
        keys.append((round(t, 4), "1" if on else "0"))
        on = not on
        t += step
    keys += [(3.78, "0"), (TABBY_LOOP, "0")]
    kt = ";".join(_t(k, TABBY_LOOP) for k, _ in keys)
    vals = ";".join(v for _, v in keys)
    return (
        f'<animate attributeName="opacity" values="{vals}" keyTimes="{kt}" '
        f'calcMode="discrete" dur="{TABBY_LOOP:.1f}s" begin="{TABBY_BEGIN}" repeatCount="indefinite"/>'
    )


def _tabby(motion):
    head_art = art(TABBY_HEAD, TABBY_COLORS)
    body_art = art(TABBY_BODY, TABBY_COLORS)
    tail_art = art(TABBY_TAIL, TABBY_COLORS)
    if not motion:
        return (
            f'<g transform="translate(712 {CAT_Y}) scale({SCALE})" shape-rendering="crispEdges" aria-hidden="true">'
            f'<g transform="translate(13 6)">{tail_art}</g>'
            f'<g transform="translate(0 6)">{body_art}</g>'
            f'{head_art}</g>'
        )

    closed_eyes = (
        '<g opacity="0"><animate attributeName="opacity" values="0;1;0" keyTimes="0;0.94;0.96" '
        'calcMode="discrete" dur="4.6s" begin="2.3s" repeatCount="indefinite"/>'
        '<g fill="#A59AA9"><rect x="5" y="5" width="1" height="1"/><rect x="10" y="5" width="1" height="1"/></g>'
        '<g fill="#39283B"><rect x="4" y="5" width="2" height="1"/><rect x="9" y="5" width="2" height="1"/></g></g>'
    )
    chew = (
        '<g opacity="0">' + _tabby_chew_anim() +
        '<rect x="7" y="8" width="2" height="1" fill="#39283B"/>'
        '<rect x="7" y="9" width="1" height="1" fill="#D590AE"/></g>'
    )
    tail = (
        '<g transform="translate(14 11.5)"><g>'
        '<animateTransform attributeName="transform" type="rotate" values="0;0;10;-6;0" '
        'keyTimes="0;0.55;0.68;0.8;1" dur="4.3s" begin="-0.5s" repeatCount="indefinite"/>'
        f'<g transform="translate(-14 -11.5)"><g transform="translate(13 6)">{tail_art}</g></g></g></g>'
    )
    head = f'<g>{_tabby_head_anim()}{head_art}{closed_eyes}{chew}</g>'
    return (
        f'<g transform="translate(712 {CAT_Y}) scale({SCALE})" shape-rendering="crispEdges" aria-hidden="true">'
        f'{tail}<g transform="translate(0 6)">{body_art}</g>{head}</g>'
    )


# --------------------------------------------------------------------------
# Orange cat motion plans
# --------------------------------------------------------------------------
def _orange_front_still(x=HOME_X, closed=False):
    closed_svg = ""
    if closed:
        closed_svg = (
            '<g fill="#D7854B"><rect x="5" y="5" width="1" height="1"/><rect x="10" y="5" width="1" height="1"/></g>'
            '<g fill="#3E291F"><rect x="4" y="5" width="2" height="1"/><rect x="9" y="5" width="2" height="1"/></g>'
        )
    return (
        f'<g transform="translate({x} {CAT_Y}) scale({SCALE})" shape-rendering="crispEdges" aria-hidden="true">'
        f'{art(ORANGE_FRONT, ORANGE_COLORS)}{closed_svg}</g>'
    )


def _window_attr(plan, windows, default="0"):
    """Discrete 0/1 opacity track. Each segment is evaluated at its midpoint so
    floating point errors at window edges cannot shift the whole window."""
    loop = plan["loop"]
    bounds = {0.0, round(loop, 4)}
    for start, end in windows:
        bounds.add(round(start, 4))
        bounds.add(round(end, 4))
    ordered = sorted(bounds)
    kt, vals = [], []
    for i in range(len(ordered) - 1):
        mid = (ordered[i] + ordered[i + 1]) / 2
        value = "1" if any(start < mid < end for start, end in windows) else default
        kt.append(_t(ordered[i], loop))
        vals.append(value)
    kt.append("1")
    vals.append(default)
    return (
        f'attributeName="opacity" values="{";".join(vals)}" keyTimes="{";".join(kt)}" '
        f'calcMode="discrete" dur="{loop:.3f}s" repeatCount="indefinite"'
    )


def _orange_static_motion(behavior):
    breath = (
        '<animateTransform attributeName="transform" type="translate" values="0 0;0 1;0 0" '
        'keyTimes="0;0.5;1" dur="3.6s" repeatCount="indefinite"/>'
    )
    hop = ""
    if behavior == "celebrate":
        breath = ""
        hop = (
            '<animateTransform attributeName="transform" type="translate" values="0 0;0 0;0 -4;0 -8;0 -5;0 -2;0 0" '
            'keyTimes="0;0.45;0.55;0.65;0.75;0.85;1" calcMode="discrete" dur="1.1s" repeatCount="indefinite"/>'
        )
    closed = ""
    if behavior == "sleep":
        closed = (
            '<g fill="#D7854B"><rect x="5" y="5" width="1" height="1"/><rect x="10" y="5" width="1" height="1"/></g>'
            '<g fill="#3E291F"><rect x="4" y="5" width="2" height="1"/><rect x="9" y="5" width="2" height="1"/></g>'
        )
    x = 366 if behavior == "celebrate" else HOME_X
    return (
        f'<g transform="translate({x} {CAT_Y})"><g>{breath}{hop}'
        f'<g transform="scale({SCALE})" shape-rendering="crispEdges">{art(ORANGE_FRONT, ORANGE_COLORS)}{closed}</g>'
        f'</g></g>'
    )


def _confetti():
    cols = ["#AA4D88", "#EAB8D2", "#D7854B", "#6E2B4C", "#EAB8D2", "#AA4D88"]
    out = []
    for i, col in enumerate(cols):
        x = 170 + i * 96
        y = 24 + (i % 3) * 10
        begin = round(i * 0.3, 2)
        out.append(
            f'<rect x="{x}" y="{y}" width="3" height="3" fill="{col}" opacity="0">'
            f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.15;0.8;1" dur="1.8s" begin="{begin}s" repeatCount="indefinite"/>'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;0 60" dur="1.8s" begin="{begin}s" repeatCount="indefinite"/></rect>'
        )
    return "".join(out)


def _sleep_z():
    out = []
    for i, (dx, dy, begin, size) in enumerate([(52, -4, "0s", 11), (66, -14, "1.1s", 13), (82, -26, "2.2s", 15)]):
        out.append(
            f'<text x="{HOME_X + dx}" y="{CAT_Y + dy}" font-size="{size}" fill="#EAB8D2" class="mono" opacity="0">z'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;6 -16" dur="3.3s" begin="{begin}" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;0.9;0.2;0" keyTimes="0;0.25;0.75;1" dur="3.3s" begin="{begin}" repeatCount="indefinite"/></text>'
        )
    return "".join(out)


# --------------------------------------------------------------------------
# Scene assembly
# --------------------------------------------------------------------------
def _load_fixtures():
    return json.loads(FIXTURES.read_text(encoding="utf-8"))


def resolve_state(state, fixtures):
    fixtures = fixtures or _load_fixtures()
    if state in fixtures["fixtures"]:
        spec = fixtures["fixtures"][state]
        return spec["behavior"], spec["caption"]
    if state in fixtures.get("upstream_fallbacks", {}):
        spec = fixtures["upstream_fallbacks"][state]
        return spec["behavior"], spec["caption"]
    known = ", ".join(sorted(list(fixtures["fixtures"]) + list(fixtures.get("upstream_fallbacks", {}))))
    raise ValueError(f"Unknown footer state {state!r}. Known: {known}")


YARN_ROLL = [
    # seconds, x offset, y offset from the strike. Speeds rise briefly, then fall to zero.
    (0.0, 0, 0), (0.08, 7, -5), (0.16, 17, 0), (0.28, 33, -1.5), (0.45, 55, 0),
    (0.7, 82, 0), (1.05, 113, 0), (1.45, 138, 0), (1.85, 150.5, 0),
    (2.15, 152.8, 0), (2.3, 153, 0),
]
CHASE1_HOP = [-4, -5, -8, -16, -20, -22, -24, -24, -22, -21, -20, -12, -5, 0]
WALK_HOP = [-2, -6, -8, -4, 0]
CHASE2_BOUNCE = WALK_HOP * 6 + [0]


def _dedupe(keys):
    """Sort (time, ...) keys and keep the last value at duplicate times."""
    out = []
    for key in sorted(keys, key=lambda k: k[0]):
        if out and abs(out[-1][0] - key[0]) < 1e-9:
            out[-1] = key
        else:
            out.append(key)
    return out


def _build_plan(tempo=1.0):
    """Build the orange cat loop timeline. tempo 1.0 is the playful loop."""
    walk_dt = (1 / 7) / tempo    # 7 FPS walking steps
    chase_dt = 0.1 / tempo       # 10 FPS running/chase steps
    idle1 = 0.5 / tempo
    approach_steps = 15
    approach_end = idle1 + approach_steps * walk_dt
    strike1 = approach_end + 0.357143 / tempo
    yarn_dur = 2.3 / tempo
    yarn1_end = strike1 + yarn_dur
    chase1_start = strike1 + 0.15 / tempo
    chase1_steps = 14
    chase1_end = chase1_start + chase1_steps * chase_dt
    turn_time = chase1_end + 0.06 / tempo
    greeting_start = chase1_end + 0.2 / tempo
    bubble_start = greeting_start
    bubble_reveal_end = bubble_start + 3.0
    bubble_fade_start = bubble_reveal_end + 4.0
    bubble_end = bubble_fade_start + 0.5
    strike2 = bubble_end + 0.2 / tempo
    yarn2_duration = 5.0 / tempo
    yarn2_end = strike2 + yarn2_duration
    chase2_start = strike2 + 0.15 / tempo
    chase2_steps = 31
    chase2_end = chase2_start + chase2_steps * chase_dt
    pause_start = greeting_start
    pause_end = strike2
    recovery_start = yarn2_end + 0.15 / tempo
    recovery_duration = 4.8 / tempo
    recovery_end = recovery_start + recovery_duration
    recovery_steps = 20
    recovery_walk_dt = recovery_duration / recovery_steps
    return_start = recovery_end
    return_steps = 18
    return_end = return_start + return_steps * walk_dt
    loop = math.ceil((return_end + 0.8 / tempo) * 2) / 2
    return {
        "tempo": tempo, "walk_dt": walk_dt, "chase_dt": chase_dt, "idle1": idle1,
        "approach_steps": approach_steps, "approach_end": approach_end,
        "strike1": strike1, "yarn1_end": yarn1_end,
        "chase1_start": chase1_start, "chase1_steps": chase1_steps, "chase1_end": chase1_end,
        "turn_time": turn_time, "strike2": strike2, "yarn2_end": yarn2_end,
        "chase2_start": chase2_start, "chase2_steps": chase2_steps, "chase2_end": chase2_end,
        "pause_start": pause_start, "pause_end": pause_end,
        "greeting_start": greeting_start, "bubble_start": bubble_start,
        "bubble_reveal_end": bubble_reveal_end, "bubble_fade_start": bubble_fade_start,
        "bubble_end": bubble_end, "yarn2_duration": yarn2_duration,
        "recovery_start": recovery_start, "recovery_duration": recovery_duration,
        "recovery_end": recovery_end, "recovery_steps": recovery_steps,
        "recovery_walk_dt": recovery_walk_dt,
        "return_start": return_start, "return_steps": return_steps, "return_end": return_end,
        "loop": loop,
    }


def _plan_for(behavior):
    if behavior == "playful":
        return _build_plan(1.0)
    if behavior == "zoomies":
        return _build_plan(1.6)
    return None


def _cat_translate_anim(plan):
    walk_dt, chase_dt = plan["walk_dt"], plan["chase_dt"]
    keys = []

    def add(t, x, y):
        keys.append((round(t, 6), x, y))

    add(0, HOME_X, CAT_Y)
    add(plan["idle1"], HOME_X, CAT_Y)
    for k in range(1, plan["approach_steps"] + 1):
        y = CAT_Y + WALK_HOP[(k - 1) % len(WALK_HOP)]
        add(plan["idle1"] + k * walk_dt, HOME_X + 18 * k, y)
    add(plan["strike1"], BAT_R_X, CAT_Y)
    for k in range(1, plan["chase1_steps"] + 1):
        add(plan["chase1_start"] + k * chase_dt, BAT_R_X + 18 * k, CAT_Y + CHASE1_HOP[k - 1])
    add(plan["turn_time"], BAT_L_X, CAT_Y)
    for k in range(1, plan["chase2_steps"] + 1):
        add(plan["chase2_start"] + k * chase_dt, BAT_L_X - 18 * k, CAT_Y + CHASE2_BOUNCE[k - 1])
    add(plan["pause_start"], PAUSE_X, CAT_Y)
    add(plan["strike2"], BAT_L_X, CAT_Y)
    add(plan["chase2_end"], CHASE_LEFT_X, CAT_Y)
    add(plan["recovery_start"], CHASE_LEFT_X, CAT_Y)
    for k in range(1, plan["recovery_steps"] + 1):
        y = CAT_Y + WALK_HOP[(k - 1) % len(WALK_HOP)]
        add(plan["recovery_start"] + k * plan["recovery_walk_dt"],
            CHASE_LEFT_X + (RECOVERY_X - CHASE_LEFT_X) * k / plan["recovery_steps"], y)
    add(plan["return_start"], RECOVERY_X, CAT_Y)
    for k in range(1, plan["return_steps"] + 1):
        y = CAT_Y if k == plan["return_steps"] else CAT_Y + WALK_HOP[(k - 1) % len(WALK_HOP)]
        add(plan["return_start"] + k * walk_dt,
            RECOVERY_X - (RECOVERY_X - HOME_X) * k / plan["return_steps"], y)
    add(plan["loop"], HOME_X, CAT_Y)

    keys = _dedupe(keys)
    loop = plan["loop"]
    kt = ";".join(_t(t, loop) for t, _, _ in keys)
    vals = ";".join(f"{x} {y}" for _, x, y in keys)
    return (
        f'<animateTransform attributeName="transform" type="translate" values="{vals}" '
        f'keyTimes="{kt}" calcMode="discrete" dur="{loop:.3f}s" repeatCount="indefinite"/>'
    )


def _yarn_translate_anim(plan):
    tempo = plan["tempo"]
    keys = [(0.0, 0, 0), (plan["strike1"], 0, 0)]
    for dt, x, y in YARN_ROLL[1:]:
        keys.append((round(plan["strike1"] + dt / tempo, 6), x, y))
    keys.append((round(plan["strike2"], 6), YARN_SHIFT, 0))
    left_distance = YARN_X + YARN_SHIFT - FAR_YARN_X
    for dt, x, y in YARN_ROLL[1:]:
        t = plan["strike2"] + (dt / 2.3) * plan["yarn2_duration"]
        offset = YARN_SHIFT - (x / YARN_SHIFT) * left_distance
        keys.append((round(t, 6), offset, y))
    far_offset = FAR_YARN_X - YARN_X
    keys.append((round(plan["yarn2_end"], 6), far_offset, 0))
    keys.append((round(plan["recovery_start"], 6), far_offset, 0))
    for dt, x, y in YARN_ROLL[1:]:
        t = plan["recovery_start"] + (dt / 2.3) * plan["recovery_duration"]
        offset = far_offset + (x / YARN_SHIFT) * (-far_offset)
        keys.append((round(t, 6), offset, y * 0.55))
    keys.append((round(plan["recovery_end"], 6), 0, 0))
    keys.append((round(plan["loop"], 6), 0, 0))
    keys = _dedupe(keys)
    loop = plan["loop"]
    kt = ";".join(_t(t, loop) for t, _, _ in keys)
    vals = ";".join(f"{_num(x)} {_num(y)}" for _, x, y in keys)
    return (
        f'<animateTransform attributeName="transform" type="translate" values="{vals}" '
        f'keyTimes="{kt}" calcMode="linear" dur="{loop:.3f}s" repeatCount="indefinite"/>'
    )


def _num(value):
    value = round(value, 4)
    return str(int(value)) if value == int(value) else f"{value:g}"


def _yarn_motion(plan):
    return f'<g>{_yarn_translate_anim(plan)}{_yarn()}</g>'


def _paw_translate_anim(plan):
    tempo = plan["tempo"]
    keys = [(0.0, "0 0")]
    for strike in (plan["strike1"], plan["strike2"]):
        keys += [
            (round(strike - 0.1 / tempo, 6), "0 0"),
            (round(strike, 6), "3 0"),
            (round(strike + 0.2 / tempo, 6), "3 0"),
            (round(strike + 0.3 / tempo, 6), "0 0"),
        ]
    keys.append((round(plan["loop"], 6), "0 0"))
    keys = _dedupe(keys)
    loop = plan["loop"]
    kt = ";".join(_t(t, loop) for t, _ in keys)
    vals = ";".join(v for _, v in keys)
    return (
        f'<animateTransform attributeName="transform" type="translate" values="{vals}" '
        f'keyTimes="{kt}" calcMode="discrete" dur="{loop:.3f}s" repeatCount="indefinite"/>'
    )


def _toggle_anim(visible_values, dur, begin, repeats):
    return (
        f'<animate attributeName="opacity" values="{visible_values}" keyTimes="0;0.5;1" '
        f'calcMode="discrete" dur="{dur:.4f}s" begin="{begin:.4f}s" repeatCount="{repeats}"/>'
    )


def _orange_loop_motion(plan):
    """Orange cat: push right, greet, roll/chase left, recover yarn and return."""
    tempo = plan["tempo"]
    loop = plan["loop"]
    walk_dur, chase_dur = 2 * plan["walk_dt"], 2 * plan["chase_dt"]

    front_anim = _window_attr(plan, [
        (0.0, plan["idle1"]), (plan["pause_start"], plan["strike2"]), (plan["return_end"], loop),
    ])
    right_anim = _window_attr(plan, [
        (plan["idle1"], plan["turn_time"]),
        (plan["recovery_start"], plan["recovery_end"]),
    ])
    left_anim = _window_attr(plan, [
        (plan["strike2"], plan["recovery_start"]),
        (plan["return_start"], plan["return_end"]),
    ])
    paw_r_anim = _window_attr(plan, [(plan["strike1"] - 0.1 / tempo, plan["strike1"] + 0.3 / tempo)])
    paw_l_anim = _window_attr(plan, [(plan["strike2"] - 0.1 / tempo, plan["strike2"] + 0.3 / tempo)])

    closed_eyes = (
        '<g opacity="0"><animate attributeName="opacity" values="0;1;0" keyTimes="0;0.94;0.96" '
        'calcMode="discrete" dur="4.2s" begin="1.0s" repeatCount="indefinite"/>'
        '<g fill="#D7854B"><rect x="5" y="5" width="1" height="1"/><rect x="10" y="5" width="1" height="1"/></g>'
        '<g fill="#3E291F"><rect x="4" y="5" width="2" height="1"/><rect x="9" y="5" width="2" height="1"/></g></g>'
    )
    front = f'<g><animate {front_anim}/>{art(ORANGE_FRONT, ORANGE_COLORS)}{closed_eyes}</g>'

    right_toggles = [
        (walk_dur, plan["idle1"], int((plan["approach_end"] - plan["idle1"]) // walk_dur)),
        (chase_dur, plan["chase1_start"], int((plan["chase1_end"] - plan["chase1_start"]) // chase_dur)),
        (2 * plan["recovery_walk_dt"], plan["recovery_start"], plan["recovery_steps"] // 2),
    ]
    right_a = "".join(_toggle_anim("1;0;1", d, b, r) for d, b, r in right_toggles)
    right_b = "".join(_toggle_anim("0;1;0", d, b, r) for d, b, r in right_toggles)
    side_right = (
        f'<g><animate {right_anim}/>'
        f'<g>{right_a}{art(ORANGE_WALK_A, ORANGE_COLORS)}</g>'
        f'<g opacity="0">{right_b}{art(ORANGE_WALK_B, ORANGE_COLORS)}</g></g>'
    )

    left_toggles = [
        (chase_dur, plan["chase2_start"], int((plan["chase2_end"] - plan["chase2_start"]) // chase_dur)),
        (walk_dur, plan["return_start"], int(plan["return_steps"] // 2)),
    ]
    left_a = "".join(_toggle_anim("1;0;1", d, b, r) for d, b, r in left_toggles)
    left_b = "".join(_toggle_anim("0;1;0", d, b, r) for d, b, r in left_toggles)
    mirror = 'transform="translate(18 0) scale(-1 1)"'
    side_left = (
        f'<g><animate {left_anim}/>'
        f'<g {mirror}><g>{left_a}{art(ORANGE_WALK_A, ORANGE_COLORS)}</g>'
        f'<g opacity="0">{left_b}{art(ORANGE_WALK_B, ORANGE_COLORS)}</g></g></g>'
    )

    paw_anim = _paw_translate_anim(plan)
    paw_r = (
        f'<g opacity="0"><animate {paw_r_anim}/>'
        f'<g>{paw_anim}<g transform="translate(15 9)">{art(PAW, ORANGE_COLORS)}</g></g></g>'
    )
    paw_l = (
        f'<g opacity="0"><animate {paw_l_anim}/>'
        f'<g {mirror}><g>{paw_anim}<g transform="translate(15 9)">{art(PAW, ORANGE_COLORS)}</g></g></g></g>'
    )

    return (
        f'<g aria-hidden="true">{_cat_translate_anim(plan)}'
        f'<g transform="scale({SCALE})" shape-rendering="crispEdges">'
        f'{front}{side_right}{side_left}{paw_r}{paw_l}</g></g>'
    )


def render(state="content", fixtures=None):
    fixtures = fixtures or _load_fixtures()
    behavior, caption = resolve_state(state, fixtures)
    template = TEMPLATE.read_text(encoding="utf-8")
    for marker in ("<!-- SCENE_MOTION -->", "<!-- SCENE_STILL -->"):
        if marker not in template:
            raise RuntimeError(f"Footer template placeholder missing: {marker}")

    plan = _plan_for(behavior)
    bubble_window = (
        plan["bubble_start"], plan["bubble_reveal_end"], plan["bubble_fade_start"],
        plan["bubble_end"], plan["loop"],
    ) if plan else None

    # ---- motion layer ----
    motion = ['<g class="motion" aria-hidden="true">', _stars(True)]
    if plan:
        motion.append(_yarn_motion(plan))
        motion.append(_orange_loop_motion(plan))
    else:
        motion.append(_yarn())
        motion.append(_orange_static_motion(behavior))
        if behavior == "sleep":
            motion.append(_sleep_z())
        if behavior == "celebrate":
            motion.append(_confetti())
    motion.append(_tabby(True))
    motion.append(_bowl())
    motion.append(_bubble(True, bubble_window))
    motion.append("</g>")

    # ---- still / reduced-motion layer ----
    still_x = PAUSE_X if plan else HOME_X
    still = ['<g class="still" aria-hidden="true">', _stars(False)]
    still.append(_orange_front_still(x=still_x, closed=(behavior == "sleep")))
    if behavior == "sleep":
        still.append(
            f'<text x="{HOME_X + 62}" y="{CAT_Y - 2}" font-size="13" fill="#EAB8D2" class="mono">z</text>'
        )
    still.append(_yarn())
    still.append(_tabby(False))
    still.append(_bowl())
    still.append(_bubble(False, None))
    still.append("</g>")

    svg = template.replace("<!-- SCENE_MOTION -->", "\n".join(motion))
    svg = svg.replace("<!-- SCENE_STILL -->", "\n".join(still))
    return svg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", default="content", help="Local fixture or upstream YourTomo state name.")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--all-fixtures", type=Path, metavar="DIR", help="Render every local fixture to DIR/<name>.svg.")
    args = parser.parse_args()

    fixtures = _load_fixtures()
    if args.all_fixtures:
        args.all_fixtures.mkdir(parents=True, exist_ok=True)
        for name in fixtures["fixtures"]:
            out = args.all_fixtures / f"{name}.svg"
            out.write_text(render(name, fixtures), encoding="utf-8")
        print(f"Rendered {len(fixtures['fixtures'])} footer fixtures to {args.all_fixtures}.")
        return

    svg = render(args.state, fixtures)
    output = args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    if not output.exists() or output.read_text(encoding="utf-8") != svg:
        temporary = output.with_suffix(output.suffix + ".tmp")
        temporary.write_text(svg, encoding="utf-8")
        temporary.replace(output)
    print(f"Rendered footer state {args.state!r}.")


if __name__ == "__main__":
    main()
