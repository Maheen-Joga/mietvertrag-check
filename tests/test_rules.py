from tests.helpers import one

SR = "Schönheitsreparaturen"


# -- renovation
def test_rigid_schedule():
    assert one("Die Schönheitsreparaturen sind spätestens alle drei Jahre auszuführen.", SR)["RENOVATION_FIXED_SCHEDULE"] == "invalid"
    assert one("Der Mieter renoviert nach 5 Jahren Küche und Bad.", SR)["RENOVATION_FIXED_SCHEDULE"] == "invalid"


def test_soft_schedule_is_fine():
    r = one("Die Schönheitsreparaturen sind in der Regel alle fünf Jahre fällig, je nach Abnutzung auch später.", SR)
    assert "RENOVATION_FIXED_SCHEDULE" not in r


def test_schedule_needs_renovation_context():
    assert "RENOVATION_FIXED_SCHEDULE" not in one("Die Heizung wird alle zwei Jahre gewartet.", "Heizung")


def test_heading_gives_renovation_context():
    assert "RENOVATION_FIXED_SCHEDULE" in one("(1) Arbeiten sind spätestens nach drei Jahren durchzuführen.", SR)


def test_quota_clause():
    r = one("Zieht der Mieter vor Fälligkeit aus, zahlt er anteilig 40 % der Kosten.", SR)
    assert r["RENOVATION_SHARE_ON_MOVEOUT"] == "invalid"


def test_end_renovation():
    assert "RENOVATION_ON_MOVEOUT" in one("Bei Auszug ist die Wohnung renoviert zurückzugeben.", SR)
    assert "RENOVATION_ON_MOVEOUT" in one("Bei Beendigung des Mietverhältnisses hat der Mieter die Wohnung zu renovieren.", SR)


def test_due_renovation_on_moveout_is_not_end_renovation():
    assert "RENOVATION_ON_MOVEOUT" not in one("Bei Auszug sind fällige Schönheitsreparaturen durchzuführen.", SR)


def test_wallpaper():
    assert "WALLPAPER_REMOVAL" in one("Bei Auszug sind alle Tapeten zu entfernen.", SR)
    assert "WALLPAPER_REMOVAL" not in one("Tapeten dürfen angebracht werden.", SR)


def test_tradesman():
    assert "RENOVATION_BY_TRADESMAN" in one("Die Schönheitsreparaturen sind durch einen Fachbetrieb auszuführen.", SR)
    assert "RENOVATION_BY_TRADESMAN" in one("Der Mieter hat die Schönheitsreparaturen ausführen zu lassen.", SR)


def test_tradesman_not_triggered_by_a_quote_from_a_firm():
    assert "RENOVATION_BY_TRADESMAN" not in one("Maßgeblich ist der Kostenvoranschlag eines Malerfachbetriebs.", SR)


def test_colour_during_tenancy_is_invalid_and_at_return_is_check():
    assert one("Während der Mietzeit ist nur in weißer Farbe zu streichen.", SR)["RENOVATION_COLOUR"] == "invalid"
    assert one("Bei Rückgabe sind die Wände in hellen Farbtönen gestrichen zu übergeben.", SR)["RENOVATION_COLOUR"] == "check"


def test_unrenovated_hint_once_and_not_when_handed_over_renovated():
    text = "§ 6 Schönheitsreparaturen\n(1) Der Mieter übernimmt die Schönheitsreparaturen.\n(2) Die Schönheitsreparaturen trägt der Mieter.\n"
    from mietcheck import analyze
    assert [f.code for f in analyze(text).findings].count("RENOVATION_UNRENOVATED_FLAT") == 1
    assert "RENOVATION_UNRENOVATED_FLAT" not in one("Die Wohnung wurde renoviert übergeben. Der Mieter übernimmt die Schönheitsreparaturen.", SR)


# -- small repairs
K = "Kleinreparaturen"


def test_small_repairs_valid():
    assert one("Kosten bis 100 € im Einzelfall, höchstens 6 % der Jahresnettokaltmiete.", K)["SMALL_REPAIRS"] == "info"


def test_small_repairs_missing_yearly_cap():
    assert one("Der Mieter trägt Kleinreparaturen bis 100 € je Reparatur.", K)["SMALL_REPAIRS"] == "invalid"


def test_small_repairs_missing_cap_per_repair():
    assert one("Der Mieter trägt Kleinreparaturen bis zu 8 % der Jahresmiete.", K)["SMALL_REPAIRS"] == "invalid"


def test_small_repairs_high_caps():
    assert one("Kleinreparaturen bis 130 € je Reparatur, höchstens 8 % der Jahresmiete.", K)["SMALL_REPAIRS"] == "check"
    assert one("Kleinreparaturen bis 100 € je Reparatur, höchstens 10 % der Jahresmiete.", K)["SMALL_REPAIRS"] == "check"
    # The BGH sets no euro limit, so a high cap alone is "check", never "invalid".
    assert one("Kleinreparaturen bis 200 € je Reparatur, höchstens 6 % der Jahresmiete.", K)["SMALL_REPAIRS"] == "check"


def test_small_repairs_duty_to_do_the_work():
    r = one("Kleinreparaturen bis 80 € je Reparatur und 6 % der Jahresmiete hat der Mieter selbst durchzuführen.", K)
    assert r["SMALL_REPAIRS"] == "invalid"


def test_small_repairs_message_names_the_cap():
    from mietcheck import analyze
    f = analyze("§ 7 Kleinreparaturen\nbis 200,00 EUR je Reparatur und 6 % jährlich.").findings[0]
    assert "200,00 €" in f.explanation


# -- deposit
D = "Mietsicherheit"


def test_deposit_months():
    assert "DEPOSIT_TOO_HIGH" in one("Der Mieter zahlt eine Kaution von vier Monatsmieten.", D)
    assert "DEPOSIT_TOO_HIGH" not in one("Der Mieter zahlt eine Kaution von drei Nettokaltmieten.", D)


def test_deposit_based_on_gross_rent():
    assert "DEPOSIT_TOO_HIGH" in one("Die Kaution beträgt drei Monatsmieten einschließlich Betriebskosten.", D)


def test_deposit_euro_against_rent():
    assert "DEPOSIT_TOO_HIGH" in one("Die Kaution beträgt 2.600 €.", D, kaltmiete=850)
    assert "DEPOSIT_TOO_HIGH" not in one("Die Kaution beträgt 2.550 €.", D, kaltmiete=850)


def test_deposit_euro_without_known_rent_is_silent():
    assert "DEPOSIT_TOO_HIGH" not in one("Die Kaution beträgt 9.000 €.", D)


def test_deposit_lump_sum():
    assert "DEPOSIT_LUMP_SUM" in one("Die Kaution ist bei Unterzeichnung in voller Höhe fällig.", D)
    assert "DEPOSIT_LUMP_SUM" in one("Eine Ratenzahlung ist ausgeschlossen.", D)
    assert "DEPOSIT_LUMP_SUM" not in one("Die Kaution kann in drei Monatsraten gezahlt werden.", D)


def test_extra_guarantee():
    assert "DEPOSIT_EXTRA_SECURITY" in one("Zusätzlich zur Kaution stellt der Mieter eine Bürgschaft.", D)


# -- notice
N = "Kündigung"


def test_waiver_length():
    assert "NOTICE_WAIVER_TOO_LONG" in one("Beide Parteien verzichten für 5 Jahre auf die ordentliche Kündigung.", N)
    assert "NOTICE_WAIVER_TOO_LONG" in one("Die Kündigung ist für 60 Monate ausgeschlossen.", N)
    assert "NOTICE_WAIVER_TOO_LONG" not in one("Beide Parteien verzichten für vier Jahre auf die ordentliche Kündigung.", N)


def test_waiver_one_sided():
    assert one("Der Mieter verzichtet zwei Jahre auf sein Kündigungsrecht.", N)["NOTICE_WAIVER_ONE_SIDED"] == "check"
    assert "NOTICE_WAIVER_ONE_SIDED" not in one("Mieter und Vermieter verzichten zwei Jahre auf ihr Kündigungsrecht.", N)


def test_waiver_one_sided_is_fine_with_stepped_rent():
    text = ("§ 2 Kündigung\nDer Mieter verzichtet zwei Jahre auf sein Kündigungsrecht.\n"
            "§ 3 Staffelmiete\nDie Miete erhöht sich ab 1.1.2028 auf 900 €.\n")
    from tests.helpers import found
    assert "NOTICE_WAIVER_ONE_SIDED" not in found(text)


def test_notice_period():
    assert one("Der Mieter kann mit einer Frist von sechs Monaten kündigen.", N)["NOTICE_PERIOD_TOO_LONG"] == "invalid"
    assert one("Die Kündigungsfrist beträgt sechs Monate.", N)["NOTICE_PERIOD_TOO_LONG"] == "check"


def test_landlord_notice_extension_is_fine():
    r = one("Der Mieter kann mit drei Monaten kündigen. Die Kündigungsfrist für den Vermieter verlängert sich nach fünf Jahren auf sechs Monate.", N)
    assert "NOTICE_PERIOD_TOO_LONG" not in r


# -- use of the flat
def test_pet_ban():
    assert "PET_BAN" in one("Die Haltung von Haustieren, insbesondere Hunden, ist untersagt.", "Tiere")
    assert "PET_BAN" in one("Der Mieter verpflichtet sich, keine Hunde und Katzen zu halten.", "Tiere")


def test_pet_consent_is_fine_but_small_animals_need_none():
    assert "PET_BAN" not in one("Hunde und Katzen dürfen nur mit Zustimmung des Vermieters gehalten werden.", "Tiere")
    assert "PET_BAN" in one("Jede Tierhaltung, auch von Kleintieren, bedarf der Zustimmung.", "Tiere")
    assert "PET_BAN" not in one("Kleintiere wie Hamster darf der Mieter frei halten; Hunde nur mit Zustimmung.", "Tiere")


def test_subletting():
    assert "SUBLETTING_BAN" in one("Untervermietung ist nicht gestattet.", "Untervermietung")
    assert "SUBLETTING_BAN" not in one("Untervermietung ist ohne Erlaubnis nicht gestattet.", "Untervermietung")


def test_combined_heading_does_not_leak():
    r = one("(1) Hunde sind nicht gestattet.", "Tierhaltung und Untervermietung")
    assert "PET_BAN" in r and "SUBLETTING_BAN" not in r


def test_access():
    assert "ACCESS_ANY_TIME" in one("Der Vermieter darf die Wohnung ohne Ankündigung betreten.", "Betreten")
    assert "ACCESS_ANY_TIME" not in one("Der Vermieter darf die Wohnung nach Ankündigung betreten.", "Betreten")


# -- money
def test_penalty():
    assert "CONTRACT_PENALTY" in one("Bei Verstoß wird eine Vertragsstrafe von 100 € fällig.")
    assert "CONTRACT_PENALTY" not in one("Die Miete ist bis zum dritten Werktag zu zahlen.", "Vertragsstrafe und Miete")


def test_admin_costs():
    assert "ADMIN_COSTS_AS_SERVICE_CHARGES" in one("Der Mieter trägt als Betriebskosten auch die Verwaltungskosten.")
    assert "ADMIN_COSTS_AS_SERVICE_CHARGES" not in one("Verwaltungskosten werden nicht umgelegt; Betriebskosten nach BetrKV.")


def test_rent_reduction():
    assert "NO_RENT_REDUCTION" in one("Der Mieter verzichtet auf das Recht zur Minderung.")
    assert "NO_RENT_REDUCTION" in one("Eine Mietminderung ist ausgeschlossen.")


def test_liability():
    assert "STRICT_LIABILITY" in one("Der Mieter haftet ohne Rücksicht auf Verschulden.")
    assert "STRICT_LIABILITY" in one("Der Mieter trägt die Kosten normaler Abnutzung.")
    assert "STRICT_LIABILITY" not in one("Für normale Abnutzung haftet der Mieter nicht.")


def test_one_sided_rent_increase():
    assert "ONE_SIDED_RENT_INCREASE" in one("Der Vermieter kann die Miete jederzeit einseitig erhöhen.")
    assert "ONE_SIDED_RENT_INCREASE" not in one("Die Miete wird nach dem Verbraucherpreisindex angepasst.")


def test_stepped_rent():
    assert "STEPPED_RENT_RULES" in one("Die Staffelmiete erhöht sich jährlich um 3 %.", "Staffelmiete")
    assert "STEPPED_RENT_RULES" in one("Die Staffelmiete erhöht sich halbjährlich um 20 €.", "Staffelmiete")
    assert "STEPPED_RENT_RULES" not in one("Staffelmiete: ab 1.1.2028 900 €, ab 1.1.2029 930 €.", "Staffelmiete")


def test_index_rent():
    assert one("Die Miete folgt dem Verbraucherpreisindex.", "Indexmiete")["INDEX_RENT_RULES"] == "info"
    assert one("Die Miete passt sich automatisch dem Verbraucherpreisindex an.", "Indexmiete")["INDEX_RENT_RULES"] == "invalid"


def test_severability():
    assert one("Sollte eine Bestimmung unwirksam sein, bleiben die übrigen Bestimmungen wirksam.")["SEVERABILITY"] == "info"
