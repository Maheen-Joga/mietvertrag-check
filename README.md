# mietvertrag-check

Check a German rental contract (Mietvertrag) for clauses that courts hold invalid, explained in
English or German with the statute or BGH ruling behind each one. Pure Python, no dependencies.

**Status: early development.** Built in small steps; checked items exist and are tested.

- [x] Read contracts: clauses, sentences, euro amounts, German number words
- [ ] Rules for invalid clauses (renovation, deposit, small repairs, notice, pets, service charges) with BGH basis
- [ ] Reports in English and German (text, Markdown, JSON) and a command line
- [ ] Claude skill (SKILL.md) and full documentation

Not legal advice. For a binding check ask a Mieterverein or a lawyer.

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT
