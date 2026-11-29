"""Text, Markdown and JSON output for a Report."""
from __future__ import annotations

import json
import textwrap

from .analyze import Report
from .text import euro

LABEL = {"en": {"invalid": "LIKELY INVALID", "check": "CHECK", "info": "INFO"},
         "de": {"invalid": "WAHRSCHEINLICH UNWIRKSAM", "check": "PRÜFEN", "info": "HINWEIS"}}
WORDS = {
    "en": {"rent": "Net cold rent", "from": "from", "given": "given on the command line", "none": "not found (pass --kaltmiete to check the deposit)",
           "clauses": "clauses read", "nothing": "No problematic clauses found. That is not proof the contract is fine: the rules only cover common patterns.",
           "basis": "Basis", "line": "line",
           "disclaimer": "Not legal advice. The rules cover common invalid clauses in standard residential leases (Formularverträge); individually negotiated terms, commercial leases and furnished short lets can differ. For a binding check ask a Mieterverein (tenants' association) or a lawyer."},
    "de": {"rent": "Nettokaltmiete", "from": "aus", "given": "per Kommandozeile angegeben", "none": "nicht gefunden (mit --kaltmiete angeben, um die Kaution zu prüfen)",
           "clauses": "Klauseln gelesen", "nothing": "Keine problematischen Klauseln gefunden. Das beweist nicht, dass der Vertrag in Ordnung ist: Die Regeln decken nur häufige Muster ab.",
           "basis": "Grundlage", "line": "Zeile",
           "disclaimer": "Keine Rechtsberatung. Die Regeln decken häufige unwirksame Klauseln in Formularmietverträgen über Wohnraum ab; Individualvereinbarungen, Gewerbemiete und möblierte Kurzzeitvermietung können abweichen. Verbindlich prüfen lassen beim Mieterverein oder bei einer Anwältin oder einem Anwalt."},
}


def _rent_line(r: Report, w: dict) -> str:
    if r.facts.kaltmiete is None:
        return f"{w['rent']}: {w['none']}"
    src = w["given"] if r.facts.kaltmiete_ref == "given" else f"{w['from']} {r.facts.kaltmiete_ref}"
    return f"{w['rent']}: {euro(r.facts.kaltmiete)} ({src})"


def _fill(text: str, width: int, first: str, rest: str) -> str:
    """Wrap without splitting '200,00 €' or '§ 551' across lines."""
    keep = text.replace(" €", "\u00a0€").replace("§ ", "§\u00a0")
    return textwrap.fill(keep, width, initial_indent=first, subsequent_indent=rest).replace("\u00a0", " ")


def to_text(r: Report, name: str = "", width: int = 88) -> str:
    w, lab = WORDS[r.lang], LABEL[r.lang]
    out = [f"mietvertrag-check{': ' + name if name else ''}", _rent_line(r, w),
           f"{r.clauses} {w['clauses']} · " + " · ".join(f"{lab[k]}: {v}" for k, v in r.counts.items()), ""]
    if not r.findings:
        out += [textwrap.fill(w["nothing"], width), ""]
    for f in r.findings:
        where = f.ref + (f" ({w['line']} {f.line})" if f.line else "")
        out.append(f"[{lab[f.level]}] {where}  {f.title}")
        if f.excerpt:
            out.append(_fill(f"„{f.excerpt}“", width, "    ", "     "))
        out.append(_fill(f.explanation, width, "    ", "    "))
        out.append(f"    {w['basis']}: {f.basis}")
        out.append("")
    out.append(textwrap.fill(w["disclaimer"], width))
    return "\n".join(out) + "\n"


def to_markdown(r: Report, name: str = "") -> str:
    w, lab = WORDS[r.lang], LABEL[r.lang]
    out = [f"# mietvertrag-check{': ' + name if name else ''}", "", _rent_line(r, w) + "  ",
           f"{r.clauses} {w['clauses']} · " + " · ".join(f"**{lab[k]}**: {v}" for k, v in r.counts.items()), ""]
    if not r.findings:
        out += [w["nothing"], ""]
    for f in r.findings:
        out.append(f"## {lab[f.level]} · {f.ref}: {f.title}")
        out.append("")
        if f.excerpt:
            out += [f"> {f.excerpt}", ""]
        out += [f.explanation, "", f"*{w['basis']}: {f.basis}*", ""]
    out += ["---", "", f"_{w['disclaimer']}_", ""]
    return "\n".join(out)


def to_json(r: Report) -> str:
    return json.dumps(r.to_dict(), ensure_ascii=False, indent=2) + "\n"
