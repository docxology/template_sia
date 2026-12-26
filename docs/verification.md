# Verification record — Template SIA

## Local commands

```bash
python -m pytest -q
```

## Expectations

- Run the commands above on the exact commit under review.
- Record exact commands and results in PR descriptions and [CHANGELOG.md](../CHANGELOG.md).
- Keep documentation links valid and release metadata consistent across `pyproject.toml`/`package.json`, `CITATION.cff`, `CHANGELOG.md` and `codemeta.json`.

## Documentation gate

Run `python scripts/check_docs_links.py` to verify relative links in public authoring documentation. The CI workflow runs this check before installing test dependencies.

The manuscript config lists the placeholder-free `standard_record/` files alongside the authored token-injected render sections.
