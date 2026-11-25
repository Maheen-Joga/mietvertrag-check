"""Reading a German rental contract: clauses, sentences, numbers and euro amounts.

Matching runs on a folded form of the text (lowercase, umlauts spelled out,
whitespace collapsed), so "Schönheitsreparaturen", "Schoenheits-\nreparaturen"
and "SCHÖNHEITSREPARATUREN" all look the same to the rules.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_FOLD = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", " ": " ", "–": "-", "‑": "-"})


def fold(text: str) -> str:
    """Lowercase, spell out umlauts, join words split across lines, collapse whitespace."""
    t = text.lower().translate(_FOLD)
    t = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", t)
    return re.sub(r"\s+", " ", t).strip()


WORDS = {"ein": 1, "eins": 1, "einem": 1, "einer": 1, "eines": 1, "einen": 1, "zwei": 2, "zwo": 2,
         "drei": 3, "vier": 4, "fuenf": 5, "sechs": 6, "sieben": 7, "acht": 8, "neun": 9,
         "zehn": 10, "elf": 11, "zwoelf": 12}
NUM = r"(\d+(?:,\d+)?|" + "|".join(sorted(WORDS, key=len, reverse=True)) + r")"


def number(token: str) -> float:
    """'3' -> 3, 'drei' -> 3, '2,5' -> 2.5 (folded text)."""
    token = token.strip()
    if token in WORDS:
        return float(WORDS[token])
    return float(token.replace(",", "."))


_MONEY = re.compile(
    r"(?:(?:€|eur(?:o)?)\s*(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2}|-))?)"
    r"|(?:(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2}|-))?\s*(?:€|eur\b|euro\b))")


def amounts(folded: str) -> list[float]:
    """Euro amounts in folded text, in order: '1.200,50 €', 'EUR 850,-', '€ 75'."""
    out = []
    for m in _MONEY.finditer(folded):
        whole, cents = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        value = float(whole.replace(".", ""))
        if cents and cents != "-":
            value += float(cents.ljust(2, "0")) / 100
        out.append(value)
    return out


def percents(folded: str) -> list[float]:
    return [number(m.group(1)) for m in re.finditer(r"(\d+(?:,\d+)?)\s*(?:%|prozent)", folded)]


def euro(value: float) -> str:
    """German format: 1234.5 -> '1.234,50 €'."""
    s = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s + " €"


_SENT = re.compile(r"(?<=[.;!?])\s+(?=[A-ZÄÖÜ(§0-9„\"])")
_ABBR = re.compile(r"\b(z|u|d|i|bzw|ggf|z\.\s?b|u\.\s?a|d\.\s?h|i\.\s?d\.\s?r|abs|nr|ca|inkl|zzgl|vgl|evtl|max|mind|gem|s|str|tel|eur)\.$", re.I)


def sentences(text: str) -> list[str]:
    """Split a clause into sentences without breaking at 'z. B.', 'Abs.', '1.200,00' and the like."""
    flat = re.sub(r"\s+", " ", text.replace("-\n", "")).strip()
    parts, buf = [], ""
    for piece in _SENT.split(flat):
        buf = f"{buf} {piece}".strip() if buf else piece
        if not _ABBR.search(buf):
            parts.append(buf)
            buf = ""
    if buf:
        parts.append(buf)
    return parts


@dataclass
class Clause:
    ref: str            # "§ 8 (2)" or "Absatz 4"
    heading: str        # section heading, e.g. "Schönheitsreparaturen"
    text: str           # original wording
    line: int           # 1-based line where it starts
    folded: str = field(init=False)    # folded text, without the heading
    context: str = field(init=False)   # folded heading
    sents: list[str] = field(init=False)

    def __post_init__(self):
        self.folded = fold(self.text)
        self.context = fold(self.heading)
        self.sents = sentences(self.text)

    def sentence(self, pattern: str) -> str:
        """The first sentence whose folded form matches pattern, else the clause start."""
        rx = re.compile(pattern)
        for s in self.sents:
            if rx.search(fold(s)):
                return s
        return self.sents[0] if self.sents else self.text


_SECTION = re.compile(r"^\s*(?:§|Paragraph|Art\.?|Artikel)\s*(\d+[a-z]?)\.?\s*[:.\-–]?\s*(.*)$", re.I)
_PARA = re.compile(r"^\s*(?:\((\d+|[a-z])\)|(\d+)\.(?!\d)|([a-z])\))\s+", re.I)


def clauses(text: str) -> list[Clause]:
    """Split a contract into clauses.

    Sections start at lines like '§ 8 Schönheitsreparaturen'; inside a section,
    '(1)', '1.' or 'a)' start a new paragraph. A contract without § headings is
    split at blank lines.
    """
    lines = text.replace("\r\n", "\n").split("\n")
    out: list[Clause] = []
    if not any(_SECTION.match(l) for l in lines):
        block, start, n = [], 0, 0
        for i, l in enumerate(lines + [""], 1):
            if l.strip():
                if not block:
                    start = i
                block.append(l)
            elif block:
                n += 1
                out.append(Clause(f"Absatz {n}", "", "\n".join(block), start))
                block = []
        return out

    sec, head, para, buf, start = None, "", None, [], 0

    def flush():
        if buf and "".join(buf).strip():
            ref = f"§ {sec}" + (f" ({para})" if para else "") if sec else "Vorbemerkung"
            out.append(Clause(ref, head, "\n".join(buf).strip(), start))

    for i, l in enumerate(lines, 1):
        m = _SECTION.match(l)
        if m:
            flush()
            sec, head, para, buf, start = m.group(1), m.group(2).strip(), None, [], i + 1
            continue
        p = _PARA.match(l)
        if p and sec:
            flush()
            para = p.group(1) or p.group(2) or p.group(3)
            buf, start = [l[p.end():]], i
            continue
        if not buf and l.strip():
            start = i
        buf.append(l)
    flush()
    return out
