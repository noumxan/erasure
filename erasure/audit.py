"""Audit a company's reply to an erasure request.

A deterministic, explainable rules engine (no LLM calls). Each rule looks for
evidence in the reply text and produces a finding with a severity:

- ``ok``      the reply covers this point
- ``warn``    something worth questioning or following up
- ``missing`` an obligation the reply does not address

The goal is not to give legal advice but to point the user at gaps worth
chasing, in the spirit of the Ghost Data Deletion Audit project.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

SEVERITY_ORDER = {"missing": 0, "warn": 1, "ok": 2}


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str  # "ok" | "warn" | "missing"
    message: str
    evidence: str = ""


def _search(patterns: list[str], text: str) -> str:
    """Return the sentence containing the first match, or ''."""
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            start = max(text.rfind(".", 0, match.start()) + 1, 0)
            end = text.find(".", match.end())
            end = len(text) if end == -1 else end + 1
            return " ".join(text[start:end].split())
    return ""


CONFIRMS_DELETION = [
    r"\b(have|has been|have been|was|were)\s+(permanently\s+)?(deleted|erased|removed)\b",
    r"\bdeletion (is|has been) (complete|completed)\b",
    r"\bwe (deleted|erased|removed)\b",
]
FUTURE_ONLY = [
    r"\bwill (be )?(delete|deleted|erase|erased|remove|removed)\b",
    r"\bscheduled for (deletion|erasure)\b",
    r"\bwithin \d+ (days|weeks|months)\b",
]
BACKUPS = [r"\bbackups?\b", r"\barchiv(e|ed|es)\b"]
BACKUP_TIMEFRAME = [r"\bbackups?\b[^.]*\b(\d+|thirty|sixty|ninety)\s+(days|weeks|months)\b"]
RETENTION = [
    r"\bretain(ed|ing)?\b",
    r"\bkeep(ing)?\b[^.]*\b(record|data|information)\b",
    r"\blegal (obligation|requirement)s?\b",
    r"\blegitimate interests?\b",
]
RETENTION_BASIS = [
    r"\blegal obligation\b",
    r"\b(hmrc|tax|anti-money laundering|aml|accounting)\b",
    r"\bestablish(ment)?, exercise or defen[cs]e of legal claims\b",
    r"\barticle 17\(3\)\b",
]
RETENTION_PERIOD = [r"\b(for|up to|until)\s+(\d+|six|seven|three|two|one)\s+(years?|months?)\b"]
ANONYMISED = [r"\banonymi[sz](ed|e|ation)\b", r"\bpseudonymi[sz](ed|e|ation)\b", r"\baggregated?\b"]
THIRD_PARTIES = [
    r"\bthird[- ]part(y|ies)\b",
    r"\bprocessors?\b",
    r"\bpartners?\b",
    r"\b(notified|informed) (our|the|any)\b",
    r"\barticle 19\b",
]
EXCESSIVE_ID = [
    r"\b(passport|driving licen[cs]e|utility bill|photo id|proof of address)\b",
    r"\bselfie\b",
]
REFUSAL = [
    r"\bunable to (comply|delete|erase|process)\b",
    r"\b(manifestly )?unfounded\b",
    r"\bexcessive\b",
    r"\bwe (cannot|can't|will not|won't) (delete|erase|remove)\b",
]
ICO_RIGHTS = [r"\bico\b", r"\binformation commissioner\b", r"\bsupervisory authority\b", r"\bcomplain\b"]


def audit_reply(text: str) -> list[Finding]:
    """Run every rule against the reply text and return findings, worst first."""
    findings: list[Finding] = []

    confirmed = _search(CONFIRMS_DELETION, text)
    future = _search(FUTURE_ONLY, text)
    if confirmed:
        findings.append(Finding("deletion_confirmed", "ok", "Reply confirms deletion has happened.", confirmed))
    elif future:
        findings.append(
            Finding(
                "deletion_confirmed",
                "warn",
                "Reply only promises future deletion. Ask them to confirm in writing once it is done.",
                future,
            )
        )
    else:
        findings.append(
            Finding(
                "deletion_confirmed",
                "missing",
                "Reply does not clearly confirm that your data was deleted.",
            )
        )

    backups = _search(BACKUPS, text)
    if backups and not _search(BACKUP_TIMEFRAME, text):
        findings.append(
            Finding(
                "backups",
                "warn",
                "Backups are mentioned without a timeframe. Ask when data will be purged from backups.",
                backups,
            )
        )
    elif backups:
        findings.append(Finding("backups", "ok", "Reply gives a timeframe for backups.", backups))
    else:
        findings.append(
            Finding(
                "backups",
                "missing",
                "Reply says nothing about backups. Ask whether copies remain and when they expire.",
            )
        )

    retention = _search(RETENTION, text)
    if retention:
        basis = _search(RETENTION_BASIS, text)
        period = _search(RETENTION_PERIOD, text)
        if basis and period:
            findings.append(Finding("retention", "ok", "Retained data comes with a legal basis and a period.", basis))
        else:
            gaps = [g for g, present in (("legal basis", basis), ("retention period", period)) if not present]
            findings.append(
                Finding(
                    "retention",
                    "warn",
                    f"Some data is being kept, but the reply is missing the {' and '.join(gaps)}.",
                    retention,
                )
            )

    anonymised = _search(ANONYMISED, text)
    if anonymised:
        findings.append(
            Finding(
                "anonymisation",
                "warn",
                "Reply relies on anonymised or aggregated data. Pseudonymised data is still personal data; "
                "ask how re-identification is prevented.",
                anonymised,
            )
        )

    third = _search(THIRD_PARTIES, text)
    if third:
        findings.append(Finding("third_parties", "ok", "Reply addresses third parties or processors.", third))
    else:
        findings.append(
            Finding(
                "third_parties",
                "missing",
                "No mention of third parties or processors. Under Article 19 they should be told about your request.",
            )
        )

    id_request = _search(EXCESSIVE_ID, text)
    if id_request:
        findings.append(
            Finding(
                "identity_check",
                "warn",
                "Company asks for identity documents. They should only ask for what is reasonable and proportionate; "
                "the email linked to your account is often enough.",
                id_request,
            )
        )

    refusal = _search(REFUSAL, text)
    if refusal:
        if _search(ICO_RIGHTS, text):
            findings.append(
                Finding(
                    "refusal",
                    "warn",
                    "Request partly or fully refused; reply mentions your right to complain.",
                    refusal,
                )
            )
        else:
            findings.append(
                Finding(
                    "refusal",
                    "missing",
                    "Request refused without telling you about your right to complain to the ICO (Article 12(4)).",
                    refusal,
                )
            )

    return sorted(findings, key=lambda f: SEVERITY_ORDER[f.severity])


def score(findings: list[Finding]) -> int:  # rounds half up, like JS Math.round
    """0-100 completeness score: ok = full marks, warn = half, missing = none."""
    if not findings:
        return 0
    points = {"ok": 2, "warn": 1, "missing": 0}
    return math.floor(100 * sum(points[f.severity] for f in findings) / (2 * len(findings)) + 0.5)
