"""Draws the post and project tiles and lists them in README.md. Standard library only."""
import base64, html, re, sys, time, urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

FEED = "https://iakovlev.blog/feed.xml"
MAX_POSTS = 4
POST_COLOURS = ["#ffd23f", "#ff8f7c", "#6fe3c4", "#ff9ccf"]
# title, short description, link, icon in resources, background, text colour; each gets a wide tile
PROJECTS = [
    ("FileTransfer", "Send photos, videos, files and text directly between iPhone, iPad and Mac",
     "https://iakovlev.blog/filetransfer/", "filetransfer.png", "#2f7bff", "#ffffff"),
    ("Lamp Control", "Control Smart Life lamps from your iPhone over Wi-Fi, without the cloud",
     "https://github.com/qstrnd/LampControl", "lampcontrol.png", "#8b6cff", "#ffffff"),
    ("Nounce", "Hear a word, say it, and see how closely your pronunciation matches",
     "https://github.com/qstrnd/Nounce", "nounce.png", "#ff5f6d", "#ffffff"),
]
INK = "#0c1a30"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
ROOT = Path(__file__).resolve().parent.parent
TILES = ROOT / "resources" / "tiles"


def fetch(url, tries=4, wait=60):
    """The site can be briefly unavailable, so try again before failing."""
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                return response.read()
        except OSError as error:
            print(f"Try {attempt} of {tries} failed: {error}", file=sys.stderr)
            if attempt == tries:
                raise
            time.sleep(wait)


def read_posts(feed):
    atom = "{http://www.w3.org/2005/Atom}"
    posts = []
    for entry in ET.fromstring(feed).iter(atom + "entry"):
        title = " ".join(entry.findtext(atom + "title", "").split())
        link = next((l.get("href", "") for l in entry.iter(atom + "link") if l.get("rel", "alternate") == "alternate"), "")
        published = entry.findtext(atom + "published", "")
        if title and link.startswith("https://") and published:
            posts.append((published, title, link))
    if not posts:
        raise SystemExit("No posts in the feed, README left as it was")
    posts.sort(reverse=True)
    # The feed's dates are already in the blog's own time zone
    return [(title, link, date.fromisoformat(published[:10])) for published, title, link in posts[:MAX_POSTS]]


def wrap(text, width, lines=3):
    # A word wider than the tile is split
    words = [w[i : i + width] for w in text.split() for i in range(0, len(w), width)]
    out = [""]
    for word in words:
        joined = f"{out[-1]} {word}".strip()
        if len(joined) > width:
            out.append(word)
        else:
            out[-1] = joined
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1][: width - 1].rstrip(" ,.:;-") + "…"
    return out


def tile(name, title, note, colour, ink):
    def draw(suffix, w, h, pad, radius, inset, size, step, small, per_line):
        rows = "".join(
            f'<text x="{inset}" y="{inset + size * .72 + i * step:.0f}" font-size="{size}" font-weight="750" letter-spacing="{-size / 45:.1f}">{html.escape(row)}</text>'
            for i, row in enumerate(wrap(title, per_line)))
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
               f'<rect x="{pad}" y="2" width="{w - 2 * pad}" height="{h - 2 * pad}" rx="{radius}" fill="{colour}"/>'
               f'<g fill="{ink}" font-family="{FONT}">{rows}'
               f'<text x="{inset}" y="{h - inset}" font-size="{small}" font-weight="500">{html.escape(note)}</text></g></svg>\n')
        (TILES / f"{name}{suffix}.svg").write_text(svg, encoding="utf-8")

    draw("", 424, 250, 5, 28, 30, 36, 42, 24, 19)
    draw("-small", 212, 150, 3, 18, 17, 19, 23, 14, 18)


def wide_tile(name, title, note, icon, colour, ink):
    data = base64.b64encode((ROOT / "resources" / icon).read_bytes()).decode()

    def draw(suffix, w, h, pad, radius, side, x, y, title_at, title_size, note_at, size, step, per_line):
        rows = "".join(f'<text x="{note_at[0]}" y="{note_at[1] + i * step}" font-size="{size}" font-weight="500">{html.escape(row)}</text>'
                       for i, row in enumerate(wrap(note, per_line, 2)))
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
               f'<rect x="{pad}" y="2" width="{w - 2 * pad}" height="{h - 2 * pad}" rx="{radius}" fill="{colour}"/>'
               f'<image href="data:image/png;base64,{data}" x="{x}" y="{y}" width="{side}" height="{side}"/>'
               f'<g fill="{ink}" font-family="{FONT}">'
               f'<text x="{title_at[0]}" y="{title_at[1]}" font-size="{title_size}" font-weight="750" letter-spacing="{-title_size / 45:.1f}">{html.escape(title)}</text>'
               f'{rows}</g></svg>\n')
        (TILES / f"{name}{suffix}.svg").write_text(svg, encoding="utf-8")

    draw("", 848, 196, 5, 28, 124, 36, 33, (188, 77), 38, (189, 115), 24, 32, 50)
    draw("-small", 424, 176, 5, 28, 68, 26, 23, (110, 67), 30, (27, 122), 19, 25, 42)


def markup(name, title, note, link, width):
    path = f"./resources/tiles/{name}"
    return (f'<a href="{html.escape(link)}"><picture><source media="(max-width: 600px)" srcset="{path}-small.svg">'
            f'<img src="{path}.svg" width="{width}" alt="{html.escape(f"{title}, {note}")}"></picture></a>')


def fill(readme, tag, tiles):
    # No spaces between the tiles: a space would push the second one to a new line
    new, count = re.subn(rf"(<!-- {tag}:START -->\n).*?(<!-- {tag}:END -->)",
                         lambda m: f"{m[1]}<p>{''.join(tiles)}</p>\n{m[2]}", readme, flags=re.S)
    if count != 1:
        raise SystemExit(f"README.md needs exactly one {tag}:START and {tag}:END pair")
    return new


def main():
    posts = read_posts(fetch(sys.argv[1] if len(sys.argv) > 1 else FEED))
    posts = [(f"post-{i + 1}", title, f"{day:%b} {day.day}, {day.year}", link, POST_COLOURS[i % len(POST_COLOURS)])
             for i, (title, link, day) in enumerate(posts)]
    projects = [(f"project-{i + 1}", *project) for i, project in enumerate(PROJECTS)]

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    readme = fill(readme, "POSTS", [markup(name, title, note, link, "50%") for name, title, note, link, _ in posts])
    readme = fill(readme, "PROJECTS", [markup(name, title, note, link, "100%") for name, title, note, link, *_ in projects])

    TILES.mkdir(parents=True, exist_ok=True)
    for old in TILES.glob("*.svg"):
        old.unlink()
    for name, title, note, _, colour in posts:
        tile(name, title, note, colour, INK)
    for name, title, note, _, icon, colour, ink in projects:
        wide_tile(name, title, note, icon, colour, ink)
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    print(f"{len(posts)} posts, {len(projects)} projects")


if __name__ == "__main__":
    main()
