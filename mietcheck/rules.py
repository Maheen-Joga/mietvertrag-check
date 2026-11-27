"""Clause rules for German residential tenancy contracts (Wohnraummietvertrag).

Each rule reads one clause and says whether it matches a pattern that the law
or the Bundesgerichtshof (BGH) treats as invalid, worth checking, or worth
knowing. Most German leases are standard forms (Formularverträge), so the
§§ 305-310 BGB rules on standard terms apply; an individually negotiated
clause can be judged differently.

Levels:
  invalid  the wording matches a pattern courts or the statute hold void
  check    may be void depending on details the text alone does not settle
  info     not a defect; something the tenant should know about this clause
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, Optional

from .text import NUM, Clause, amounts, euro, fold, number, percents

LEVELS = ("invalid", "check", "info")


@dataclass
class Facts:
    """What the contract says about itself, filled in before the clause rules run."""
    kaltmiete: Optional[float] = None
    kaltmiete_ref: str = ""
    has_staffel: bool = False
    has_index: bool = False
    handed_over_renovated: bool = False


@dataclass
class Hit:
    pattern: str                       # picks the sentence shown as evidence
    values: dict = field(default_factory=dict)
    level: Optional[str] = None        # overrides the rule's default level


@dataclass
class Rule:
    code: str
    level: str
    basis: str
    text: dict                          # lang -> (title, explanation with {placeholders})
    test: Callable[[Clause, Facts], Optional[Hit]]


RULES: list[Rule] = []


def rule(code, level, basis, en, de):
    def deco(fn):
        RULES.append(Rule(code, level, basis, {"en": en, "de": de}, fn))
        return fn
    return deco


def has(t: str, pattern: str) -> bool:
    return re.search(pattern, t) is not None


def topic(c: Clause, pattern: str) -> bool:
    """Topic test that also looks at the section heading ('§ 6 Schönheitsreparaturen')."""
    return has(c.folded, pattern) or has(c.context, pattern)


GAP = r"(?:[\w,.\-]+\s+)"   # one word, possibly followed by a comma, inside a phrase pattern


# ---------------------------------------------------------------- Schönheitsreparaturen

RENOV = r"schoenheitsreparatur|renovier|malerarbeit|anstrich|streichen|tapezier"
SOFT = r"in der regel|im allgemeinen|ueblicherweise|regelmaessig|wenn erforderlich|soweit erforderlich|je nach|bei bedarf|grad der abnutzung|zustand"


def renov(c: Clause) -> bool:
    return topic(c, RENOV)


@rule("RENOVATION_FIXED_SCHEDULE", "invalid", "BGH, 23.6.2004 – VIII ZR 361/03; § 307 BGB",
      ("Rigid renovation schedule",
       "Renovation is due after fixed periods no matter how the flat looks. Courts hold such "
       "rigid schedules void, and with them the whole duty to renovate: you owe no regular "
       "renovation during the tenancy and none when you move out."),
      ("Starrer Fristenplan für Schönheitsreparaturen",
       "Die Renovierung ist nach festen Fristen fällig, egal wie die Wohnung aussieht. Starre "
       "Fristen sind unwirksam, und mit ihnen die gesamte Renovierungspflicht: Sie schulden "
       "weder laufende Schönheitsreparaturen noch eine Renovierung beim Auszug."))
def _fixed(c, f):
    if not renov(c):
        return None
    period = rf"(?:alle|spaetestens nach|nach ablauf von|jeweils nach|nach)\s+(?:je(?:weils)?\s+)?{NUM}\s+jahr"
    if not has(c.folded, period) and not has(c.folded, rf"{NUM}\s*jahre?s?-?(?:frist|turnus|rhythmus)"):
        return None
    if has(c.folded, r"spaetestens|mindestens|zwingend|unbedingt") or not has(c.folded, SOFT):
        return Hit(rf"{NUM}\s+jahr|spaetestens|frist")
    return None


@rule("RENOVATION_SHARE_ON_MOVEOUT", "invalid", "BGH, 18.3.2015 – VIII ZR 242/13; § 307 BGB",
      ("Share of renovation costs on move-out (Quotenabgeltung)",
       "You would pay a percentage of renovation costs when you leave before renovation is "
       "due. The BGH holds these clauses void in every standard lease, whatever state the "
       "flat was in at the start."),
      ("Quotenabgeltungsklausel",
       "Beim Auszug vor Fälligkeit sollen Sie einen Anteil der Renovierungskosten zahlen. "
       "Der BGH hält solche Klauseln in Formularmietverträgen generell für unwirksam, "
       "unabhängig vom Zustand der Wohnung bei Einzug."))
def _quote(c, f):
    if not renov(c) or not has(c.folded, r"auszug|beendigung|ende des mietverhaeltnisses|ausziehen|endet|zieht\b.*\baus\b|vor (?:ablauf|faelligkeit)"):
        return None
    if has(c.folded, r"anteilig|quote|abgeltung|kostenvoranschlag|prozent der|\d+\s*% der|\d+\s*%"):
        return Hit(r"anteilig|quote|abgeltung|kostenvoranschlag|%|prozent")
    return None


@rule("RENOVATION_ON_MOVEOUT", "invalid", "BGH, 14.5.2003 – VIII ZR 308/02; BGH, 12.9.2007 – VIII ZR 316/06",
      ("Renovation on move-out regardless of condition",
       "You would have to renovate when you leave even if you renovated recently or the flat "
       "shows little wear. Such end-of-tenancy renovation clauses are void."),
      ("Endrenovierungsklausel",
       "Sie sollen beim Auszug renovieren, auch wenn die letzte Renovierung kurz zurückliegt "
       "oder kaum Abnutzung besteht. Solche Endrenovierungsklauseln sind unwirksam."))
def _endrenov(c, f):
    if not has(c.folded, r"auszug|beendigung|ende des mietverhaeltnisses|rueckgabe|ausziehen"):
        return None
    if has(c.folded, r"faellig|soweit erforderlich|wenn erforderlich|bei bedarf|abnutzung"):
        return None
    hand_back = r"renoviert\w*\s+(?:\w+\s+){0,3}(?:zurueck)?(?:zu(?:rueck)?)?(?:geben|uebergeben)|frisch gestrichen|renoviertem zustand"
    must = r"(?:auszug|beendigung|rueckgabe)\w*\W+(?:\w+\W+){0,8}(?:zu renovieren|renovieren|zu streichen|streichen|schoenheitsreparaturen\s+(?:\w+\s+){0,2}(?:aus|durch)zufuehren)"
    if has(c.folded, hand_back) or has(c.folded, must):
        return Hit(r"renoviert|renovier|streichen|gestrichen|schoenheitsreparatur")
    return None


@rule("WALLPAPER_REMOVAL", "invalid", "BGH, 5.4.2006 – VIII ZR 152/05",
      ("Remove all wallpaper on move-out",
       "A standard clause that makes you remove all wallpaper when you leave, however long "
       "you lived there, is void."),
      ("Tapetenklausel",
       "Eine Formularklausel, nach der Sie beim Auszug alle Tapeten entfernen müssen, "
       "unabhängig von der Wohndauer, ist unwirksam."))
def _wallpaper(c, f):
    if has(c.folded, r"tapete") and has(c.folded, r"entfern|beseitig|abzuloesen|abloes") and \
       has(c.folded, r"auszug|beendigung|rueckgabe|ende des mietverhaeltnisses"):
        return Hit(r"tapete")
    return None


@rule("RENOVATION_BY_TRADESMAN", "invalid", "BGH, 9.6.2010 – VIII ZR 294/09",
      ("Renovation must be done by a professional",
       "The clause requires a specialist firm or says you must 'have it done'. You may "
       "renovate yourself if the work is done properly, so this clause is void, and courts "
       "treat the whole renovation duty as void with it."),
      ("Fachhandwerkerklausel",
       "Die Klausel verlangt eine Fachfirma oder dass Sie Arbeiten 'ausführen lassen'. Sie "
       "dürfen fachgerecht selbst renovieren; die Klausel ist unwirksam und mit ihr die "
       "Renovierungspflicht insgesamt."))
def _trades(c, f):
    if renov(c) and has(c.folded, r"(?:durch|von)\s+(?:einen|eine|einem|ein)?\s*(?:fachfirma|fachhandwerker|fachbetrieb|malerbetrieb|malerfachbetrieb|handwerker)|ausfuehren zu lassen|ausfuehren lassen|durchfuehren zu lassen"):
        return Hit(r"fach|ausfuehren|handwerker|malerbetrieb")
    return None


@rule("RENOVATION_COLOUR", "check", "BGH, 18.6.2008 – VIII ZR 224/07; BGH, 22.2.2012 – VIII ZR 205/11; BGH, 11.9.2012 – VIII ZR 237/11",
      ("Prescribed colours",
       "Rules on which colours to use during the tenancy are void, and courts treat the whole "
       "renovation duty as void with them. Asking for neutral, light colours only when you "
       "hand the flat back can be valid. Check which of the two this clause does."),
      ("Farbwahlklausel",
       "Farbvorgaben für die Zeit während der Mietdauer sind unwirksam, und mit ihnen die "
       "Renovierungspflicht. Nur für die Rückgabe darf ein heller, neutraler Zustand verlangt "
       "werden. Prüfen Sie, was diese Klausel regelt."))
def _colour(c, f):
    if not renov(c):
        return None
    if has(c.folded, r"\b(weiss\w*|neutral\w*|hell\w*|dezent\w*)\s+(?:\w+\s+)?(farb|toen|anstrich|gestrichen|streichen)") or \
       has(c.folded, r"(farbe|farbton|farbtoene)\s+(?:\w+\s+){0,4}(weiss|neutral|hell)") or \
       has(c.folded, r"bisherigen ausfuehrungsart|nur mit (?:vorheriger )?(?:schriftlicher )?zustimmung (?:des vermieters )?(?:von der|abweichen)"):
        lvl = "invalid" if has(c.folded, r"waehrend|laufzeit|mietzeit|bisherigen ausfuehrungsart") else None
        return Hit(r"weiss|neutral|hell|farb|ausfuehrungsart", level=lvl)
    return None


@rule("RENOVATION_UNRENOVATED_FLAT", "info", "BGH, 18.3.2015 – VIII ZR 185/14",
      ("Renovation duty and an unrenovated flat",
       "If the flat was not freshly renovated when you moved in and you got no adequate "
       "compensation (half a month's rent was not enough in the BGH case), this renovation "
       "clause is void. The landlord has to prove the compensation. Photos and the handover "
       "record (Übergabeprotokoll) from move-in are your evidence."),
      ("Renovierungspflicht bei unrenoviert übergebener Wohnung",
       "Wurde die Wohnung unrenoviert übergeben und erhielten Sie keinen angemessenen "
       "Ausgleich (eine halbe Monatsmiete reichte dem BGH nicht), ist die Klausel unwirksam. "
       "Den Ausgleich muss der Vermieter beweisen. Fotos und Übergabeprotokoll vom Einzug "
       "sind Ihre Beweise."))
def _unrenov(c, f):
    if f.handed_over_renovated:
        return None
    if has(c.folded, r"schoenheitsreparatur") and has(c.folded, r"mieter\w*\s+(?:\w+\s+){0,6}(?:traegt|tragen|uebernimmt|uebernehmen|durchzufuehren|auszufuehren|verpflichtet)|obliegen dem mieter|traegt der mieter|uebernimmt der mieter"):
        return Hit(r"schoenheitsreparatur")
    return None


# ---------------------------------------------------------------- Kleinreparaturen

@rule("SMALL_REPAIRS", "invalid", "BGH, 7.6.1989 – VIII ZR 91/88; BGH, 6.5.1992 – VIII ZR 129/91",
      ("Small repairs clause (Kleinreparaturen)",
       "{problem}"),
      ("Kleinreparaturklausel",
       "{problem_de}"))
def _small(c, f):
    if not topic(c, r"kleinreparatur|kleine(?:re)? (?:instandhaltung|instandsetzung|reparatur)|kleine(?:re)?n? (?:instandhaltungen|instandsetzungen|reparaturen)|bagatellschaeden|bagatellreparatur"):
        return None
    t = c.folded
    money = amounts(t)
    per_repair = has(t, r"je (?:einzelne )?(?:reparatur|einzelfall|fall|schaden)|pro (?:reparatur|einzelfall|fall|schaden)|im einzelfall|einzelreparatur|einzelne reparatur")
    per_year = has(t, r"jahr|jaehrlich|kalenderjahr|jahresmiete|jahreskaltmiete|jahresnettokaltmiete")
    pct = percents(t)
    problems, problems_de, level = [], [], "info"
    if not per_repair or not money:
        problems.append("There is no cap per repair. Without one the clause is void and the landlord pays all repairs.")
        problems_de.append("Es fehlt eine Obergrenze je Reparatur. Ohne sie ist die Klausel unwirksam; der Vermieter trägt alle Reparaturen.")
        level = "invalid"
    if not per_year:
        problems.append("There is no yearly cap. Without one the clause is void.")
        problems_de.append("Es fehlt eine Jahreshöchstgrenze. Ohne sie ist die Klausel unwirksam.")
        level = "invalid"
    if per_repair and money:
        cap = money[0]
        if cap > 150:
            problems.append(f"The cap per repair is {euro(cap)}, well above the 75-120 € courts have usually accepted. The BGH sets no fixed limit, but a cap this high may make the clause void. Have it checked.")
            problems_de.append(f"Die Grenze je Reparatur liegt bei {euro(cap)}, deutlich über den meist akzeptierten 75-120 €. Der BGH nennt keinen festen Betrag, aber so hoch kann die Klausel unwirksam machen. Prüfen lassen.")
            level = level if level == "invalid" else "check"
        elif cap > 120:
            problems.append(f"The cap per repair is {euro(cap)}, above the 75-120 € range courts usually accept. Have it checked.")
            problems_de.append(f"Die Grenze je Reparatur liegt bei {euro(cap)}, über den üblich akzeptierten 75-120 €. Prüfen lassen.")
            level = level if level == "invalid" else "check"
    if pct and max(pct) > 8:
        problems.append(f"The yearly cap of {max(pct):g} % of the annual rent is above the usual 6-8 %. Have it checked.")
        problems_de.append(f"Die Jahresgrenze von {max(pct):g} % der Jahresmiete liegt über den üblichen 6-8 %. Prüfen lassen.")
        level = level if level == "invalid" else "check"
    if has(t, r"(?:hat|haben|ist|sind)\s+(?:\w+\s+){0,6}(?:selbst |auf eigene kosten )?(?:durchzufuehren|auszufuehren|zu beheben|zu beseitigen|zu reparieren)|selbst (?:zu )?(?:beheben|reparieren)"):
        problems.append("It makes you carry out repairs yourself. A clause may only make you pay for them, so this part is likely void.")
        problems_de.append("Sie sollen Reparaturen selbst durchführen. Zulässig ist nur eine Kostenbeteiligung; dieser Teil ist wahrscheinlich unwirksam.")
        level = "invalid"
    if not problems:
        problems.append("It has a cap per repair and a yearly cap, as required. Only parts you use directly (taps, switches, handles) may be covered, and repairs above the cap are paid entirely by the landlord.")
        problems_de.append("Sie enthält Einzel- und Jahresgrenze, wie verlangt. Erfasst sein dürfen nur Teile mit direktem Zugriff (Hähne, Schalter, Griffe); teurere Reparaturen zahlt der Vermieter ganz.")
    return Hit(r"kleinreparatur|reparatur|bagatell", {"problem": " ".join(problems), "problem_de": " ".join(problems_de)}, level)


# ---------------------------------------------------------------- Kaution

DEPOSIT = r"kaution|mietsicherheit|sicherheitsleistung"


@rule("DEPOSIT_TOO_HIGH", "invalid", "§ 551 Abs. 1, 4 BGB",
      ("Deposit above three months' net rent",
       "{detail} The deposit may be at most three months' rent without service charges "
       "(Nettokaltmiete). The excess is void and you can reclaim it; the rest stays owed."),
      ("Kaution über drei Nettokaltmieten",
       "{detail_de} Die Kaution darf höchstens drei Monatsmieten ohne Betriebskosten "
       "betragen. Der Mehrbetrag ist unwirksam und kann zurückgefordert werden; der Rest "
       "bleibt geschuldet."))
def _deposit_high(c, f):
    t = c.folded
    if not topic(c, DEPOSIT):
        return None
    m = re.search(rf"{NUM}\s*(?:fache[n]?\s+)?(?:monats|netto|kalt|grund|brutto|warm|gesamt)?\w*\s*mieten?\b", t)
    if m and has(m.group(0), r"miete"):
        months = number(m.group(1))
        if has(t, r"bruttomiete|warmmiete|gesamtmiete|einschliesslich (?:der )?(?:betriebs|neben)kosten|inklusive (?:der )?(?:betriebs|neben)kosten|inkl\. (?:betriebs|neben)kosten"):
            return Hit(r"miete", {"detail": f"The deposit is {months:g} months' rent including service charges.",
                                  "detail_de": f"Die Kaution beträgt {months:g} Monatsmieten einschließlich Betriebskosten."})
        if months > 3:
            return Hit(r"miete", {"detail": f"The deposit is {months:g} months' rent.",
                                  "detail_de": f"Die Kaution beträgt {months:g} Monatsmieten."})
    if f.kaltmiete:
        money = [a for a in amounts(t) if a > f.kaltmiete * 0.5]
        if money and money[0] > 3 * f.kaltmiete + 0.005:
            excess = money[0] - 3 * f.kaltmiete
            return Hit(r"€|eur", {
                "detail": f"The deposit is {euro(money[0])}, but three times the net rent of {euro(f.kaltmiete)} is {euro(3 * f.kaltmiete)}: {euro(excess)} too much.",
                "detail_de": f"Die Kaution beträgt {euro(money[0])}, drei Nettokaltmieten von {euro(f.kaltmiete)} sind {euro(3 * f.kaltmiete)}: {euro(excess)} zu viel."})
    return None


@rule("DEPOSIT_LUMP_SUM", "invalid", "§ 551 Abs. 2, 4 BGB",
      ("Deposit demanded in one payment",
       "You have the right to pay a cash deposit in three equal monthly instalments, the first "
       "at the start of the tenancy. A clause that demands it all at once, on signing or "
       "before key handover, is void in that part."),
      ("Kaution in einer Summe",
       "Sie dürfen eine Barkaution in drei gleichen Monatsraten zahlen, die erste zu "
       "Mietbeginn. Eine Pflicht zur Zahlung auf einmal, bei Unterzeichnung oder vor "
       "Schlüsselübergabe ist insoweit unwirksam."))
def _deposit_lump(c, f):
    t = c.folded
    if not topic(c, DEPOSIT):
        return None
    if has(t, r"(?:bei|vor|mit|nach) (?:der )?(?:unterzeichnung|abschluss|vertragsschluss|vertragsunterzeichnung|uebergabe|schluesseluebergabe|einzug|bezug)|in einer summe|in einem betrag|auf einmal|vollstaendig vor|in voller hoehe (?:bei|vor)|ratenzahlung (?:ist )?(?:ausgeschlossen|nicht)|keine ratenzahlung"):
        return Hit(r"unterzeichnung|abschluss|uebergabe|einzug|summe|betrag|einmal|rate|vor")
    return None


@rule("DEPOSIT_EXTRA_SECURITY", "check", "§ 551 Abs. 1, 4 BGB",
      ("Guarantee on top of the deposit",
       "All securities together (cash deposit, bank or parental guarantee) may not exceed "
       "three months' net rent. A guarantee demanded in addition to a full deposit is void "
       "in the excess."),
      ("Bürgschaft zusätzlich zur Kaution",
       "Alle Sicherheiten zusammen (Barkaution, Bank- oder Elternbürgschaft) dürfen drei "
       "Nettokaltmieten nicht übersteigen. Eine zusätzliche Bürgschaft neben voller Kaution "
       "ist im Übermaß unwirksam."))
def _deposit_extra(c, f):
    t = c.folded
    if has(t, r"buergschaft") and topic(c, DEPOSIT) and has(t, r"zusaetzlich|daneben|ausserdem|neben der|weitere"):
        return Hit(r"buergschaft")
    return None


# ---------------------------------------------------------------- Kündigung

@rule("NOTICE_WAIVER_TOO_LONG", "invalid", "BGH, 6.4.2005 – VIII ZR 27/04; BGH, 8.12.2010 – VIII ZR 86/10",
      ("Notice waiver longer than four years",
       "You give up your right to give notice for {years:g} years. In a standard lease a "
       "waiver of more than four years is void as a whole, so you can give notice with the "
       "normal three months."),
      ("Kündigungsverzicht über vier Jahre",
       "Sie verzichten {years:g} Jahre auf Ihr Kündigungsrecht. Ein formularmäßiger Verzicht "
       "über vier Jahre ist insgesamt unwirksam; Sie können mit der normalen Frist von drei "
       "Monaten kündigen."))
def _waiver(c, f):
    t = c.folded
    if not has(t, r"kuendigung|kuendigungsrecht|kuendigen") or not has(t, r"verzicht|ausgeschlossen|ausschluss|nicht (?:ordentlich )?kuendigen|keine ordentliche kuendigung"):
        return None
    years = [number(m.group(1)) for m in re.finditer(rf"{NUM}\s+jahr", t)]
    years += [number(m.group(1)) / 12 for m in re.finditer(rf"{NUM}\s+monat", t) if number(m.group(1)) > 12]
    if years and max(years) > 4:
        return Hit(r"jahr|verzicht|ausgeschlossen", {"years": max(years)})
    return None


@rule("NOTICE_WAIVER_ONE_SIDED", "check", "BGH, 19.11.2008 – VIII ZR 30/08; § 557a Abs. 3 BGB",
      ("Only you give up notice",
       "The waiver seems to bind only you. In a standard lease that is generally valid only "
       "together with a stepped rent (Staffelmiete); otherwise it must bind both sides. Check "
       "who the clause binds."),
      ("Einseitiger Kündigungsverzicht des Mieters",
       "Der Verzicht scheint nur Sie zu binden. Formularmäßig ist das grundsätzlich nur "
       "zusammen mit einer Staffelmiete zulässig, sonst muss er beidseitig sein. Prüfen Sie, "
       "wen die Klausel bindet."))
def _waiver_one(c, f):
    t = c.folded
    if not has(t, r"verzicht|ausgeschlossen|ausschluss") or not has(t, r"kuendigung|kuendigungsrecht"):
        return None
    if has(t, r"beide|beiderseit|gegenseitig|wechselseitig|vertragsparteien|parteien verzichten|vermieter und mieter|mieter und vermieter") or f.has_staffel:
        return None
    if has(t, r"(?<!ver)mieter"):
        return Hit(r"verzicht|ausgeschlossen")
    return None


@rule("NOTICE_PERIOD_TOO_LONG", "invalid", "§ 573c Abs. 1, 4 BGB",
      ("Notice period for the tenant longer than three months",
       "The clause sets {months:g} months. For a tenancy of indefinite duration your notice "
       "period is three months by law and a longer one is void. (Only the landlord's period "
       "grows with the length of the tenancy.)"),
      ("Kündigungsfrist für den Mieter über drei Monate",
       "Die Klausel nennt {months:g} Monate. Ihre Kündigungsfrist beträgt gesetzlich drei "
       "Monate; eine längere ist unwirksam. (Nur die Frist des Vermieters verlängert sich "
       "mit der Mietdauer.)"))
def _notice(c, f):
    if not has(c.folded, r"kuendig"):
        return None
    for s in c.sents:
        t = fold(s)
        if not has(t, r"kuendig") or has(t, r"verzicht|ausgeschlossen|ausschluss"):
            continue
        ms = [number(m.group(1)) for m in re.finditer(rf"{NUM}\s+monat", t)]
        if not ms or max(ms) <= 3:
            continue
        tenant = has(t, r"(?<!ver)mieter|beide|beiderseit|vertragsparteien|jede partei|jeder vertragspartei")
        landlord_only = has(t, r"vermieter") and not tenant
        if landlord_only or has(t, r"verlaengert sich (?:fuer den vermieter|die kuendigungsfrist des vermieters)"):
            continue
        return Hit(re.escape(fold(s)[:40]), {"months": max(ms)}, None if tenant else "check")
    return None


# ---------------------------------------------------------------- Use of the flat

@rule("PET_BAN", "invalid", "BGH, 20.3.2013 – VIII ZR 168/12; BGH, 14.11.2007 – VIII ZR 340/06",
      ("General ban on pets",
       "A standard clause that bans dogs and cats outright, or bans small animals, is void. "
       "Small animals in cages or tanks (hamsters, fish, budgies) need no permission at all; "
       "for dogs and cats the landlord has to weigh your case individually."),
      ("Generelles Tierhaltungsverbot",
       "Ein formularmäßiges Verbot von Hunden und Katzen oder von Kleintieren ist unwirksam. "
       "Kleintiere (Hamster, Fische, Wellensittiche) brauchen keine Erlaubnis; bei Hunden und "
       "Katzen muss der Vermieter im Einzelfall abwägen."))
def _pets(c, f):
    t = c.folded
    if not has(t, r"tierhaltung|haustier|hunde?\b|katzen?\b|tiere\b|kleintier"):
        return None
    ban = has(t, rf"(?:tierhaltung|haustier\w*|tiere|hunde|katzen|kleintier\w*),?\s+{GAP}{{0,6}}(?:nicht gestattet|untersagt|verboten|nicht erlaubt|ausgeschlossen|nicht zulaessig|unzulaessig)|keine (?:haustiere|tiere|hunde|katzen|kleintiere)|(?:nicht gestattet|untersagt|verboten)\w*\s+{GAP}{{0,3}}(?:tiere|hunde|katzen)")
    if not ban:
        if has(t, r"kleintier") and has(t, r"zustimmung|erlaubnis|genehmigung") and not has(t, rf"kleintier\w*,?\s+{GAP}{{0,8}}(?:frei|ohne|ausgenommen|erlaubt|gestattet|zulaessig|darf)|ausgenommen {GAP}{{0,3}}kleintier"):
            return Hit(r"kleintier", level="invalid")
        return None
    if has(t, r"ohne (?:vorherige )?(?:schriftliche )?(?:zustimmung|erlaubnis|genehmigung)") and not has(t, r"keine (?:haustiere|tiere|hunde|katzen)"):
        return None
    return Hit(r"tier|hund|katze")


@rule("SUBLETTING_BAN", "invalid", "§ 553 Abs. 1, 3 BGB",
      ("Subletting ruled out completely",
       "If you have a legitimate interest that arose after signing (a partner moving in, "
       "a job abroad, money), you are entitled to permission to let part of the flat. A "
       "clause that rules this out entirely is void to that extent."),
      ("Ausschluss der Untervermietung",
       "Bei einem nach Vertragsschluss entstandenen berechtigten Interesse (Partner zieht "
       "ein, Auslandsaufenthalt, finanzielle Gründe) haben Sie Anspruch auf Erlaubnis, einen "
       "Teil der Wohnung zu überlassen. Ein vollständiger Ausschluss ist insoweit unwirksam."))
def _sublet(c, f):
    t = c.folded
    if not has(t, r"untervermiet|gebrauchsueberlassung an dritte|ueberlassung an dritte|aufnahme (?:von )?dritte|weitervermiet"):
        return None
    if has(t, r"(?:nicht gestattet|untersagt|verboten|nicht erlaubt|ausgeschlossen|nicht zulaessig|unzulaessig|grundsaetzlich nicht)") and \
       not has(t, r"(?:ohne|mit|nach) (?:vorherige[rn]? )?(?:schriftliche[rn]? )?(?:zustimmung|erlaubnis|genehmigung)"):
        return Hit(r"untervermiet|dritte")
    return None


@rule("ACCESS_ANY_TIME", "invalid", "BGH, 4.6.2014 – VIII ZR 289/13; § 307 BGB",
      ("Landlord may enter at any time",
       "The landlord may only enter for a concrete reason (repairs, meter reading, showing "
       "the flat to buyers or new tenants), with notice and at reasonable times. A right to "
       "enter at any time or without notice is void."),
      ("Betretungsrecht jederzeit",
       "Der Vermieter darf die Wohnung nur aus konkretem Anlass (Reparatur, Ablesen, "
       "Besichtigung durch Interessenten), nach Ankündigung und zu üblichen Zeiten betreten. "
       "Ein Recht zum jederzeitigen oder unangekündigten Betreten ist unwirksam."))
def _access(c, f):
    t = c.folded
    if has(t, r"betret|besichtig|zutritt|einlass|zugang zur wohnung|wohnung zu begehen") and \
       has(t, r"jederzeit|ohne (?:vorherige )?(?:ankuendigung|anmeldung|absprache|vorankuendigung)|unangemeldet|unangekuendigt|zu jeder (?:tages)?zeit"):
        return Hit(r"jederzeit|ohne|unangemeldet|unangekuendigt|zu jeder")
    return None


# ---------------------------------------------------------------- Money

@rule("CONTRACT_PENALTY", "invalid", "§ 555 BGB",
      ("Contractual penalty",
       "A residential lease may not promise the landlord a penalty (Vertragsstrafe). Such "
       "an agreement is void by statute."),
      ("Vertragsstrafe",
       "Im Wohnraummietvertrag darf sich der Vermieter keine Vertragsstrafe versprechen "
       "lassen. Die Vereinbarung ist kraft Gesetzes unwirksam."))
def _penalty(c, f):
    if has(c.folded, r"vertragsstrafe|konventionalstrafe|strafgebuehr|strafzahlung|\bstrafe\b|\bstrafe von"):
        return Hit(r"strafe")
    return None


@rule("ADMIN_COSTS_AS_SERVICE_CHARGES", "invalid", "§ 556 Abs. 1 BGB; § 1 Abs. 2 BetrKV",
      ("Management or maintenance costs passed on",
       "Management fees (Verwaltungskosten) and maintenance or repair reserves "
       "(Instandhaltung) are not service charges for a flat. They cannot be passed on to you "
       "in the Nebenkostenabrechnung."),
      ("Verwaltungs- oder Instandhaltungskosten als Betriebskosten",
       "Verwaltungskosten und Instandhaltungs- oder Instandsetzungskosten sind bei Wohnraum "
       "keine Betriebskosten und dürfen nicht über die Nebenkostenabrechnung umgelegt werden."))
def _admin(c, f):
    t = c.folded
    if has(t, r"verwaltungskosten|verwalterkosten|verwaltergebuehr|verwaltungsgebuehr|kontofuehrungsgebuehr|instandhaltungsruecklage|instandhaltungskosten|instandsetzungskosten") and \
       has(t, r"betriebskosten|nebenkosten|umlage|umgelegt|umzulegen|traegt der mieter|vom mieter zu tragen|zahlt der mieter|vorauszahlung"):
        if has(t, r"(?:nicht|keine)\s+(?:\w+\s+){0,3}(?:umgelegt|umlagefaehig|zu tragen)|ausgenommen|mit ausnahme"):
            return None
        return Hit(r"verwalt|instand|kontofuehrung")
    return None


@rule("NO_RENT_REDUCTION", "invalid", "§ 536 Abs. 4 BGB",
      ("Rent reduction for defects ruled out",
       "If the flat has a defect (mould, no heating, broken windows) the rent is reduced by "
       "law. A clause that excludes or restricts this to your disadvantage is void."),
      ("Ausschluss der Mietminderung",
       "Bei Mängeln (Schimmel, Heizungsausfall, defekte Fenster) mindert sich die Miete kraft "
       "Gesetzes. Eine Klausel, die das zu Ihrem Nachteil ausschließt oder beschränkt, ist "
       "unwirksam."))
def _minderung(c, f):
    t = c.folded
    if has(t, r"minderung\w*\s+(?:\w+\s+){0,6}(?:ausgeschlossen|nicht zulaessig|unzulaessig|nicht berechtigt|verzichtet)|nicht (?:zur )?(?:miet)?minderung berechtigt|(?:verzicht\w*|verzichtet)\s+(?:\w+\s+){0,6}minderung|keine (?:miet)?minderung|(?:miete )?nicht (?:zu )?mindern"):
        return Hit(r"minder")
    return None


@rule("STRICT_LIABILITY", "invalid", "§§ 307, 538 BGB",
      ("Liability regardless of fault or for normal wear",
       "You are liable for damage you or your guests cause, not for damage without fault, and "
       "never for normal wear from ordinary use. A clause that says otherwise is void."),
      ("Haftung ohne Verschulden oder für normale Abnutzung",
       "Sie haften für Schäden, die Sie oder Ihre Gäste verschulden, nicht ohne Verschulden "
       "und nie für normale Abnutzung durch vertragsgemäßen Gebrauch. Eine abweichende "
       "Klausel ist unwirksam."))
def _liability(c, f):
    t = c.folded
    if has(t, r"unabhaengig vo[nm] (?:einem |seinem |eigenen )?verschulden|ohne ruecksicht auf (?:ein )?verschulden|verschuldensunabhaengig|auch ohne (?:eigenes )?verschulden|auch wenn (?:ihn|den mieter) kein verschulden"):
        return Hit(r"verschulden")
    if has(t, r"(?:normale|gewoehnliche|uebliche|vertragsgemaesse)\w*\s+(?:\w+\s+){0,2}abnutzung") and \
       has(t, r"haftet|zu ersetzen|ersetzt|traegt|zu tragen|auf (?:seine )?kosten") and not has(t, r"\bnicht\b|\bkeine\b"):
        return Hit(r"abnutzung")
    return None


@rule("ONE_SIDED_RENT_INCREASE", "invalid", "§§ 557, 558 BGB",
      ("Landlord may raise the rent at will",
       "Rent increases follow the statute: by agreement, a stepped or index rent, or up to the "
       "local comparison rent (Mietspiegel) with your consent and the legal caps. A unilateral "
       "right to raise the rent is void."),
      ("Einseitiges Mieterhöhungsrecht",
       "Mieterhöhungen richten sich nach dem Gesetz: Vereinbarung, Staffel- oder Indexmiete "
       "oder Anpassung an die ortsübliche Vergleichsmiete mit Zustimmung und Kappungsgrenze. "
       "Ein einseitiges Erhöhungsrecht ist unwirksam."))
def _raise(c, f):
    t = c.folded
    if has(t, r"erhoeh|anpass|anheb") and has(t, r"miete") and \
       has(t, r"nach (?:billigem|freiem|eigenem) ermessen|einseitig|jederzeit|nach belieben|ohne zustimmung"):
        if has(t, r"index|verbraucherpreis|staffel"):
            return None
        return Hit(r"ermessen|einseitig|jederzeit|belieben|zustimmung")
    return None


@rule("STEPPED_RENT_RULES", "invalid", "§ 557a Abs. 1, 2 BGB",
      ("Stepped rent (Staffelmiete) not set out correctly",
       "{detail} Each step must be stated as a euro amount (new rent or increase) and stay "
       "unchanged for at least a year; otherwise the stepped rent agreement is void."),
      ("Staffelmiete fehlerhaft vereinbart",
       "{detail_de} Jede Staffel muss als Eurobetrag (neue Miete oder Erhöhung) ausgewiesen "
       "sein und mindestens ein Jahr gelten; sonst ist die Staffelvereinbarung unwirksam."))
def _staffel(c, f):
    t = c.folded
    if not topic(c, r"staffel"):
        return None
    if percents(t) and not amounts(t):
        return Hit(r"%|prozent", {"detail": "The steps are given as percentages, not euro amounts.",
                                  "detail_de": "Die Staffeln sind in Prozent statt in Euro angegeben."})
    if has(t, r"halbjaehrlich|vierteljaehrlich|monatlich (?:um|erhoeht)|alle (?:sechs|6|drei|3) monate"):
        return Hit(r"halbjaehrlich|vierteljaehrlich|monat", {"detail": "The steps come more often than once a year.",
                                                         "detail_de": "Die Staffeln folgen häufiger als jährlich."})
    return None


@rule("INDEX_RENT_RULES", "check", "§ 557b Abs. 2, 3 BGB",
      ("Index rent (Indexmiete)",
       "{detail}"),
      ("Indexmiete",
       "{detail_de}"))
def _index(c, f):
    t = c.folded
    if not topic(c, r"indexmiete|verbraucherpreisindex|preisindex|lebenshaltungskosten"):
        return None
    if has(t, r"automatisch|ohne (?:gesonderte )?(?:erklaerung|mitteilung)|halbjaehrlich|vierteljaehrlich|alle (?:sechs|6|drei|3) monate"):
        return Hit(r"automatisch|ohne|halbjaehrlich|vierteljaehrlich|monat", {
            "detail": "This clause seems to change the rent automatically or more often than yearly. An index rent must stay unchanged for at least a year, and each change only applies once the landlord declares it in text form with the index change and the new rent in euros, from the month after next.",
            "detail_de": "Die Klausel scheint die Miete automatisch oder öfter als jährlich zu ändern. Die Indexmiete muss mindestens ein Jahr unverändert bleiben; jede Änderung gilt erst nach Erklärung in Textform mit Indexänderung und neuer Miete in Euro, ab dem übernächsten Monat."},
            "invalid")
    return Hit(r"index|verbraucherpreis", {
        "detail": "The rent follows the consumer price index (VPI). It may change at most once a year, only by a declaration in text form, and with an index rent the landlord cannot also raise the rent to the Mietspiegel. When inflation is high, index rents rise faster than ordinary ones.",
        "detail_de": "Die Miete folgt dem Verbraucherpreisindex. Sie darf sich höchstens einmal jährlich und nur durch Erklärung in Textform ändern; eine Erhöhung auf die Vergleichsmiete ist daneben ausgeschlossen. Bei hoher Inflation steigt eine Indexmiete schneller."},
        "info")


@rule("SEVERABILITY", "info", "§ 306 BGB",
      ("Severability clause",
       "This does not rescue invalid standard clauses. A void standard term is replaced by the "
       "statute, not by 'the closest valid wording'. Courts do not cut a void clause down to "
       "a valid size."),
      ("Salvatorische Klausel",
       "Sie rettet unwirksame Formularklauseln nicht. An ihre Stelle tritt das Gesetz, nicht "
       "'die am nächsten kommende wirksame Regelung'; eine geltungserhaltende Reduktion "
       "gibt es nicht."))
def _severability(c, f):
    t = c.folded
    if has(t, r"salvatorisch") or (has(t, r"unwirksam|ungueltig|nichtig") and has(t, r"(?:uebrigen|sonstigen|restlichen) (?:bestimmungen|vereinbarungen|regelungen)|wirksamkeit des (?:uebrigen )?vertrag")):
        return Hit(r"unwirksam|ungueltig|nichtig|salvatorisch")
    return None


def explain(r: Rule, lang: str, values: dict) -> tuple[str, str]:
    title, body = r.text.get(lang, r.text["en"])
    return title, body.format(**values)
