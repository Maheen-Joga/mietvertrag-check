import io
import json
import sys

from mietcheck.cli import main
from tests.helpers import EXAMPLES

PROBLEM = str(EXAMPLES / "problem-contract.txt")
FAIR = str(EXAMPLES / "fair-contract.txt")


def test_exit_codes(capsys):
    assert main([PROBLEM]) == 1
    assert main([FAIR]) == 0
    out = capsys.readouterr().out
    assert "LIKELY INVALID" in out and "Not legal advice" in out


def test_german_markdown(capsys):
    main([PROBLEM, "--lang", "de", "--format", "md"])
    out = capsys.readouterr().out
    assert out.startswith("# mietvertrag-check") and "## WAHRSCHEINLICH UNWIRKSAM" in out and "Keine Rechtsberatung" in out


def test_json_and_output_file(tmp_path, capsys):
    target = tmp_path / "r.json"
    main([PROBLEM, "--format", "json", "-o", str(target)])
    d = json.loads(target.read_text(encoding="utf-8"))
    assert d["counts"]["invalid"] == 18 and d["kaltmiete"] == 850
    assert "wrote" in capsys.readouterr().err


def test_kaltmiete_option_german_spelling(tmp_path, capsys):
    f = tmp_path / "v.txt"
    f.write_text("§ 1 Kaution\nDie Kaution beträgt 2.000 €.", encoding="utf-8")
    assert main([str(f), "--kaltmiete", "600,00"]) == 1
    assert "200,00 €" in capsys.readouterr().out


def test_stdin(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO("§ 1 Strafe\nEine Vertragsstrafe von 100 € ist fällig."))
    assert main(["-"]) == 1
    assert "stdin" in capsys.readouterr().out


def test_cp1252_file(tmp_path, capsys):
    f = tmp_path / "alt.txt"
    f.write_bytes("§ 1 Tiere\nHunde und Katzen sind verboten.".encode("cp1252"))
    assert main([str(f)]) == 1


def test_pdf_and_missing_file_are_usage_errors(tmp_path, capsys):
    pdf = tmp_path / "v.pdf"
    pdf.write_bytes(b"%PDF-1.7")
    for args in ([str(pdf)], [str(tmp_path / "nope.txt")]):
        try:
            main(args)
        except SystemExit as e:
            assert e.code == 2
        else:
            raise AssertionError("expected exit 2")
    assert "pdftotext" in capsys.readouterr().err


def test_rules_and_example(capsys):
    assert main(["rules"]) == 0
    out = capsys.readouterr().out
    assert "RENOVATION_FIXED_SCHEDULE" in out and "RENT_CAP" in out
    main(["rules", "--lang", "de"])
    assert "Tapetenklausel" in capsys.readouterr().out
    main(["example"])
    assert "MIETVERTRAG" in capsys.readouterr().out
