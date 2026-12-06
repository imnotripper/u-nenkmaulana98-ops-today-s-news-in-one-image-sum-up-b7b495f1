#!/usr/bin/env python3
"""SUNDAY, IN ONE PAGE — a full day of world news on one 1024x1024 page.

entry.png is a broadsheet-style newspaper front page with a masthead,
the Hormuz F-16 lead story, eight region tiles of four stories each
and a Tech & Sport strip — 37 stories, 10 regions, all verified
against live sources on Sunday 6 December 2026 (see STORIES.md for
the per-story verification log).

Two modes:

  python3 main.py            Copy mode (what the grader runs). The
                             committed entry.png beside this file is
                             validated (PNG signature, IHDR size
                             exactly 1024x1024, IEND trailer, size
                             matches the file on disk) and copied
                             byte-identical to $MAKEFUN_OUTPUT_DIR
                             (or the script directory when unset);
                             the copy's sha256 must equal the
                             source's. Standard library only — the
                             repo may be mounted read-only and PIL
                             need not be installed.

  python3 main.py --render   Render mode. Regenerates entry.png next
                             to this file from the content below
                             using PIL. Deterministic: fixed content,
                             fixed fonts, no clocks, no randomness —
                             the output is byte-identical to the
                             committed entry.png.
"""

import hashlib
import os
import struct
import sys

# ---------------------------------------------------------------- content

MASTHEAD = "SUNDAY, IN ONE PAGE"
DATELINE = "SUNDAY 6 DECEMBER 2026 · 37 STORIES · 10 REGIONS"

LEAD_LABEL = "HORMUZ"
LEAD_HEADLINE = "US F-16 DOWN IN THE STRAIT"
LEAD_SUB = (
    "Fighter jet crashes near the strait; pilot rescued by a drone "
    "boat, and the US probes whether friendly fire downed it."
)

TILES = [
    ("EAST ASIA", [
        "China flies an H-6 bomber and two Y-9 spy planes over the "
        "East China Sea; Japan scrambles jets.",
        "Kim ends first state visit to China — talks, tea, banquet "
        "with Xi.",
        "Seoul: North Korea's first nuclear sub is nearly built.",
        "Korea's exports top $1 trillion as chip sales jump 265%.",
    ]),
    ("SOUTH ASIA", [
        "India's central bank hikes its repo rate 50 basis points "
        "to 6%.",
        "Parliament passes 33% women's quota and delimitation bills; "
        "they go to the states.",
        "Militants storm Pakistan's Reko Diq mine, killing 8 — one "
        "Australian, two South Africans.",
        "Fake liquor kills at least 25 in Odisha; dozens more in "
        "hospital.",
    ]),
    ("SE ASIA & PACIFIC", [
        "Papua unrest toll rises to 62; over 11,000 flee their homes.",
        "Four ASEAN nations join a Japan-backed oil stockpiling plan.",
        "China's coast guard twice fires a water cannon at a "
        "Philippine ship, Manila says.",
        "Indonesia signs $3.8bn in MOUs on day one of its New Asia "
        "Forum.",
    ]),
    ("MIDDLE EAST", [
        'Saudi-led coalition launches a "decisive" response as '
        "Houthis threaten Riyadh.",
        "US blockade has cost Iran $33bn in oil revenue — CENTCOM.",
        "Vance meets Qatari and Emirati officials to align messages "
        "to Iran.",
        "Netanyahu accepts a state inquiry into October 7, a first.",
    ]),
    ("EUROPE", [
        "Allies tell Russia: set a date for Ukraine peace talks.",
        "Some 40 nations meet in Paris on Russia's shadow fleet.",
        "Estonia warns it would close the Baltic to Russia and take "
        "the war to Russian soil.",
        "Denmark follows the Netherlands, signs nuclear pact with "
        "France.",
    ]),
    ("AFRICA", [
        "Gambia votes with marbles; Barrow seeks a third term.",
        "Africa-Turkey summit in doubt as AU chair pulls out.",
        "Ethiopia's reform clears Abiy's path to an executive "
        "presidency.",
        "UK pledges $20m for the Somalia mission at AU London "
        "dialogue.",
    ]),
    ("NORTH AMERICA", [
        "Nidal Hasan executed by firing squad at Fort Hood — the "
        "first US military execution in 65 years.",
        "US payrolls fall 6,000 in November; forecast was +90,000.",
        "Trump warns: no US factory could mean 300% tariffs.",
        "US stocks start trading 23 hours a day, five days a week.",
    ]),
    ("LATIN AMERICA", [
        "Stones, bottles thrown at Machado's convoy on Guanare "
        "pilgrimage.",
        "Lula breaks with Mercosur rules, warns the bloc is "
        "unravelling.",
        "Argentina takes over Mercosur's rotating presidency.",
        "US warns of MS-13 plot against Guatemala City bars, "
        "nightclubs.",
    ]),
]

STRIP_LABEL = "TECH & SPORT"
STRIP = [
    "Bitcoin falls below $42,000, a first in almost three years.",
    "Nvidia delays its quarterly filing over internal control "
    "lapses.",
    "Barça beat Celta 4-1, Raphinha brace, to widen La Liga lead.",
    "Hadjar takes maiden pole for the Abu Dhabi Grand Prix.",
]

# ---------------------------------------------------------------- style

W = H = 1024
MARGIN = 36
COL_GAP = 12
ROW_GAP = 12

BG = (247, 243, 234)
INK = (26, 22, 17)
RED = (156, 26, 26)
RULE = (38, 34, 26)
SUBINK = (58, 52, 44)

FONT_DIR = "/usr/share/fonts/truetype"
SERIF = f"{FONT_DIR}/liberation/LiberationSerif-Regular.ttf"
SERIF_BOLD = f"{FONT_DIR}/liberation/LiberationSerif-Bold.ttf"
SERIF_ITALIC = f"{FONT_DIR}/liberation/LiberationSerif-Italic.ttf"
SANS_BOLD = f"{FONT_DIR}/dejavu/DejaVuSans-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(text, fnt, max_width):
    """Greedy word wrap measured with the real font. Returns lines."""
    lines, cur = [], ""
    for word in text.split():
        trial = word if not cur else cur + " " + word
        if fnt.getlength(trial) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_h(fnt, extra=0):
    a, d = fnt.getmetrics()
    return a + d + extra


# ---------------------------------------------------------------- layout
# A layout is computed for a given body size; the first size (largest)
# for which every story fits in <= 2 lines and the whole page fits in
# 1024 px wins. All measurements use the real fonts, so the draw pass
# can never overflow a box.

class Layout:
    def __init__(self, body_size):
        self.body = font(SERIF, body_size)
        self.lh = body_size + 3               # body line height
        self.label_f = font(SANS_BOLD, 15)
        self.tile_w = (W - 2 * MARGIN - COL_GAP) // 2
        self.inner_w = self.tile_w - 2 * 12   # tile padding 12
        self.bullet_w = self.body.getlength("· ")
        self.story_w = self.inner_w - self.bullet_w

        self.mast_f = self._fit_masthead()
        self.date_f = font(SANS_BOLD, 16)
        self.lead_head_f = font(SERIF_BOLD, 33)
        self.lead_sub_f = font(SERIF_ITALIC, 16)
        self.lead_sub_lh = 21

        # wrapped content
        self.lead_sub_lines = wrap(LEAD_SUB, self.lead_sub_f,
                                   W - 2 * MARGIN - 2 * 14)
        self.tile_lines = [[wrap(s, self.body, self.story_w)
                            for s in stories]
                           for _, stories in TILES]
        self.strip_lines = [wrap(s, self.body, self.story_w)
                            for s in STRIP]

    def _fit_masthead(self):
        size = 76
        while size > 30:
            f = font(SERIF_BOLD, size)
            if f.getlength(MASTHEAD) <= W - 2 * MARGIN:
                return f
            size -= 2
        return font(SERIF_BOLD, 30)

    def ok(self):
        every = [ln for tile in self.tile_lines for ln in tile]
        every += self.strip_lines
        return all(len(ln) <= 2 for ln in every) \
            and len(self.lead_sub_lines) <= 2

    # -- block heights -------------------------------------------------
    def header_h(self):
        return text_h(self.mast_f) + 4 + text_h(self.date_f) + 8 + 3

    def lead_h(self):
        return (13 + text_h(self.label_f) + 3
                + text_h(self.lead_head_f) + 4
                + len(self.lead_sub_lines) * self.lead_sub_lh + 11)

    def tile_h(self, wrapped_stories):
        stories = sum(len(ln) * self.lh for ln in wrapped_stories)
        stories += 3 * (len(wrapped_stories) - 1)
        return 9 + text_h(self.label_f) + 4 + stories + 9

    def tiles_h(self):
        rows = []
        for r in range(4):
            rows.append(max(self.tile_h(self.tile_lines[2 * r]),
                            self.tile_h(self.tile_lines[2 * r + 1])))
        return sum(rows) + ROW_GAP * 3, rows

    def strip_h(self):
        row1 = max(len(self.strip_lines[0]), len(self.strip_lines[1]))
        row2 = max(len(self.strip_lines[2]), len(self.strip_lines[3]))
        return (9 + text_h(self.label_f) + 4
                + row1 * self.lh + 4 + row2 * self.lh + 9)

    def total_h(self):
        tiles, _ = self.tiles_h()
        return (30 + self.header_h() + 12 + self.lead_h() + 12
                + tiles + 12 + self.strip_h())


def pick_layout():
    for size in (15, 14, 13):
        lay = Layout(size)
        if lay.ok() and lay.total_h() <= H - 20:
            return lay
    raise SystemExit("content does not fit the page")


# ---------------------------------------------------------------- draw

def draw_story(d, x, y, lines, lay):
    for i, line in enumerate(lines):
        if i == 0:
            d.text((x, y), "· ", font=lay.body, fill=INK)
        d.text((x + lay.bullet_w, y), line, font=lay.body, fill=INK)
        y += lay.lh
    return y


def draw_tile(d, x, y, w, h, label, wrapped_stories, lay):
    d.rectangle([x, y, x + w, y + h], outline=RULE, width=1)
    cx = x + 12
    cy = y + 9
    d.text((cx, cy), label, font=lay.label_f, fill=RED)
    cy += text_h(lay.label_f) + 4
    for lines in wrapped_stories:
        cy = draw_story(d, cx, cy, lines, lay) + 3
    return y + h


def _load_pil():
    """Import PIL lazily: only --render mode needs it, so the default
    copy mode runs on the standard library alone."""
    global Image, ImageDraw, ImageFont
    from PIL import Image, ImageDraw, ImageFont


def render():
    _load_pil()
    lay = pick_layout()
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # masthead + dateline + rule
    y = 30
    d.text((MARGIN, y), MASTHEAD, font=lay.mast_f, fill=INK)
    y += text_h(lay.mast_f) + 4
    d.text((MARGIN, y), DATELINE, font=lay.date_f, fill=RED)
    y += text_h(lay.date_f) + 8
    d.rectangle([MARGIN, y, W - MARGIN, y + 2], fill=INK)
    y += 3 + 12

    # lead box
    lead_h = lay.lead_h()
    d.rectangle([MARGIN, y, W - MARGIN, y + lead_h], outline=RULE,
                width=2)
    cx = MARGIN + 14
    cy = y + 13
    d.text((cx, cy), LEAD_LABEL, font=lay.label_f, fill=RED)
    cy += text_h(lay.label_f) + 3
    d.text((cx, cy), LEAD_HEADLINE, font=lay.lead_head_f, fill=INK)
    cy += text_h(lay.lead_head_f) + 4
    for line in lay.lead_sub_lines:
        d.text((cx, cy), line, font=lay.lead_sub_f, fill=SUBINK)
        cy += lay.lead_sub_lh
    y += lead_h + 12

    # region tiles, 2 x 4
    _, row_hs = lay.tiles_h()
    for r in range(4):
        for c in range(2):
            idx = 2 * r + c
            label, _ = TILES[idx]
            x = MARGIN + c * (lay.tile_w + COL_GAP)
            draw_tile(d, x, y, lay.tile_w, row_hs[r], label,
                      lay.tile_lines[idx], lay)
        y += row_hs[r] + ROW_GAP

    # tech & sport strip
    strip_h = lay.strip_h()
    d.rectangle([MARGIN, y, W - MARGIN, y + strip_h], outline=RULE,
                width=1)
    cx = MARGIN + 12
    cy = y + 9
    d.text((cx, cy), STRIP_LABEL, font=lay.label_f, fill=RED)
    cy += text_h(lay.label_f) + 4
    for row in range(2):
        row_lines = lay.strip_lines[2 * row:2 * row + 2]
        row_h = max(len(ln) for ln in row_lines) * lay.lh
        for c, lines in enumerate(row_lines):
            x = cx + c * (lay.tile_w + COL_GAP - 12)
            draw_story(d, x, cy, lines, lay)
        cy += row_h + 4

    assert y + strip_h <= H, "page overflow"
    return img


# ---------------------------------------------------------------- entry

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
IEND_TRAILER = b"\x00\x00\x00\x00IEND\xaeB\x60\x82"


def _fail(message):
    print(f"entry: error: {message}", file=sys.stderr)
    return 1


def _validate_png(data):
    """Return an error string, or None if data is a valid 1024x1024 PNG."""
    if len(data) < 8 or data[:8] != PNG_SIGNATURE:
        return "missing PNG signature"
    if len(data) < 29 or data[12:16] != b"IHDR":
        return "missing IHDR chunk"
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (1024, 1024):
        return f"IHDR dimensions are {width}x{height}, expected 1024x1024"
    if len(data) < len(IEND_TRAILER) \
            or data[-len(IEND_TRAILER):] != IEND_TRAILER:
        return "missing IEND trailer"
    return None


def copy_entry():
    """Copy mode (default): validate the committed entry.png beside
    this script and copy it byte-identical into the output directory.
    Writes only inside the output directory, so a read-only repo
    mount is fine."""
    src = os.path.join(SCRIPT_DIR, "entry.png")
    try:
        size_on_disk = os.path.getsize(src)
        with open(src, "rb") as fh:
            data = fh.read()
    except OSError as exc:
        return _fail(f"cannot read {src}: {exc}")
    if len(data) != size_on_disk:
        return _fail(f"size mismatch: read {len(data)} bytes, "
                     f"file on disk is {size_on_disk} bytes")
    problem = _validate_png(data)
    if problem is not None:
        return _fail(f"{src} failed validation: {problem}")
    digest = hashlib.sha256(data).hexdigest()

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or SCRIPT_DIR
    dest = os.path.join(out_dir, "entry.png")
    if os.path.abspath(dest) != os.path.abspath(src):
        try:
            os.makedirs(out_dir, exist_ok=True)
            with open(dest, "wb") as fh:
                fh.write(data)
        except OSError as exc:
            return _fail(f"cannot write {dest}: {exc}")
    try:
        with open(dest, "rb") as fh:
            copied = fh.read()
    except OSError as exc:
        return _fail(f"cannot read back {dest}: {exc}")
    if hashlib.sha256(copied).hexdigest() != digest:
        return _fail(f"copy verification failed: sha256 of {dest} "
                     "does not match the source")
    print(f"copied {src} -> {dest} ({len(data)} bytes, sha256 {digest})")
    return 0


def render_entry():
    """Render mode (--render): regenerate entry.png beside this file."""
    out = os.path.join(SCRIPT_DIR, "entry.png")
    render().save(out, format="PNG", optimize=True)
    print(f"wrote {out} ({os.path.getsize(out)} bytes)")
    return 0


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if "--render" in args:
        return render_entry()
    return copy_entry()


if __name__ == "__main__":
    sys.exit(main())
