"""Original pixel font with full Vietnamese support.

Metrics (in font pixels, before ``scale``):

* capitals and ascenders are 7px tall, x-height is 5px, descenders 2px;
* glyphs are proportional, mostly 5px wide, with 1px letter spacing;
* the line box reserves :data:`ASCENT` rows above the capitals so stacked
  Vietnamese marks (e.g. ``Ẳ``) always fit; ``LINE_HEIGHT`` covers
  ascent + caps + descent.

Accented letters are composed at import time from a base glyph plus mark
bitmaps, using Unicode NFD decomposition, so any Latin letter + supported
combining mark works (Vietnamese ``ă â đ ê ô ơ ư`` and the five tones
``◌́ ◌̀ ◌̉ ◌̃ ◌̣``, plus e.g. ``é ü ñ``). Following Vietnamese typography,
acute/grave/hook sit to the *right* of a circumflex (``ấ ầ ẩ``) and stack
above a breve (``ắ ằ ẳ``).

The font is an original design of this repository (CC0).
"""
from __future__ import annotations

import unicodedata

import numpy as np

CAP = 7          # cap height / baseline row is CAP - 1
DESC = 2         # descender rows below the baseline
SPACING = 1      # empty columns between glyphs
LINE_GAP = 1     # default empty rows between wrapped lines

# --------------------------------------------------------------------------
# base glyphs: rows top (cap line) -> bottom; 7 rows, or 9 with descender
# --------------------------------------------------------------------------
_SRC = {
    "A": ".###. #...# #...# ##### #...# #...# #...#",
    "B": "####. #...# #...# ####. #...# #...# ####.",
    "C": ".###. #...# #.... #.... #.... #...# .###.",
    "D": "####. #...# #...# #...# #...# #...# ####.",
    "Đ": ".####. .#...# .#...# ###..# .#...# .#...# .####.",
    "E": "##### #.... #.... ####. #.... #.... #####",
    "F": "##### #.... #.... ####. #.... #.... #....",
    "G": ".###. #...# #.... #.### #...# #...# .####",
    "H": "#...# #...# #...# ##### #...# #...# #...#",
    "I": "### .#. .#. .#. .#. .#. ###",
    "J": "....# ....# ....# ....# #...# #...# .###.",
    "K": "#...# #..#. #.#.. ##... #.#.. #..#. #...#",
    "L": "#.... #.... #.... #.... #.... #.... #####",
    "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    "N": "#...# #...# ##..# #.#.# #..## #...# #...#",
    "O": ".###. #...# #...# #...# #...# #...# .###.",
    "P": "####. #...# #...# ####. #.... #.... #....",
    "Q": ".###. #...# #...# #...# #.#.# #..#. .##.#",
    "R": "####. #...# #...# ####. #.#.. #..#. #...#",
    "S": ".###. #...# #.... .###. ....# #...# .###.",
    "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "U": "#...# #...# #...# #...# #...# #...# .###.",
    "V": "#...# #...# #...# #...# #...# .#.#. ..#..",
    "W": "#...# #...# #...# #.#.# #.#.# ##.## #...#",
    "X": "#...# #...# .#.#. ..#.. .#.#. #...# #...#",
    "Y": "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..",
    "Z": "##### ....# ...#. ..#.. .#... #.... #####",
    "a": "..... ..... .###. ....# .#### #...# .####",
    "b": "#.... #.... ####. #...# #...# #...# ####.",
    "c": ".... .... .### #... #... #... .###",
    "d": "....# ....# .#### #...# #...# #...# .####",
    "đ": "....#. ..#### ....#. .####. #...#. #...#. .####.",
    "e": "..... ..... .###. #...# ##### #.... .###.",
    "f": "..## .#.. #### .#.. .#.. .#.. .#..",
    "g": "..... ..... .#### #...# #...# #...# .#### ....# .###.",
    "h": "#.... #.... ####. #...# #...# #...# #...#",
    "i": ".#. ... ##. .#. .#. .#. ###",
    "ı": "... ... ##. .#. .#. .#. ###",      # dotless i (for accents)
    "j": "...# .... ..## ...# ...# ...# ...# #..# .##.",
    "ȷ": ".... .... ..## ...# ...# ...# ...# #..# .##.",
    "k": "#... #... #..# #.#. ##.. #.#. #..#",
    "l": "##. .#. .#. .#. .#. .#. ###",
    "m": "..... ..... ####. #.#.# #.#.# #.#.# #.#.#",
    "n": "..... ..... ####. #...# #...# #...# #...#",
    "o": "..... ..... .###. #...# #...# #...# .###.",
    "p": "..... ..... ####. #...# #...# #...# ####. #.... #....",
    "q": "..... ..... .#### #...# #...# #...# .#### ....# ....#",
    "r": ".... .... #.## ##.. #... #... #...",
    "s": "..... ..... .#### #.... .###. ....# ####.",
    "t": ".... .#.. #### .#.. .#.. .#.. ..##",
    "u": "..... ..... #...# #...# #...# #...# .####",
    "v": "..... ..... #...# #...# #...# .#.#. ..#..",
    "w": "..... ..... #...# #...# #.#.# #.#.# .#.#.",
    "x": "..... ..... #...# .#.#. ..#.. .#.#. #...#",
    "y": "..... ..... #...# #...# #...# #...# .#### ....# .###.",
    "z": "..... ..... ##### ...#. ..#.. .#... #####",
    "0": ".###. #...# #..## #.#.# ##..# #...# .###.",
    "1": ".#. ##. .#. .#. .#. .#. ###",
    "2": ".###. #...# ....# ...#. ..#.. .#... #####",
    "3": ".###. #...# ....# ..##. ....# #...# .###.",
    "4": "...#. ..##. .#.#. #..#. ##### ...#. ...#.",
    "5": "##### #.... ####. ....# ....# #...# .###.",
    "6": ".###. #.... #.... ####. #...# #...# .###.",
    "7": "##### ....# ...#. ..#.. .#... .#... .#...",
    "8": ".###. #...# #...# .###. #...# #...# .###.",
    "9": ".###. #...# #...# .#### ....# ....# .###.",
    ".": ". . . . . . #",
    ",": ".. .. .. .. .. .# .# #.",
    "!": "# # # # # . #",
    "?": ".###. #...# ....# ...#. ..#.. ..... ..#..",
    "'": "# # . . . . .",
    '"': "#.# #.# ... ... ... ... ...",
    "-": "... ... ... ### ... ... ...",
    ":": ". . # . . . #",
    ";": ".. .. .# .. .. .# .# #.",
    "(": ".# #. #. #. #. #. .#",
    ")": "#. .# .# .# .# .# #.",
    "/": "..# ..# .#. .#. .#. #.. #..",
    "%": "##..# ##.#. ...#. ..#.. .#... .#.## #..##",
    "&": ".##.. #..#. #.#.. .#... #.#.# #..#. .##.#",
    "+": "..... ..#.. ..#.. ##### ..#.. ..#.. .....",
    "=": "..... ..... ##### ..... ##### ..... .....",
    "*": "..... #.#.# .###. ##### .###. #.#.# .....",
    "#": ".#.#. .#.#. ##### .#.#. ##### .#.#. .#.#.",
    "_": "..... ..... ..... ..... ..... ..... ..... ..... #####",
    "<": "..# .#. #.. .#. ..# ... ...",
    ">": "#.. .#. ..# .#. #.. ... ...",
    "…": "..... ..... ..... ..... ..... ..... #.#.#",
    "♥": "..... ##.## ##### ##### .###. ..#.. .....",
    " ": "... ... ... ... ... ... ...",
}
_ALIASES = {"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-",
            " ": " "}

# marks: (rows, kind). kind: 'above' | 'tone' | 'below' | 'horn'
_MARKS = {
    "\u0301": ("..# .#.", "tone"),        # acute  (sắc)
    "\u0300": ("#.. .#.", "tone"),        # grave  (huyền)
    "\u0309": ("##. ..# .#.", "tone"),    # hook   (hỏi)
    "\u0303": (".##.# #..#.", "tone"),    # tilde  (ngã)
    "\u0323": ("#", "below"),             # dot below (nặng)
    "\u0302": (".#. #.#", "above"),       # circumflex (â ê ô)
    "\u0306": ("#..# .##.", "above"),     # breve (ă)
    "\u031b": ("", "horn"),               # horn (ơ ư)
    "\u0308": ("#.#", "above"),           # diaeresis (ü, ë)
    "\u0327": ("#", "below"),             # cedilla, approximated
    "\u030a": (".#. #.# .#.", "above"),   # ring (å)
}
_SIDE_TONES = {"\u0301", "\u0300", "\u0309"}  # go right of a circumflex

_TOFU = "#### #..# #..# #..# #..# #..# ####"


def _parse(src: str) -> np.ndarray:
    rows = src.split()
    w = max(len(r) for r in rows)
    a = np.zeros((len(rows), w), dtype=bool)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            a[y, x] = ch == "#"
    return a


class Glyph:
    """A glyph as a set of pixels ``(x, y)`` relative to the cap-top-left;
    ``y`` can be negative (marks above) or >= CAP (descenders)."""

    __slots__ = ("pixels", "width")

    def __init__(self, pixels, width):
        self.pixels = frozenset(pixels)
        self.width = width

    @classmethod
    def from_src(cls, src: str) -> "Glyph":
        a = _parse(src)
        return cls({(int(x), int(y)) for y, x in np.argwhere(a)}, a.shape[1])


_BASE = {ch: Glyph.from_src(s) for ch, s in _SRC.items()}


def _place(pixels, rows_src, x0, bottom):
    a = _parse(rows_src)
    h = a.shape[0]
    for y, x in np.argwhere(a):
        pixels.add((int(x0 + x), int(bottom - h + 1 + y)))
    return a.shape[1], h


def _compose(ch: str) -> Glyph | None:
    if ch in _BASE:
        return _BASE[ch]
    d = unicodedata.normalize("NFD", ch)
    base, marks = d[0], d[1:]
    if base not in _BASE or not marks or any(m not in _MARKS for m in marks):
        return None
    above = [m for m in marks if _MARKS[m][1] in ("above", "tone")]
    if above and base in "ij":
        base = {"i": "ı", "j": "ȷ"}[base]
    g = _BASE[base]
    px = set(g.pixels)
    w = g.width
    upper = base.isupper() or base.isdigit()
    top = min(y for _, y in px if 0 <= y < CAP) if px else 0
    centre = (w - 1) / 2
    if "\u031b" in marks:  # horn: small hook off the top-right shoulder
        px.update({(w, top), (w, top - 1)})
        w += 1
    cur_top, prev = top, None        # prev = (kind, x0, x1, top_row) of last mark
    for m in marks:
        rows, kind = _MARKS[m]
        if kind == "horn":
            continue
        mw = len(rows.split()[0])
        mh = len(rows.split())
        if kind == "below":
            x0 = int(np.floor(centre - (mw - 1) / 2 + 0.5))
            y = CAP + 1
            while (x0, y) in px or (x0, y - 1) in px or (x0 - 1, y) in px:
                x0 += 1
            _place(px, rows, x0, y)
            w = max(w, x0 + mw)
            continue
        if prev and prev[0] == "\u0302" and m in _SIDE_TONES:
            # Vietnamese style: tone mark to the right of the circumflex
            x0 = prev[2] + (0 if m == "\u0301" else 1)  # acute may tuck in closer
            bottom = prev[3] + (0 if mh <= 2 else 1)
            _place(px, rows, x0, bottom)
            prev = (m, x0, x0 + mw - 1, bottom - mh + 1)
            cur_top = min(cur_top, bottom - mh + 1)
            w = max(w, x0 + mw - 1)  # may overhang 1px into the letter gap
            continue
        else:
            x0 = int(np.floor(centre - (mw - 1) / 2 + 0.5))
            # 1 empty row under each mark; a 3-row hook may sit flush on a breve
            gap = 1 if (prev is None or mh <= 2) else 0
            bottom = cur_top - 1 - gap
        _place(px, rows, x0, bottom)
        cur_top = min(cur_top, bottom - mh + 1)
        prev = (m, x0, x0 + mw - 1, bottom - mh + 1)
        w = max(w, x0 + mw)
    minx = min(x for x, _ in px)
    if minx < 0:
        px = {(x - minx, y) for x, y in px}
        w -= minx
    return Glyph(px, w)


#: Every Vietnamese letter (NFC), lower and upper case, incl. đ/Đ.
VIETNAMESE = "".join(
    unicodedata.normalize("NFC", b + t)
    for b in ["a", "ă", "â", "e", "ê", "i", "o", "ô", "ơ", "u", "ư", "y",
              "A", "Ă", "Â", "E", "Ê", "I", "O", "Ô", "Ơ", "U", "Ư", "Y"]
    for t in ["", "\u0301", "\u0300", "\u0309", "\u0303", "\u0323"]
) + "đĐ"

_CACHE: dict[str, Glyph | None] = {}


def glyph(ch: str) -> Glyph | None:
    """Return the :class:`Glyph` for one character, or None if unsupported."""
    ch = _ALIASES.get(ch, ch)
    if ch not in _CACHE:
        _CACHE[ch] = _compose(unicodedata.normalize("NFC", ch))
    return _CACHE[ch]


def missing(text: str) -> set[str]:
    """Characters of ``text`` the font cannot draw (rendered as a box)."""
    return {c for c in unicodedata.normalize("NFC", text) if c != "\n" and glyph(c) is None}


_TOFU_GLYPH = Glyph.from_src(_TOFU)

#: rows reserved above the cap line for marks (computed from VIETNAMESE)
ASCENT = max(-min((y for _, y in glyph(c).pixels), default=0) for c in VIETNAMESE)
#: height of one text line in font pixels
LINE_HEIGHT = ASCENT + CAP + DESC


# --------------------------------------------------------------------------
# layout + drawing
# --------------------------------------------------------------------------
def _g(ch):
    return glyph(ch) or _TOFU_GLYPH


def _line_width(line: str) -> int:
    if not line:
        return 0
    return sum(_g(c).width for c in line) + SPACING * (len(line) - 1)


def wrap(text: str, max_width: int | None = None, scale: int = 1) -> list[str]:
    """Split ``text`` into lines: on ``\\n`` and, if ``max_width`` (canvas
    pixels) is given, greedily at spaces; over-long words are broken."""
    text = unicodedata.normalize("NFC", text)
    if max_width is None:
        return text.split("\n")
    limit = max_width // scale
    lines = []
    for para in text.split("\n"):
        cur = ""
        for word in para.split(" "):
            cand = word if not cur else cur + " " + word
            if _line_width(cand) <= limit:
                cur = cand
                continue
            if cur:
                lines.append(cur)
            cur = ""
            while _line_width(word) > limit and len(word) > 1:
                k = len(word)
                while k > 1 and _line_width(word[:k]) > limit:
                    k -= 1
                lines.append(word[:k])
                word = word[k:]
            cur = word
        lines.append(cur)
    return lines


def measure(text: str, scale: int = 1, max_width: int | None = None,
            line_gap: int = LINE_GAP) -> tuple[int, int]:
    """Size ``(w, h)`` in canvas pixels of the text block (line boxes,
    excluding outline/shadow)."""
    lines = wrap(text, max_width, scale)
    w = max((_line_width(l) for l in lines), default=0)
    h = len(lines) * LINE_HEIGHT + (len(lines) - 1) * line_gap
    return w * scale, h * scale


def render_mask(text: str, max_width: int | None = None, scale: int = 1,
                align: str = "left", line_gap: int = LINE_GAP) -> np.ndarray:
    """Boolean mask ``(h, w)`` of the text at font resolution (scale only
    affects wrapping). Row 0 is the top of the first line box."""
    lines = wrap(text, max_width, scale)
    widths = [_line_width(l) for l in lines]
    W = max(widths, default=0)
    if max_width is not None:
        W = max(W, max_width // scale)
    H = len(lines) * LINE_HEIGHT + (len(lines) - 1) * line_gap
    mask = np.zeros((H, max(W, 1)), dtype=bool)
    for i, (line, lw) in enumerate(zip(lines, widths)):
        x = {"left": 0, "center": (W - lw) // 2, "right": W - lw}[align]
        y0 = i * (LINE_HEIGHT + line_gap) + ASCENT
        for ch in line:
            g = _g(ch)
            for gx, gy in g.pixels:
                mask[y0 + gy, x + gx] = True
            x += g.width + SPACING
    return mask


def draw_text(canvas, text: str, x: int, y: int, color, outline=None,
              shadow=None, align: str = "left", max_width: int | None = None,
              scale: int = 1, line_gap: int = LINE_GAP) -> tuple[int, int, int, int]:
    """Draw ``text`` on ``canvas``.

    Args:
        x, y: top-left of the text block (top of the first line box, which
            includes :data:`ASCENT` rows of room for accents). With
            ``max_width`` lines are aligned inside ``[x, x + max_width)``;
            without it, ``align='center'`` centres on ``x`` and
            ``'right'`` right-aligns to ``x``.
        color: colour ref for the letters.
        outline: optional colour ref; 1 font-pixel outline (8-way).
        shadow: optional colour ref; drop shadow offset (+1, +1) font pixels.
        align: ``'left'``, ``'center'`` or ``'right'``.
        max_width: wrap width in canvas pixels.
        scale: integer size multiplier (font pixel = scale canvas pixels).
        line_gap: empty font rows between lines.
    Returns:
        ``(x, y, w, h)`` of the text block in canvas pixels (excl. effects).
    """
    s = int(scale)
    if align not in ("left", "center", "right"):
        raise ValueError("align must be left, center or right")
    mask = render_mask(text, max_width, s, align, line_gap)
    bw, bh = mask.shape[1] * s, mask.shape[0] * s
    if max_width is None:
        x = x - {"left": 0, "center": bw // 2, "right": bw}[align]
    pad = 1
    m = np.pad(mask, pad + 1)
    ol = np.zeros_like(m)
    if outline is not None:
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                ol |= np.roll(np.roll(m, dy, 0), dx, 1)
        ol &= ~m
    sh = np.zeros_like(m)
    if shadow is not None:
        body = m | ol
        sh = np.roll(np.roll(body, 1, 0), 1, 1) & ~body
    ox, oy = x - (pad + 1) * s, y - (pad + 1) * s
    for layer, col in ((sh, shadow), (ol, outline), (m, color)):
        if col is None or not layer.any():
            continue
        big = np.repeat(np.repeat(layer, s, 0), s, 1)
        ci = canvas._c(col)
        ys, xs = np.nonzero(big)
        xs, ys = xs + ox, ys + oy
        ok = (xs >= 0) & (xs < canvas.w) & (ys >= 0) & (ys < canvas.h)
        canvas.data[ys[ok], xs[ok]] = ci
    return x, y, bw, bh
