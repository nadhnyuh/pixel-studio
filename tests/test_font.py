import unicodedata

import numpy as np

from studio import font
from studio.canvas import TRANSPARENT, Canvas

ASCII = ("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
         ".,!?'\"-:()/%&+")
VIET_LITERAL = (
    "aáàảãạăắằẳẵặâấầẩẫậeéèẻẽẹêếềểễệiíìỉĩịoóòỏõọôốồổỗộơớờởỡợuúùủũụưứừửữựyýỳỷỹỵđ"
    "AÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬEÉÈẺẼẸÊẾỀỂỄỆIÍÌỈĨỊOÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢUÚÙỦŨỤƯỨỪỬỮỰYÝỲỶỸỴĐ")


def test_every_char_has_a_glyph():
    assert font.missing(ASCII) == set()
    assert font.missing(VIET_LITERAL) == set()
    assert len(set(unicodedata.normalize("NFC", VIET_LITERAL))) == 146
    assert set(font.VIETNAMESE) == set(unicodedata.normalize("NFC", VIET_LITERAL))


def test_vietnamese_glyphs_are_distinct():
    seen = {}
    for ch in dict.fromkeys(VIET_LITERAL + ASCII):
        g = font.glyph(ch)
        key = (g.pixels, g.width)
        assert key not in seen, f"{ch!r} looks the same as {seen[key]!r}"
        seen[key] = ch


def test_marks_stay_in_line_box():
    for ch in VIET_LITERAL:
        ys = [y for _, y in font.glyph(ch).pixels]
        assert min(ys) >= -font.ASCENT and max(ys) < font.CAP + font.DESC


def test_nfd_input_and_missing():
    nfd = unicodedata.normalize("NFD", "Tiếng Việt")
    assert font.missing(nfd) == set()
    assert font.missing("日") == {"日"}


def test_measure_and_wrap():
    w, h = font.measure("A")
    assert (w, h) == (5, font.LINE_HEIGHT)
    assert font.measure("AA") == (11, font.LINE_HEIGHT)
    assert font.measure("A", scale=3) == (15, 3 * font.LINE_HEIGHT)
    lines = font.wrap("how it feels when the rain stops", max_width=60)
    assert len(lines) > 1 and all(font.measure(l)[0] <= 60 for l in lines)
    assert font.wrap("a\nb") == ["a", "b"]


def test_draw_text(pal):
    c = Canvas(80, 40, pal)
    x, y, w, h = font.draw_text(c, "Hi!", 2, 2, "cream", outline="ink", shadow="rose")
    assert (w, h) == font.measure("Hi!")
    m = c.data
    assert (m == pal["cream"]).any() and (m == pal["ink"]).any() and (m == pal["rose"]).any()
    # 'H' left stem starts at the cap line
    assert c.get(2, 2 + font.ASCENT) == pal["cream"]
    c2 = Canvas(80, 40, pal)
    font.draw_text(c2, "Hi", 40, 0, 1, align="center", scale=2)
    xs = np.nonzero((c2.data != TRANSPARENT).any(0))[0]
    assert abs((xs.min() + xs.max() + 1) / 2 - 40) <= 1
