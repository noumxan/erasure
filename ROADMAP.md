# Roadmap

## v0.1 (now)
- [x] TOML company registry with validation
- [x] Erasure (Art. 17) and access (Art. 15) letters
- [x] ICO-style deadlines with weekend rule and extensions
- [x] Explainable reply audit (Python + JS, shared fixtures)
- [x] Local SQLite tracker + CLI
- [x] Local-first web app on GitHub Pages

## v0.2: coverage
- [ ] 50+ companies in the registry, starting with the UK's biggest retailers, banks, telecoms and data brokers
- [ ] Verify contact details for the starter companies
- [ ] UK bank holidays in deadline calculations
- [ ] Rectification (Art. 16) and objection (Art. 21) letters
- [ ] "Bulk mode": generate letters for several companies at once

## v0.3: smarter audit
- [ ] Move audit rules into one shared JSON file used by both engines
- [ ] Detect "we don't hold any data about you" replies
- [ ] Detect missing info in access-request (SAR) replies (purposes, recipients, retention)
- [ ] Draft a follow-up email from the audit findings

## v0.4: polish
- [ ] Calendar (.ics) export for deadlines
- [ ] Reminder notifications in the web app
- [ ] EU language templates (FR, DE, ES)
- [ ] Publish to PyPI
