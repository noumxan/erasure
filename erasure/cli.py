"""Command-line interface: ``erasure <command>``."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from . import __version__
from .audit import audit_reply, score
from .deadlines import status_label
from .letters import REQUEST_TYPES, render_letter
from .registry import find, load_registry
from .tracker import STATUSES, Tracker

ICONS = {"ok": "✅", "warn": "⚠️ ", "missing": "❌"}


def _pick_company(query: str):
    matches = find(load_registry(), query)
    if not matches:
        sys.exit(f"No company matches '{query}'. Try `erasure list`, or add one to registry/companies/.")
    if len(matches) > 1:
        names = ", ".join(f"{c.name} ({c.id})" for c in matches)
        sys.exit(f"'{query}' matches several companies: {names}. Use the id.")
    return matches[0]


def cmd_list(args: argparse.Namespace) -> None:
    companies = load_registry()
    if args.search:
        companies = find(companies, args.search)
    if args.json:
        print(json.dumps([c.to_dict() for c in companies], indent=2))
        return
    for c in companies:
        contact = c.contact_email or c.request_form_url or c.privacy_url
        flag = "" if c.verified else "  (unverified)"
        print(f"{c.id:<14} {c.name:<22} {contact}{flag}")


def cmd_request(args: argparse.Namespace) -> None:
    company = _pick_company(args.company)
    letter = render_letter(args.type, company.name, args.name, args.email, args.identifier)
    if args.output:
        Path(args.output).write_text(letter, encoding="utf-8")
        print(f"Letter written to {args.output}")
    else:
        print(letter)
    where = company.contact_email or company.request_form_url or company.privacy_url
    print(f"\nSend it to: {where}", file=sys.stderr)
    if args.track:
        with Tracker() as tracker:
            rid = tracker.add(company.id, company.name, args.type)
        print(f"Tracking as request #{rid}. Check progress with `erasure status`.", file=sys.stderr)


def cmd_track(args: argparse.Namespace) -> None:
    company = _pick_company(args.company)
    sent_on = date.fromisoformat(args.sent_on) if args.sent_on else None
    with Tracker() as tracker:
        rid = tracker.add(company.id, company.name, args.type, sent_on, args.notes or "")
    print(f"Tracking {args.type} request to {company.name} as #{rid}.")


def cmd_update(args: argparse.Namespace) -> None:
    with Tracker() as tracker:
        tracker.update_status(args.id, args.status)
    print(f"Request #{args.id} marked as {args.status}.")


def cmd_status(args: argparse.Namespace) -> None:
    with Tracker() as tracker:
        requests = tracker.all()
    if not args.all:
        requests = [r for r in requests if r.is_open]
    if not requests:
        print("No open requests. Start one with `erasure request <company> --track`.")
        return
    print(f"{'#':<4} {'Company':<22} {'Type':<8} {'Sent':<11} {'Deadline':<11} Status")
    for r in requests:
        label = status_label(r.deadline) if r.is_open else r.status
        print(
            f"{r.id:<4} {r.company_name:<22} {r.request_type:<8} {r.sent_on.isoformat():<11} "
            f"{r.deadline.isoformat():<11} {label}"
        )


def cmd_audit(args: argparse.Namespace) -> None:
    text = Path(args.reply).read_text(encoding="utf-8") if args.reply != "-" else sys.stdin.read()
    findings = audit_reply(text)
    if args.json:
        print(json.dumps({"score": score(findings), "findings": [f.__dict__ for f in findings]}, indent=2))
        return
    print(f"Reply completeness: {score(findings)}/100\n")
    for f in findings:
        print(f"{ICONS[f.severity]} {f.message}")
        if f.evidence:
            print(f'     ↳ "{f.evidence}"')


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="erasure",
        description="Exercise your GDPR rights: find companies, send requests, track deadlines, audit replies.",
    )
    parser.add_argument("--version", action="version", version=f"erasure {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("list", help="list companies in the registry")
    p.add_argument("search", nargs="?", help="filter by name or id")
    p.add_argument("--json", action="store_true", help="output JSON")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("request", help="generate a request letter")
    p.add_argument("company", help="company id or name")
    p.add_argument("--type", choices=REQUEST_TYPES, default="erasure")
    p.add_argument("--name", required=True, help="your full name")
    p.add_argument("--email", required=True, help="email linked to your account")
    p.add_argument(
        "--identifier", action="append", default=[], help="extra identifier, e.g. 'Username: @me' (repeatable)"
    )
    p.add_argument("-o", "--output", help="write the letter to a file")
    p.add_argument("--track", action="store_true", help="also start tracking the deadline")
    p.set_defaults(func=cmd_request)

    p = sub.add_parser("track", help="track a request you already sent")
    p.add_argument("company")
    p.add_argument("--type", choices=REQUEST_TYPES, default="erasure")
    p.add_argument("--sent-on", help="date sent, YYYY-MM-DD (default: today)")
    p.add_argument("--notes")
    p.set_defaults(func=cmd_track)

    p = sub.add_parser("update", help="update a tracked request's status")
    p.add_argument("id", type=int)
    p.add_argument("status", choices=STATUSES)
    p.set_defaults(func=cmd_update)

    p = sub.add_parser("status", help="show tracked requests and deadlines")
    p.add_argument("--all", action="store_true", help="include closed requests")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("audit", help="audit a company's reply to your request")
    p.add_argument("reply", help="path to a text file with the reply, or - for stdin")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_audit)

    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
