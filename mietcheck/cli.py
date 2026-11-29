"""mietvertrag-check command line.

    mietvertrag-check vertrag.txt                 report in English
    mietvertrag-check vertrag.txt --lang de       report in German
    mietvertrag-check vertrag.txt --kaltmiete 850 --format md -o bericht.md
    mietvertrag-check rules                       list every rule and its legal basis
    mietvertrag-check example > beispiel.txt      write the example contract

Exit status: 0 nothing likely invalid, 1 at least one likely invalid clause, 2 usage error.
Reads plain text. For a PDF, extract the text first (pdftotext -layout vertrag.pdf).
"""
from __future__ import annotations

import argparse
import sys
from importlib import resources
from pathlib import Path

from . import __version__
from .analyze import CONTRACT_LEVEL, analyze
from .report import to_json, to_markdown, to_text
from .rules import RULES


def _money(s: str) -> float:
    s = s.replace("€", "").replace("EUR", "").strip()
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    return float(s)


def cmd_rules(lang: str) -> int:
    rows = [(r.code, r.level, r.text[lang][0], r.basis) for r in RULES]
    rows += [(code, lv, (en if lang == "en" else de)[0], basis) for code, (lv, basis, en, de) in CONTRACT_LEVEL.items()]
    for code, lv, title, basis in rows:
        print(f"{code:32} {lv:8} {title}\n{'':42}{basis}")
    return 0


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["rules"]:
        lang = "de" if "--lang" in argv and argv[argv.index("--lang") + 1:][:1] == ["de"] else "en"
        return cmd_rules(lang)
    if argv[:1] == ["example"]:
        sys.stdout.write(resources.files("mietcheck").joinpath("example_contract.txt").read_text(encoding="utf-8"))
        return 0

    p = argparse.ArgumentParser(prog="mietvertrag-check", description="Flag clauses in a German residential lease that are often invalid.",
                                epilog="Other commands: 'rules' lists all rules, 'example' prints an example contract.")
    p.add_argument("file", help="contract as a text file, or - for stdin")
    p.add_argument("--lang", choices=["en", "de"], default="en", help="report language (default en)")
    p.add_argument("--format", choices=["text", "md", "json"], default="text")
    p.add_argument("--kaltmiete", type=_money, help="net cold rent per month, if the contract text does not state it clearly")
    p.add_argument("-o", "--output", help="write the report to this file")
    p.add_argument("--version", action="version", version=f"mietvertrag-check {__version__}")
    a = p.parse_args(argv)

    if a.file == "-":
        text, name = sys.stdin.read(), "stdin"
    else:
        path = Path(a.file)
        if not path.is_file():
            p.error(f"no such file: {a.file}")
        if path.suffix.lower() in (".pdf", ".docx", ".doc", ".odt"):
            p.error(f"{path.suffix} is not plain text. Extract it first, e.g. pdftotext -layout {path.name} vertrag.txt")
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1252")
        name = path.name
    if not text.strip():
        p.error("the contract is empty")

    r = analyze(text, kaltmiete=a.kaltmiete, lang=a.lang)
    out = {"text": lambda: to_text(r, name), "md": lambda: to_markdown(r, name), "json": lambda: to_json(r)}[a.format]()
    if a.output:
        Path(a.output).write_text(out, encoding="utf-8")
        print(f"wrote {a.output}", file=sys.stderr)
    else:
        sys.stdout.write(out)
    return 1 if r.counts["invalid"] else 0


if __name__ == "__main__":
    sys.exit(main())
