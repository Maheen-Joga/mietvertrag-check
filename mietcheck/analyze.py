"""Run the clause rules over a contract and collect findings."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Optional

from .rules import LEVELS, RULES, Facts, explain, has
from .text import Clause, amounts, clauses, euro, fold

RENT_WORDS = r"nettokaltmiete|nettomiete|grundmiete|kaltmiete|miete ohne (?:betriebs|neben)kosten|nettokalt"


@dataclass
class Finding:
    code: str
    level: str
    ref: str
    line: int
    title: str
    explanation: str
    basis: str
    excerpt: str


@dataclass
class Report:
    findings: list[Finding]
    facts: Facts
    clauses: int
    lang: str = "en"
    counts: dict = field(default_factory=dict)

    def __post_init__(self):
        self.counts = {lv: sum(f.level == lv for f in self.findings) for lv in LEVELS}

    def to_dict(self) -> dict:
        return {"clauses": self.clauses, "counts": self.counts,
                "kaltmiete": self.facts.kaltmiete, "kaltmiete_ref": self.facts.kaltmiete_ref,
                "findings": [asdict(f) for f in self.findings]}


def find_rent(cs: list[Clause]) -> tuple[Optional[float], str]:
    """Net cold rent: the first euro amount after a word like 'Nettokaltmiete'."""
    for c in cs:
        for s in c.sents:
            t = fold(s)
            m = re.search(RENT_WORDS, t)
            if not m or has(t[:m.start()], r"kaution|sicherheit|staffel|ab dem|erhoeht sich"):
                continue
            money = amounts(t[m.start():])
            if money:
                return money[0], c.ref
    return None, ""


def excerpt(sentence: str, limit: int = 220) -> str:
    s = re.sub(r"\s+", " ", sentence).strip()
    return s if len(s) <= limit else s[:limit - 1].rsplit(" ", 1)[0] + " …"


CONTRACT_LEVEL = {
    "RENT_CAP": ("info", "§§ 556d-556g BGB (Mietpreisbremse, bis 31.12.2029)",
                 ("Rent cap check (Mietpreisbremse)",
                  "The net rent is {rent}. In areas the state has designated as tight markets, a new "
                  "rent may be at most 10 % above the local comparison rent (Mietspiegel), with "
                  "exceptions for new builds and comprehensive modernisation. To get overpaid rent back "
                  "you must object in text form (Rüge). Object within 30 months of moving in, while "
                  "you still live there, and you can reclaim everything overpaid since the first month; "
                  "later, only rent due after the Rüge."),
                 ("Mietpreisbremse prüfen",
                  "Die Nettokaltmiete beträgt {rent}. In Gebieten mit angespanntem Wohnungsmarkt darf "
                  "die Miete bei Mietbeginn höchstens 10 % über der ortsüblichen Vergleichsmiete "
                  "(Mietspiegel) liegen, mit Ausnahmen für Neubau und umfassende Modernisierung. Zu "
                  "viel gezahlte Miete gibt es nur nach einer Rüge in Textform zurück: Rügen Sie "
                  "innerhalb von 30 Monaten nach Mietbeginn bei laufendem Vertrag, ab dem ersten Monat; "
                  "später nur die nach der Rüge fällige Miete.")),
    "STAFFEL_AND_INDEX": ("invalid", "§ 557 Abs. 2, § 557a, § 557b BGB",
                          ("Stepped rent and index rent together",
                           "Future rent changes can be agreed as a stepped rent or as an index rent, not "
                           "both at once. Have this combination checked; at least one part will not apply."),
                          ("Staffel- und Indexmiete zugleich",
                           "Künftige Mietänderungen können als Staffel- oder als Indexmiete vereinbart werden, "
                           "nicht beides zugleich. Lassen Sie das prüfen; mindestens ein Teil gilt nicht.")),
}


def analyze(text: str, kaltmiete: Optional[float] = None, lang: str = "en") -> Report:
    """Check a contract's text. `kaltmiete` overrides the net rent found in the text."""
    if lang not in ("en", "de"):
        raise ValueError("lang must be 'en' or 'de'")
    cs = clauses(text)
    facts = Facts()
    if kaltmiete is not None:
        facts.kaltmiete, facts.kaltmiete_ref = float(kaltmiete), "given"
    else:
        facts.kaltmiete, facts.kaltmiete_ref = find_rent(cs)
    facts.has_staffel = any(has(c.folded + " " + c.context, r"staffelmiete|mietstaffel") for c in cs)
    facts.handed_over_renovated = any(
        has(t, r"(?<!un)renoviert\w*\s+(?:\w+\s+){0,2}(?:uebergeben|ueberlassen)|frisch renoviert")
        and has(t, r"\b(?:wurde|wird|worden|ist)\b|bei einzug|vor einzug|bei (?:der )?uebergabe")
        and not has(t, r"unrenoviert|nicht renoviert|zu uebergeben|zurueckzugeben|auszug|beendigung")
        for c in cs for t in map(fold, c.sents))
    facts.has_index = any(has(c.folded + " " + c.context, r"indexmiete|verbraucherpreisindex|preisindex") for c in cs)

    out: list[Finding] = []
    seen = set()
    for c in cs:
        for r in RULES:
            hit = r.test(c, facts)
            if not hit:
                continue
            key = (r.code, c.ref)
            if key in seen:
                continue
            seen.add(key)
            title, body = explain(r, lang, hit.values)
            out.append(Finding(r.code, hit.level or r.level, c.ref, c.line, title, body, r.basis,
                               excerpt(c.sentence(hit.pattern))))

    # Hint once about an unrenovated flat, not per clause.
    first = [f for f in out if f.code == "RENOVATION_UNRENOVATED_FLAT"][:1]
    out = [f for f in out if f.code != "RENOVATION_UNRENOVATED_FLAT"] + first

    def contract(code, ref, line, values, ex=""):
        level, basis, en, de = CONTRACT_LEVEL[code]
        title, body = (en if lang == "en" else de)
        out.append(Finding(code, level, ref, line, title, body.format(**values), basis, ex))

    if facts.has_staffel and facts.has_index:
        contract("STAFFEL_AND_INDEX", "Vertrag", 0, {})
    if facts.kaltmiete and facts.kaltmiete_ref != "given":
        c = next(c for c in cs if c.ref == facts.kaltmiete_ref)
        contract("RENT_CAP", c.ref, c.line, {"rent": euro(facts.kaltmiete)}, excerpt(c.sentence(RENT_WORDS)))
    elif facts.kaltmiete:
        contract("RENT_CAP", "Vertrag", 0, {"rent": euro(facts.kaltmiete)})

    order = {lv: i for i, lv in enumerate(LEVELS)}
    out.sort(key=lambda f: (order[f.level], f.line if f.line else 10**9))
    return Report(out, facts, len(cs), lang)
