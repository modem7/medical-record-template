"""Ready-made sentences for the "how_i_work" section, read from options.yaml."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

OPTIONS_FILE = Path(__file__).parent / "options.yaml"


@lru_cache(maxsize=1)
def _read() -> tuple[tuple[str, str], ...]:
    raw = yaml.safe_load(OPTIONS_FILE.read_text(encoding="utf-8")) or {}
    pairs: list[tuple[str, str]] = []
    seen: set[str] = set()
    for group in raw.get("groups") or []:
        for choice in group.get("choices") or []:
            key, text = str(choice.get("id") or ""), str(choice.get("text") or "")
            if not key or not text.strip():
                raise ValueError(f"{OPTIONS_FILE.name}: every choice needs an id and a sentence")
            if key in seen:
                raise ValueError(f"{OPTIONS_FILE.name}: duplicate choice id {key!r}")
            seen.add(key)
            pairs.append((key, text))
    return tuple(pairs)


def load_options() -> dict[str, str]:
    """Choice id to sentence, in file order. Each call returns a new dict."""
    return dict(_read())
