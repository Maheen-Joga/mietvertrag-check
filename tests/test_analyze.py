import pytest

from mietcheck import analyze
from tests.helpers import EXAMPLES, found

PROBLEM = (EXAMPLES / "problem-contract.txt").read_text(encoding="utf-8")
FAIR = (EXAMPLES / "fair-contract.txt").read_text(encoding="utf-8")


def test_problem_contract_flags_every_planted_clause():
    r = found(PROBLEM)
    invalid = {c for c, lv in r.items() if lv == "invalid"}
    assert invalid == {"NOTICE_WAIVER_TOO_LONG", "NOTICE_PERIOD_TOO_LONG", "ADMIN_COSTS_AS_SERVICE_CHARGES",
                       "DEPOSIT_TOO_HIGH", "DEPOSIT_LUMP_SUM", "RENOVATION_FIXED_SCHEDULE", "RENOVATION_BY_TRADESMAN",
                       "RENOVATION_COLOUR", "RENOVATION_ON_MOVEOUT", "WALLPAPER_REMOVAL", "RENOVATION_SHARE_ON_MOVEOUT",
                       "SMALL_REPAIRS", "PET_BAN", "SUBLETTING_BAN", "ACCESS_ANY_TIME", "STRICT_LIABILITY",
                       "NO_RENT_REDUCTION", "CONTRACT_PENALTY"}
    assert r["NOTICE_WAIVER_ONE_SIDED"] == "check" and r["DEPOSIT_EXTRA_SECURITY"] == "check"
    assert {"RENT_CAP", "RENOVATION_UNRENOVATED_FLAT", "SEVERABILITY"} <= set(r)


def test_fair_contract_has_nothing_invalid_or_to_check():
    r = analyze(FAIR)
    assert r.counts["invalid"] == 0 and r.counts["check"] == 0, [(f.code, f.ref) for f in r.findings]


def test_rent_found_and_deposit_excess_computed():
    r = analyze(PROBLEM)
    assert r.facts.kaltmiete == 850 and r.facts.kaltmiete_ref == "§ 3 (1)"
    dep = next(f for f in r.findings if f.code == "DEPOSIT_TOO_HIGH")
    assert "450,00 €" in dep.explanation and dep.ref == "§ 5 (1)"


def test_rent_is_not_taken_from_the_deposit_or_service_charges():
    r = analyze("§ 1 Kaution\nDie Kaution von drei Nettokaltmieten beträgt 2.400 €.\n§ 2 Miete\nBetriebskosten 150 €. Die Grundmiete beträgt 800 €.")
    assert r.facts.kaltmiete == 800


def test_kaltmiete_override():
    r = analyze("§ 1 Kaution\nDie Kaution beträgt 2.000 €.", kaltmiete=600)
    assert r.facts.kaltmiete_ref == "given" and "DEPOSIT_TOO_HIGH" in {f.code for f in r.findings}


def test_stepped_and_index_together():
    r = found("§ 1 Staffelmiete\nAb 2028 900 €.\n§ 2 Indexmiete\nDie Miete folgt dem Verbraucherpreisindex.")
    assert r["STAFFEL_AND_INDEX"] == "invalid"


def test_german_output():
    f = next(f for f in analyze(PROBLEM, lang="de").findings if f.code == "PET_BAN")
    assert f.title == "Generelles Tierhaltungsverbot" and "Kleintiere" in f.explanation


def test_bad_language():
    with pytest.raises(ValueError):
        analyze("x", lang="fr")


def test_order_is_level_then_line_and_no_duplicates():
    fs = analyze(PROBLEM).findings
    levels = [f.level for f in fs]
    assert levels == sorted(levels, key=["invalid", "check", "info"].index)
    inv = [f.line for f in fs if f.level == "invalid"]
    assert inv == sorted(inv)
    assert len({(f.code, f.ref) for f in fs}) == len(fs)


def test_excerpt_is_the_matching_sentence():
    f = next(f for f in analyze(PROBLEM).findings if f.code == "WALLPAPER_REMOVAL")
    assert f.excerpt == "Alle Tapeten sind bei Auszug zu entfernen."


def test_to_dict_shape():
    d = analyze(FAIR).to_dict()
    assert set(d) == {"clauses", "counts", "kaltmiete", "kaltmiete_ref", "findings"} and d["kaltmiete"] == 720


ORDINARY = """§ 1 Allgemeines
(1) Der Mieter ist verpflichtet, die Wohnung bei Auszug besenrein zurückzugeben.
(2) Schäden, die der Mieter schuldhaft verursacht, hat er zu ersetzen.
(3) Das Rauchen ist im Treppenhaus untersagt.
(4) Die Kündigung muss schriftlich erfolgen.
(5) Der Vermieter kann bei Zahlungsverzug von zwei Monatsmieten fristlos kündigen.
(6) Die Kaution wird verzinst angelegt und nach Rückgabe der Wohnung innerhalb von sechs Monaten abgerechnet.
(7) Die Kündigungsfrist für den Vermieter beträgt nach acht Jahren neun Monate.
(8) Das Grillen mit Holzkohle auf dem Balkon ist nicht gestattet.
§ 2 Miete
Die Miete beträgt monatlich: Grundmiete EUR 650,00, Betriebskostenvorauszahlung EUR 120,00.
§ 3 Staffelmiete
Die Grundmiete erhöht sich am 01.03.2028 auf 670,00 EUR und am 01.03.2029 auf 690,00 EUR.
§ 4 Mietsicherheit
Der Mieter leistet eine Kaution von 1.950,00 EUR.
"""


def test_ordinary_valid_clauses_raise_no_alarm():
    r = analyze(ORDINARY)
    assert r.facts.kaltmiete == 650 and r.facts.has_staffel
    assert [f.code for f in r.findings] == ["RENT_CAP"]
