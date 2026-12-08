"""Generate data subject request letters from the shared templates in ``templates/``."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from .deadlines import response_deadline

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"
REQUEST_TYPES = ("erasure", "access")


def render_letter(
    request_type: str,
    company: str,
    full_name: str,
    email: str,
    extra_identifiers: list[str] | None = None,
    sent_on: date | None = None,
    template_dir: Path = TEMPLATE_DIR,
) -> str:
    """Return the letter text for ``request_type`` ("erasure" or "access")."""
    if request_type not in REQUEST_TYPES:
        raise ValueError(f"request_type must be one of {REQUEST_TYPES}, got {request_type!r}")
    if not full_name.strip() or not email.strip():
        raise ValueError("full_name and email are required")

    sent_on = sent_on or date.today()
    extras = "".join(f"- {item}\n" for item in (extra_identifiers or []) if item.strip())
    template = (template_dir / f"{request_type}.txt").read_text(encoding="utf-8")
    return template.format(
        company=company,
        full_name=full_name.strip(),
        email=email.strip(),
        extra_identifiers=extras,
        deadline=response_deadline(sent_on).strftime("%d %B %Y"),
        date=sent_on.strftime("%d %B %Y"),
    )
