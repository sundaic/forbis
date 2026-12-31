"""Legal texts shipped with the app. The version comes from the `Versi:` line."""

import re
from dataclasses import dataclass
from typing import Literal

from app.core.config import BACKEND_DIR, Settings

LEGAL_DIR = BACKEND_DIR / "app" / "legal"
VERSION = re.compile(r"^Versi:\s*([0-9][0-9.]*)", re.MULTILINE)
PLACEHOLDER = re.compile(r"\{\{([A-Z_]+)\}\}")


@dataclass(frozen=True)
class LegalDocument:
    version: str
    content: str


def load(
    settings: Settings,
    name: Literal["terms", "privacy", "agreement"],
    **extra: str,
) -> LegalDocument:
    """Fills `{{NAME}}` from settings; keywords such as AGREEMENT_NUMBER override."""
    text = (LEGAL_DIR / f"{name}.md").read_text(encoding="utf-8")
    found = VERSION.search(text)
    if found is None:
        raise RuntimeError(f"{name}.md tidak punya baris Versi")

    def fill(match: re.Match[str]) -> str:
        key = match.group(1)
        if key in extra:
            return extra[key]
        return str(getattr(settings, key.lower(), match.group(0)))

    return LegalDocument(found.group(1).rstrip("."), PLACEHOLDER.sub(fill, text))


def current_versions(settings: Settings) -> dict[str, str]:
    return {name: load(settings, name).version for name in ("terms", "privacy")}
