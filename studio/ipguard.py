"""IP guard: flag other people's franchise, character, studio and brand names.

Anything we post or sell must use original IP only (design doc §2, market
brief §5). ``check`` finds names from ``ipguard_terms.txt`` in any text
(brief, caption, hashtags, product description); ``assert_postable`` raises
when there is at least one hit. Matching is case- and diacritic-insensitive
("Đôrêmon" == "doremon"), treats punctuation as spaces ("Dragon-Ball" ==
"dragon ball"), respects word boundaries ("Mario" does not match
"Marion"), accepts a trailing plural/possessive "s", and inside #hashtags
also finds aliases of 5+ letters as substrings ("#ghiblistyle").

A clean result is not legal clearance: it only means no *listed* name was
found. Look-alike drawings (Goku's hair, a Totoro silhouette) are not
detected; that is the drawer's job (see .claude/skills/pixel-draw).

CLI:  python3 -m studio.ipguard [--allow NAME ...] FILE|- [FILE ...]
      exit 0 = clean, 1 = hits (printed one per line).
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

TERMS_FILE = Path(__file__).with_name("ipguard_terms.txt")
HASHTAG_MIN = 5  # min compact alias length for substring matching in #tags


class IPGuardError(ValueError):
    """Raised by ``assert_postable`` when protected names are found."""

    def __init__(self, hits: list["Hit"]):
        self.hits = hits
        lines = "\n".join(f"  - {h}" for h in hits)
        super().__init__(
            f"ipguard: không đăng/bán được — có {len(hits)} tên IP của người khác:\n"
            f"{lines}\n"
            "Sửa: đổi sang nhân vật/thế giới gốc của kênh, bỏ tên khỏi chữ trên hình, "
            "caption, hashtag, tiêu đề và mô tả. Fan art cá nhân thì giữ trong works/, "
            "gắn nhãn 'fan art cá nhân', không đưa vào make-post/pack-assets. "
            "Nếu chắc chắn là trùng nghĩa thường (false positive), gọi lại với allow=[...]."
        )


@dataclass(frozen=True)
class Term:
    name: str          # canonical name
    category: str      # franchise | character | studio | brand
    owner: str         # rights holder / parent franchise (informational)
    aliases: tuple     # normalised forms, canonical included


@dataclass(frozen=True)
class Hit:
    term: str          # canonical name, e.g. "Goku"
    category: str
    owner: str
    matched: str       # the exact substring of the input text
    start: int         # offsets into the input text
    end: int

    def __str__(self) -> str:
        own = f", {self.owner}" if self.owner else ""
        return f'"{self.matched}" -> {self.term} ({self.category}{own}) @{self.start}'


# -- normalisation ----------------------------------------------------------
def _fold(ch: str) -> str:
    """One character -> lowercase ASCII-ish letters/digits (may be '')."""
    if ch in "đĐ":
        return "d"
    out = []
    for c in unicodedata.normalize("NFKD", ch):
        if unicodedata.category(c) == "Mn":
            continue
        out.append(c.lower())
    return "".join(out)


def _normalise(text: str) -> tuple[str, list[int]]:
    """Fold text and squeeze every non-alphanumeric run to one space.

    Returns ``(norm, idx)`` with ``idx[i]`` = offset in ``text`` of the
    character that produced ``norm[i]``. ``norm`` is padded with a space on
    both ends so whole-word matches are ``' alias '``-delimited."""
    norm, idx = [" "], [0]
    for i, ch in enumerate(text):
        for c in _fold(ch):
            if c.isalnum():
                norm.append(c)
                idx.append(i)
            elif norm[-1] != " ":
                norm.append(" ")
                idx.append(i)
    if norm[-1] != " ":
        norm.append(" ")
        idx.append(len(text))
    return "".join(norm), idx


def normalise(text: str) -> str:
    """Public helper: the folded, space-squeezed form used for matching."""
    return _normalise(text)[0].strip()


# -- term list ----------------------------------------------------------------
def parse_terms(source: str) -> list[Term]:
    terms, category = [], None
    for raw in source.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = re.fullmatch(r"\[(\w+)\]", line)
        if m:
            category = m.group(1)
            continue
        if category is None:
            raise ValueError(f"ipguard terms: entry before any [category]: {raw!r}")
        body, _, owner = line.partition("|")
        name, _, alias_src = body.partition("=")
        name = name.strip()
        forms = [name] + [a for a in alias_src.split(",")]
        aliases = []
        for a in forms:
            n = normalise(a)
            if n and n not in aliases:
                aliases.append(n)
        terms.append(Term(name, category, owner.strip(), tuple(aliases)))
    return terms


@lru_cache(maxsize=4)
def _compiled(path: str):
    terms = parse_terms(Path(path).read_text(encoding="utf-8"))
    by_alias: dict[str, Term] = {}
    for t in terms:
        for a in t.aliases:
            by_alias.setdefault(a, t)
    alts = sorted(by_alias, key=len, reverse=True)  # longest first
    word_re = re.compile(
        r"(?<= )(" + "|".join(re.escape(a) for a in alts) + r")s?(?= )")
    compact = {a.replace(" ", ""): t for a, t in by_alias.items()
               if len(a.replace(" ", "")) >= HASHTAG_MIN}
    return terms, by_alias, word_re, compact


def load_terms(path=None) -> list[Term]:
    return list(_compiled(str(path or TERMS_FILE))[0])


# -- API ----------------------------------------------------------------------
def _allowed(term: Term, allow) -> bool:
    if not allow:
        return False
    keys = {normalise(a) for a in allow}
    return normalise(term.name) in keys or any(a in keys for a in term.aliases)


def check(text: str, *, allow=(), terms_path=None) -> list[Hit]:
    """Find protected names in ``text``.

    Args:
        text: any text (brief, caption, hashtags, description, markdown).
        allow: canonical names or aliases to ignore (confirmed false positives).
        terms_path: alternative terms file (tests).
    Returns:
        hits sorted by position; at most one hit per span (longest alias wins).
    """
    if not text:
        return []
    _, by_alias, word_re, compact = _compiled(str(terms_path or TERMS_FILE))
    norm, idx = _normalise(text)
    hits: list[Hit] = []
    for m in word_re.finditer(norm):
        term = by_alias[m.group(1)]
        if _allowed(term, allow):
            continue
        s, e = idx[m.start()], idx[m.end() - 1] + 1
        hits.append(Hit(term.name, term.category, term.owner, text[s:e], s, e))
    # hashtags: run-together words, e.g. #ghiblistyle, #dragonballz
    for m in re.finditer(r"#([^\s#]+)", text):
        body = "".join(c for c in normalise(m.group(1)) if c.isalnum())
        for key, term in compact.items():
            if key in body and not _allowed(term, allow):
                s, e = m.start(), m.end()
                if not any(h.term == term.name and s <= h.start < e for h in hits):
                    hits.append(Hit(term.name, term.category, term.owner,
                                    text[s:e], s, e))
                    break
    hits.sort(key=lambda h: (h.start, -(h.end - h.start)))
    return hits


def assert_postable(brief_text: str, *, allow=(), terms_path=None) -> None:
    """Raise ``IPGuardError`` if ``brief_text`` names someone else's IP.

    Call it on everything that leaves the repo: on-image text, caption,
    hashtags, file names, product title/description."""
    hits = check(brief_text, allow=allow, terms_path=terms_path)
    if hits:
        raise IPGuardError(hits)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m studio.ipguard",
                                 description="Flag franchise/character/studio/brand names.")
    ap.add_argument("files", nargs="+", help="text files, or - for stdin")
    ap.add_argument("--allow", action="append", default=[],
                    help="name to ignore (repeatable)")
    args = ap.parse_args(argv)
    bad = 0
    for f in args.files:
        text = sys.stdin.read() if f == "-" else Path(f).read_text(encoding="utf-8")
        for h in check(text, allow=args.allow):
            line = text.count("\n", 0, h.start) + 1
            print(f"{f}:{line}: {h}")
            bad += 1
    if bad:
        print(f"ipguard: {bad} hit(s) — not postable/sellable as is.", file=sys.stderr)
        return 1
    print("ipguard: clean (no listed names found)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
