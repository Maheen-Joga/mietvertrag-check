from mietcheck.text import amounts, clauses, euro, fold, number, percents, sentences


def test_fold_umlauts_case_and_line_breaks():
    assert fold("SCHÖNHEITS-\nREPARATUREN  größer") == "schoenheitsreparaturen groesser"


def test_number_words_and_digits():
    assert number("drei") == 3 and number("12") == 12 and number("2,5") == 2.5 and number("einem") == 1


def test_amounts_in_common_spellings():
    t = fold("Kaution 1.200,50 € oder EUR 850,- oder € 75 und 99 Euro, nicht 54 m²")
    assert amounts(t) == [1200.5, 850.0, 75.0, 99.0]


def test_amount_single_cent_digit():
    assert amounts(fold("12,5 EUR")) == [12.5]


def test_percents():
    assert percents(fold("6 % der Jahresmiete, 7,5 Prozent")) == [6.0, 7.5]


def test_euro_format():
    assert euro(2550) == "2.550,00 €" and euro(0.5) == "0,50 €"


def test_sentences_keep_abbreviations_together():
    s = sentences("Kleine Teile, z. B. Hähne. Gemäß Abs. 2 gilt das. Ende!")
    assert s == ["Kleine Teile, z. B. Hähne.", "Gemäß Abs. 2 gilt das.", "Ende!"]


def test_clauses_sections_and_paragraphs_with_lines():
    text = "Vertrag\n§ 1 Mietsache\nWohnung.\n§ 2 Miete\n(1) Die Miete.\n(2) Zweiter\nTeil.\n§ 3 Ende\n1. eins\n2. zwei"
    cs = clauses(text)
    assert [c.ref for c in cs] == ["Vorbemerkung", "§ 1", "§ 2 (1)", "§ 2 (2)", "§ 3 (1)", "§ 3 (2)"]
    assert cs[3].text == "Zweiter\nTeil." and cs[3].line == 6 and cs[3].heading == "Miete"


def test_heading_is_kept_out_of_the_folded_text():
    c = clauses("§ 8 Tierhaltung und Untervermietung\n(1) Hunde sind erlaubt.")[0]
    assert "untervermietung" not in c.folded and "untervermietung" in c.context


def test_clauses_without_sections_split_at_blank_lines():
    cs = clauses("Erster Absatz\nnoch erster\n\n\nZweiter")
    assert [(c.ref, c.line) for c in cs] == [("Absatz 1", 1), ("Absatz 2", 5)]


def test_decimal_numbers_are_not_paragraph_markers():
    cs = clauses("§ 3 Miete\n850.00 EUR sind zu zahlen.")
    assert len(cs) == 1 and cs[0].ref == "§ 3"
