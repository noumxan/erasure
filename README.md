<h1 align="center">erasure_</h1>

<p align="center">
  <b>Companies keep your data. Make them delete it.</b><br/>
  Send GDPR erasure and access requests, track the legal deadline, and audit the reply.
</p>

<p align="center">
  <a href="https://noumxan.github.io/erasure/"><img src="https://img.shields.io/badge/Try%20the%20app-live-7cf2c4?style=for-the-badge" alt="Try the app" /></a>
  <a href="https://github.com/noumxan/erasure/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/noumxan/erasure/ci.yml?branch=main&style=for-the-badge&label=tests" alt="CI" /></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge" alt="MIT" />
</p>

<p align="center"><img src="docs/screenshot.webp" width="820" alt="Writing a GDPR erasure request in the erasure web app" /></p>

## Why

Under UK and EU GDPR you can ask any company to **delete** your personal data (Article 17) or **send you a copy** of it (Article 15), and they must answer within one month. In practice, people don't know who to write to, what to say, when the deadline is, or whether the reply they get back actually answers the question.

`erasure` does all four:

| | |
|---|---|
| 🏢 **Registry** | Community-maintained list of companies with their privacy contacts and practical tips |
| ✉️ **Letters** | Plain-English erasure and access requests that cite the right articles |
| ⏱️ **Deadlines** | Calculated the way the ICO does it, including month-end and weekend rules and three-month extensions |
| 🔍 **Reply audit** | Explainable rules engine that flags vague promises, missing backup timelines, unexplained retention, ID over-collection and refusals without your right to complain |

**Local-first:** the web app runs entirely in your browser and the CLI stores everything in a local SQLite file. There's no server and no account, and nothing is sent anywhere.

## Web app

👉 **[noumxan.github.io/erasure](https://noumxan.github.io/erasure/)**

## CLI

```bash
pip install git+https://github.com/noumxan/erasure.git

erasure list instagram
erasure request spotify --name "Ada Lovelace" --email ada@example.com --track
erasure status
erasure update 1 extended          # company extended the deadline
erasure audit reply.txt            # or: pbpaste | erasure audit -
```

```text
$ echo "Your data will be deleted. Some information may remain in backups." | erasure audit -
Reply completeness: 33/100

❌ No mention of third parties or processors. Under Article 19 they should be told about your request.
⚠️  Reply only promises future deletion. Ask them to confirm in writing once it is done.
⚠️  Backups are mentioned without a timeframe. Ask when data will be purged from backups.
```

## How it's built

```
erasure/            Python package (stdlib only, no dependencies)
  registry.py       loads and validates registry/companies/*.toml
  letters.py        renders templates/*.txt
  deadlines.py      ICO-style one-month / three-month deadlines
  audit.py          deterministic rules engine for replies
  tracker.py        local SQLite tracker
  cli.py            argparse CLI
web/                static app (vanilla JS modules, no build step)
  core.js           same deadline + audit logic as the Python package
templates/          letter templates shared by the CLI and the web app
registry/companies  one TOML file per company
tests/fixtures/     audit cases run against BOTH engines, so they can't drift apart
```

The Python and JavaScript audit engines are checked against the same fixture file in CI. Writing that test caught a real bug: Python's `round()` rounds halves to even, while JavaScript's `Math.round` rounds them up, so the two engines gave different scores.

## Run locally

```bash
python -m unittest discover -s tests       # Python tests
node --test "web/*.test.mjs"               # web engine tests
python scripts/build_site.py && python -m http.server -d _site 8000
```

## Contributing

The easiest way to help is **adding a company**: copy a file in [`registry/companies`](registry/companies), fill in the fields and open a PR. See [CONTRIBUTING.md](CONTRIBUTING.md) and the [roadmap](ROADMAP.md). Issues labelled [`good first issue`](https://github.com/noumxan/erasure/labels/good%20first%20issue) are a great place to start.

## Disclaimer

`erasure` helps you exercise your own rights. It is not legal advice. If a company ignores you or refuses without good reason, you can [complain to the ICO](https://ico.org.uk/make-a-complaint/) (UK) or your local supervisory authority (EU).

Built by [Noumaan Syed](https://github.com/noumxan), growing out of my [Ghost Data Deletion Audit](https://github.com/noumxan/ghost-data-deletion-audit) (225th / 4,094, HackerRank Orchestrate 2026).
