"""Render the self-contained profile header SVG.

Phase 1 uses local fixture repository names. The live GitHub GraphQL path is
kept for Phase 4 but is never enabled by default.
"""
import argparse
import json
import os
from pathlib import Path
from xml.sax.saxutils import escape
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "scripts/header-template.svg"
OUTPUT = ROOT / "assets/header.svg"

MAX_REPOS = 6
MAX_NAME_LENGTH = 28
TRUNCATE_AT = 25

# Example names from the approved draft. These are fixtures, not verified pins.
FIXTURE_NAMES = [
    "AlgoTrack",
    "DocuVerse",
    "Reva Tech",
    "NeuralNotes",
    "OrbitKit",
    "SystemsLab",
]
FIXTURE_SOURCE_NOTE = "sample fixture \u00b7 not live pins"

QUERY = """query($login: String!) {
  user(login: $login) {
    pinnedItems(first: 6, types: [REPOSITORY]) {
      nodes { ... on Repository { name isPrivate } }
    }
  }
}"""


def get_pins(login, token):
    """Fetch public pinned repository names from GitHub GraphQL (Phase 4)."""
    if not isinstance(login, str) or not login.strip():
        raise RuntimeError("A GitHub profile login is required; existing header preserved.")
    if not isinstance(token, str) or not token:
        raise RuntimeError("A GitHub token is required; existing header preserved.")
    req = Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "notansh-profile-header",
        },
    )
    try:
        with urlopen(req, timeout=20) as res:
            payload = json.load(res)
    except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        # Do not include response bodies or request headers, which could contain secrets.
        raise RuntimeError(f"GitHub pinned repository request failed ({type(exc).__name__}); existing header preserved.") from None

    if not isinstance(payload, dict) or payload.get("errors"):
        raise RuntimeError("GitHub GraphQL returned an invalid response; existing header preserved.")
    try:
        user = payload["data"]["user"]
        if user is None:
            raise ValueError
        nodes = user["pinnedItems"]["nodes"]
        if not isinstance(nodes, list):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise RuntimeError("GitHub GraphQL response is missing pinned repository data; existing header preserved.") from None

    names = []
    for node in nodes:
        if not isinstance(node, dict) or node.get("isPrivate") is not False:
            continue
        name = node.get("name")
        if isinstance(name, str) and sanitize_name(name):
            names.append(sanitize_name(name))
        if len(names) == MAX_REPOS:
            break
    return names


def _is_xml_char(ch):
    code = ord(ch)
    return (
        code in (0x9, 0xA, 0xD)
        or 0x20 <= code <= 0xD7FF
        or 0xE000 <= code <= 0xFFFD
        or 0x10000 <= code <= 0x10FFFF
    )


def sanitize_name(name):
    """Return a single-line, XML-safe repository label."""
    text = "".join(ch for ch in str(name) if _is_xml_char(ch) and ch >= " ")
    return text.strip()


def truncate_name(name):
    if len(name) <= MAX_NAME_LENGTH:
        return name
    return name[:TRUNCATE_AT] + "..."


def _escape_text(text):
    return escape(text, {'"': "&quot;", "'": "&apos;"})


def _render_rows(names):
    prepared = []
    for name in names:
        if len(prepared) >= MAX_REPOS:
            break
        cleaned = sanitize_name(name)
        if cleaned:
            prepared.append(cleaned)

    if not prepared:
        return (
            '<g class="pinned-empty">\n'
            '<text x="723" y="148" text-anchor="middle" fill="#BD9AB0" font-size="12" class="mono">'
            "No pinned repositories yet</text>\n"
            '<text x="723" y="167" text-anchor="middle" fill="#8E6F84" font-size="10" class="mono">'
            "public pins will appear here</text>\n"
            "</g>"
        )

    rows = []
    for index, name in enumerate(prepared):
        y = 116 + 19 * index
        label = _escape_text(truncate_name(name))
        rows.append(
            f'<circle cx="599" cy="{y - 4}" r="3" fill="#AA4D88"/>'
            f'<text x="614" y="{y}" fill="#D4ABC5" font-size="13" class="mono">{label}</text>'
        )
    return "\n".join(rows)


def _render_source_note(fixture):
    if not fixture:
        return ""
    return (
        f'<text x="614" y="229" fill="#A8879E" font-size="9.5" class="mono">'
        f"{_escape_text(FIXTURE_SOURCE_NOTE)}</text>"
    )


def render(names, fixture=False):
    """Render the template with safe, ordered repository labels."""
    svg = TEMPLATE.read_text(encoding="utf-8")
    if "<!-- PINNED_ROWS -->" not in svg or "<!-- PINNED_SOURCE -->" not in svg:
        raise RuntimeError("Header template placeholders are missing.")
    svg = svg.replace("<!-- PINNED_ROWS -->", _render_rows(names))
    svg = svg.replace("<!-- PINNED_SOURCE -->", _render_source_note(fixture))
    return svg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--login", default="Garvaansh")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument(
        "--fixture",
        action="store_true",
        help="Render the bundled sample names (default when no mode is given).",
    )
    parser.add_argument(
        "--count",
        type=int,
        choices=range(0, MAX_REPOS + 1),
        default=3,
        help="Number of fixture names to render (0-6).",
    )
    parser.add_argument(
        "--preview",
        nargs="*",
        metavar="NAME",
        help="Render local sample names without contacting GitHub.",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Fetch public pinned repositories from GitHub (Phase 4 only).",
    )
    args = parser.parse_args()

    if args.live and args.preview is not None:
        parser.error("--live and --preview cannot be used together.")

    if args.live:
        token = os.getenv("PROFILE_READ_TOKEN") or os.getenv("GITHUB_TOKEN")
        if not token:
            parser.error("Set GITHUB_TOKEN or PROFILE_READ_TOKEN for --live.")
        try:
            names = get_pins(args.login, token)
        except RuntimeError as exc:
            parser.exit(1, f"error: {exc}\n")
        fixture = False
    elif args.preview is not None:
        names = args.preview
        fixture = True
    else:
        names = FIXTURE_NAMES[: args.count]
        fixture = True

    svg = render(names, fixture=fixture)
    output = args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    if not output.exists() or output.read_text(encoding="utf-8") != svg:
        temporary = output.with_suffix(output.suffix + ".tmp")
        temporary.write_text(svg, encoding="utf-8")
        temporary.replace(output)
    mode = "fixture" if fixture else "live"
    print(f"Rendered {min(len(names), MAX_REPOS)} repository names ({mode}).")


if __name__ == "__main__":
    main()
