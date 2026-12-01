---
name: mietvertrag-check
description: Check a German residential rental contract (Mietvertrag) for clauses courts hold invalid (renovation, deposit, small repairs, notice, pets, subletting, service charges) and explain them in English or German with the legal basis. Use when someone shares a German lease, asks whether a clause is valid, or a landlord demands renovation, a deposit or repair costs.
---

# mietvertrag-check

Use the `mietvertrag-check` command from this repository to review a German residential lease. The checker is the source of truth: report what it finds, explain it plainly, and do not add legal claims of your own.

## Steps

1. **Get the text.** If the user gave a PDF, run `pdftotext -layout file.pdf vertrag.txt` (install `poppler-utils` if needed). For a photo or scan, transcribe it and say that you did. For pasted text, save it to a file.
2. **Install if needed:** `pip install -e <this skill's folder>` (no dependencies).
3. **Run it** in the user's language:
   `mietvertrag-check vertrag.txt --lang en --format md` (or `--lang de`).
   If the report says the net rent was not found and the contract has a deposit, ask for the monthly net cold rent (Nettokaltmiete) and rerun with `--kaltmiete <amount>`.
4. **Explain the result**, most important first:
   - Start with the count of likely invalid clauses and what they mean for the user's money: deposit excess in euros, no renovation owed on move-out, no small-repair costs, notice possible after three months.
   - For each finding give the clause reference (§ and paragraph), a one-line quote, what it means for the user and the basis. Group the renovation findings: if any renovation clause is void, the user owes no renovation at all.
   - Mention "check" items as questions to clarify, and "info" items briefly.
   - If the report is clean, say the common problems were not found, not that the contract is fine.
5. **Ask what the user's situation is** if it changes the answer: before signing (they can ask for changes), during the tenancy, or at move-out (a landlord is demanding money).

## Optional: a letter to the landlord

If the user wants to push back on a specific demand, draft a short, polite German letter that names the clause, states that it is invalid and cites the basis from the report, and states what the user will or will not do. Keep it factual, no threats. Leave name, address and date for the user to fill in. Recommend sending it in text form (email or letter) and keeping a copy.

## Rules

- Never call the result legal advice. End with one line pointing to a local Mieterverein or a Fachanwalt für Mietrecht for a binding answer, especially when money or a deadline is involved.
- Do not invent rulings, amounts or deadlines. If the user asks about a clause the checker does not cover, say so and suggest the Mieterverein.
- Standard-form contracts (Formularverträge) are the norm; if the user says a clause was individually negotiated, say the assessment may differ.
- Keep the user's contract local. Do not upload it anywhere.
