# Contributing to erasure

Thanks for helping people take their data back! 👻

## Ways to help

1. **Add or verify a company.** Copy any file in `registry/companies/`, name it `<id>.toml`, and fill in the fields described in [`registry/README.md`](registry/README.md). Only use contact details the company publishes itself. If you've checked the details against the company's own site, set `verified = true` and link your source in the PR.
2. **Improve the reply audit.** Got a real reply that the audit misjudged? Remove the personal data, add it to `tests/fixtures/audit_cases.json` with the severities you expect, then fix the rules in **both** `erasure/audit.py` and `web/core.js`.
3. **Pick an issue.** Look for [`good first issue`](https://github.com/noumxan/erasure/labels/good%20first%20issue).

## Development

No dependencies are needed beyond Python 3.11+ and (for the web tests) Node 20+.

```bash
python -m unittest discover -s tests
node --test "web/*.test.mjs"
pipx run ruff check . && pipx run ruff format --check .
python scripts/build_site.py && python -m http.server -d _site 8000
```

## Ground rules

- **No personal data**, ever: not in code, fixtures, issues or screenshots.
- Keep the Python and JS engines in step. CI checks them against the same fixtures.
- Small PRs with a clear description are easiest to review.
- Be kind. This project is for everyone.
