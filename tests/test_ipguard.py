import pytest

from studio import ipguard
from studio.ipguard import IPGuardError, assert_postable, check, load_terms


def names(text, **kw):
    return [h.term for h in check(text, **kw)]


@pytest.mark.parametrize("text, term", [
    ("vẽ Goku đang tập luyện", "Goku"),
    ("SON GOKU fan art", "Goku"),
    ("7 viên ngọc rồng", "Dragon Ball"),
    ("bay vien ngoc rong", "Dragon Ball"),          # no diacritics
    ("Dragon-Ball Z", "Dragon Ball"),               # punctuation, longest alias
    ("cảnh kiểu Ghibli: đồi cỏ, nhà đỏ", "Studio Ghibli"),
    ("con Totoro dưới mưa", "Totoro"),
    ("Pokémon", "Pokemon"),
    ("POKEMON", "Pokemon"),
    ("Pokémon".replace("é", "é"), "Pokemon"),  # decomposed accent
    ("Đôrêmon và Nôbita", "Doraemon"),
    ("đô-rê-mon", "Doraemon"),
    ("Super Mario Bros", "Super Mario"),
    ("Mario's hat", "Mario"),                       # possessive
    ("two Pikachus", "Pikachu"),                    # plural
    ("Thỏ Bảy Màu", "Thỏ Bảy Màu"),
    ("ly Starbucks", "Starbucks"),
])
def test_detects(text, term):
    assert term in names(text)


@pytest.mark.parametrize("text", [
    "Marion and the marionette",                    # word boundary
    "a gokuraku sunset",
    "thời gian trôi, liên quan gì đâu",             # VN words that look like names
    "cozy pixel cottage on a green hill, warm windows",
    "how it feels when the deadline is in 2 hours",
    "#pixelart #cozyvibes #lofi",
    "",
])
def test_clean(text):
    assert check(text) == []


def test_hashtag_substring():
    hits = check("new post #ghiblistyle #pixelart")
    assert [h.term for h in hits] == ["Studio Ghibli"]
    assert hits[0].matched == "#ghiblistyle"


def test_hashtag_not_duplicated():
    assert names("#DragonBall") == ["Dragon Ball"]


def test_offsets_point_into_original_text():
    text = "Tranh: Sôngôku và Đôrêmon!"
    for h in check(text):
        assert text[h.start:h.end] == h.matched
    assert [h.matched for h in check(text)] == ["Sôngôku", "Đôrêmon"]


def test_longest_alias_wins_once():
    hits = check("Son Goku")
    assert len(hits) == 1 and hits[0].matched == "Son Goku"


def test_allow_list():
    assert names("Chiếc Honda cũ của ba", allow=["honda"]) == []
    assert names("Chiếc Honda cũ của ba") == ["Honda"]


def test_assert_postable():
    assert_postable("how it feels: my own cat mascot in the rain")
    with pytest.raises(IPGuardError) as e:
        assert_postable("Goku x Totoro crossover")
    msg = str(e.value)
    assert "Goku" in msg and "Totoro" in msg and "nhân vật" in msg
    assert len(e.value.hits) == 2
    assert isinstance(e.value, ValueError)


def test_terms_file_is_well_formed():
    terms = load_terms()
    cats = {t.category for t in terms}
    assert cats == {"franchise", "character", "studio", "brand"}
    assert len(terms) > 150
    assert all(t.aliases for t in terms)


def test_custom_terms_file(tmp_path):
    p = tmp_path / "t.txt"
    p.write_text("[character]\nMèo Mun = Meo Mun | Us\n", encoding="utf-8")
    assert [h.term for h in check("meo mun", terms_path=p)] == ["Mèo Mun"]
    bad = tmp_path / "bad.txt"
    bad.write_text("Goku\n", encoding="utf-8")
    with pytest.raises(ValueError):
        ipguard.parse_terms(bad.read_text())


def test_cli(tmp_path, capsys):
    f = tmp_path / "caption.md"
    f.write_text("line one\n#doraemon cozy\n", encoding="utf-8")
    assert ipguard.main([str(f)]) == 1
    out = capsys.readouterr().out
    assert ":2:" in out and "Doraemon" in out
    f.write_text("clean caption\n", encoding="utf-8")
    assert ipguard.main([str(f)]) == 0
