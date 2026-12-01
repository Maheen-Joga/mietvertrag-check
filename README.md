# mietvertrag-check

Check a German rental contract (Mietvertrag) for clauses that courts hold invalid, before you sign it or when the landlord asks you to pay for something.

Many German leases are old standard forms, and a lot of their clauses no longer hold up: renovation schedules, deposit terms, small-repair caps, notice waivers, pet bans. Tenants pay anyway because they don't know which ones are void. This tool reads the contract, quotes each problem clause, explains it in **English or German**, and cites the statute or the BGH ruling behind it.

Pure Python, no dependencies, nothing leaves your machine. Also works as a **Claude skill**.

![Report for the example contract](docs/example-report.png)

## Quick start

```bash
pip install git+https://github.com/Maheen-Joga/mietvertrag-check
mietvertrag-check mein-vertrag.txt              # English report
mietvertrag-check mein-vertrag.txt --lang de    # German report
```

The input is plain text. For a PDF, extract it first:

```bash
pdftotext -layout mietvertrag.pdf mietvertrag.txt
```

Try it without a contract of your own:

```bash
mietvertrag-check example > beispiel.txt
mietvertrag-check beispiel.txt
```

| Option | |
|---|---|
| `--lang en\|de` | report language (default English) |
| `--format text\|md\|json` | plain text, Markdown, or JSON for other tools |
| `--kaltmiete 850` | net rent per month, if the contract doesn't state it clearly (needed for the deposit check) |
| `-o FILE` | write the report to a file |
| `mietvertrag-check rules` | list every rule with its legal basis |

Exit status is `1` when at least one clause is likely invalid, so you can use it in scripts.

## What it checks

| Area | Flags | Basis |
|---|---|---|
| Renovation (Schönheitsreparaturen) | rigid schedules ("spätestens alle 3 Jahre") | BGH VIII ZR 361/03 |
| | share of costs on move-out (Quotenabgeltung) | BGH VIII ZR 242/13 |
| | renovation on move-out regardless of condition | BGH VIII ZR 308/02, VIII ZR 316/06 |
| | remove all wallpaper on move-out | BGH VIII ZR 152/05 |
| | professional firm required | BGH VIII ZR 294/09 |
| | prescribed colours during the tenancy | BGH VIII ZR 224/07 |
| | hint: flat handed over unrenovated | BGH VIII ZR 185/14 |
| Small repairs (Kleinreparaturen) | missing cap per repair or per year, caps too high, duty to do the work | BGH VIII ZR 91/88, VIII ZR 129/91 |
| Deposit (Kaution) | more than 3 × net rent (computes the excess), whole sum at once, extra guarantee | § 551 BGB |
| Notice (Kündigung) | waiver over 4 years, one-sided waiver, tenant notice over 3 months | BGH VIII ZR 27/04; § 573c BGB |
| Use of the flat | general pet ban, ban on small animals, total subletting ban, landlord access at any time | BGH VIII ZR 168/12; § 553 BGB; BGH VIII ZR 289/13 |
| Money | contractual penalty, management costs as service charges, no rent reduction, liability without fault, rent raised at will, stepped rent in %, automatic index rent, stepped + index together | §§ 555, 556, 536, 538, 557a, 557b BGB; § 1 BetrKV |
| Info | Mietpreisbremse check with the 30-month Rüge rule (in force to 31.12.2029); severability clauses don't rescue void terms | §§ 556d-556g, 306 BGB |

Levels:

- **likely invalid**: the wording matches a pattern the statute or the BGH treats as void.
- **check**: may be void depending on details the text alone doesn't settle.
- **info**: not a defect, but something to know about this clause.

[`examples/problem-contract.txt`](examples/problem-contract.txt) plants every pattern. [`examples/fair-contract.txt`](examples/fair-contract.txt) uses valid wording for the same topics and must come out clean; the tests hold both, plus a set of ordinary clauses that must raise no alarm.

## Use it as a Claude skill

```bash
git clone https://github.com/Maheen-Joga/mietvertrag-check ~/.claude/skills/mietvertrag-check
pip install -e ~/.claude/skills/mietvertrag-check
```

Then give Claude your contract and ask "is anything in my Mietvertrag invalid?". The skill ([SKILL.md](SKILL.md)) extracts the text, runs the checker, explains the results in your language, and can draft a short letter to the landlord about a specific clause. It does not invent rules beyond the checker's and always points to a Mieterverein for a binding answer.

## Limits

- **Not legal advice.** It finds common patterns in standard-form residential leases. Individually negotiated clauses, commercial leases, furnished short lets, student halls and subsidised housing can follow different rules.
- Pattern matching can miss unusual wording and can misread a clause. Every finding quotes the sentence it is based on so you can judge it.
- Whether a renovation clause is void can also depend on facts outside the contract (was the flat renovated when you moved in?). Those are flagged as hints.
- For a binding check, a local **Mieterverein** (tenants' association) advises members, usually for a small monthly fee, and a lawyer specialised in tenancy law (Fachanwalt für Mietrecht) can act for you.

## Development

```bash
pip install -e ".[dev]"
pytest
```

Rules live in [`mietcheck/rules.py`](mietcheck/rules.py), one function per rule with its legal basis and the English and German text. A new rule needs a positive and a negative test in `tests/test_rules.py`.

## License

MIT
