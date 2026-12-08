"""Build the static web app into ``_site/``.

Copies ``web/``, the shared letter ``templates/`` and compiles the TOML
registry to ``registry.json``. Used locally and by the Pages workflow.

    python scripts/build_site.py && python -m http.server -d _site 8000
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from erasure.registry import load_registry  # noqa: E402


def build(out: Path = ROOT / "_site") -> Path:
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "web", out, ignore=shutil.ignore_patterns("*.test.mjs"))
    shutil.copytree(ROOT / "templates", out / "templates")
    companies = [c.to_dict() for c in load_registry()]
    (out / "registry.json").write_text(json.dumps(companies, indent=2), encoding="utf-8")
    print(f"Built {out} with {len(companies)} companies")
    return out


if __name__ == "__main__":
    build()
