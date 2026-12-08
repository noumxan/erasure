"""Company registry: one TOML file per organisation in ``registry/companies``."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_REGISTRY = Path(__file__).resolve().parent.parent / "registry" / "companies"

REQUIRED_FIELDS = ("id", "name", "privacy_url")
ALLOWED_CHANNELS = {"email", "web_form", "in_app", "post"}


class RegistryError(ValueError):
    """Raised when a registry entry is missing fields or malformed."""


@dataclass(frozen=True)
class Company:
    id: str
    name: str
    privacy_url: str
    country: str = ""
    category: str = ""
    contact_email: str = ""
    request_form_url: str = ""
    channels: tuple[str, ...] = ()
    notes: str = ""
    verified: bool = False
    aliases: tuple[str, ...] = field(default_factory=tuple)

    def matches(self, query: str) -> bool:
        q = query.lower().strip()
        haystack = [self.id, self.name.lower(), *[a.lower() for a in self.aliases]]
        return any(q in h for h in haystack)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "privacy_url": self.privacy_url,
            "country": self.country,
            "category": self.category,
            "contact_email": self.contact_email,
            "request_form_url": self.request_form_url,
            "channels": list(self.channels),
            "notes": self.notes,
            "verified": self.verified,
            "aliases": list(self.aliases),
        }


def parse_company(data: dict, source: str = "<data>") -> Company:
    missing = [f for f in REQUIRED_FIELDS if not data.get(f)]
    if missing:
        raise RegistryError(f"{source}: missing required field(s): {', '.join(missing)}")
    if not str(data["privacy_url"]).startswith("https://"):
        raise RegistryError(f"{source}: privacy_url must start with https://")
    channels = tuple(data.get("channels", ()))
    unknown = set(channels) - ALLOWED_CHANNELS
    if unknown:
        raise RegistryError(f"{source}: unknown channel(s): {', '.join(sorted(unknown))}")
    return Company(
        id=data["id"],
        name=data["name"],
        privacy_url=data["privacy_url"],
        country=data.get("country", ""),
        category=data.get("category", ""),
        contact_email=data.get("contact_email", ""),
        request_form_url=data.get("request_form_url", ""),
        channels=channels,
        notes=data.get("notes", ""),
        verified=bool(data.get("verified", False)),
        aliases=tuple(data.get("aliases", ())),
    )


def load_registry(directory: Path | str = DEFAULT_REGISTRY) -> list[Company]:
    """Load and validate every ``*.toml`` entry, sorted by name."""
    directory = Path(directory)
    companies: list[Company] = []
    seen: set[str] = set()
    for path in sorted(directory.glob("*.toml")):
        with path.open("rb") as fh:
            company = parse_company(tomllib.load(fh), source=path.name)
        if company.id != path.stem:
            raise RegistryError(f"{path.name}: id '{company.id}' must match the file name")
        if company.id in seen:
            raise RegistryError(f"{path.name}: duplicate id '{company.id}'")
        seen.add(company.id)
        companies.append(company)
    return sorted(companies, key=lambda c: c.name.lower())


def find(companies: list[Company], query: str) -> list[Company]:
    exact = [c for c in companies if c.id == query.lower()]
    return exact or [c for c in companies if c.matches(query)]
