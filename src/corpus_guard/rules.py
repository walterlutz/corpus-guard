"""The rules file, which belongs to the user rather than to this tool.

The point of loading standards from a file the writer owns is that the guard
has no opinions of its own to argue with. When it blocks a draft it is quoting
the writer's own rules back at them, and the fix is either to change the draft
or to change the rules, both of which are the writer's call.

In v0 the file carries the corpus location and an allow list. The voice, tone
and typography sections are parsed and ignored, so a rules file written today
keeps working when those checks ship.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


class RulesError(ValueError):
    pass


@dataclass
class Rules:
    corpus: str | None = None
    allow: set[str] = field(default_factory=set)
    ignored_sections: list[str] = field(default_factory=list)
    path: Path | None = None

    @property
    def not_yet_implemented(self) -> list[str]:
        return sorted(self.ignored_sections)


# Sections that belong to check categories not shipped in v0.
_FUTURE_SECTIONS = {"voice", "tone", "typography", "banned_phrases", "banned_patterns"}


def load(path: str | Path) -> Rules:
    path = Path(path)
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise RulesError(f"no such rules file: {path}") from None
    except yaml.YAMLError as exc:
        raise RulesError(f"{path} is not valid YAML: {exc}") from None

    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise RulesError(f"{path}: expected a mapping at the top level")

    allow_raw = raw.get("allow") or []
    if not isinstance(allow_raw, list):
        raise RulesError(f"{path}: `allow` must be a list")

    corpus = raw.get("corpus")
    if corpus is not None and not isinstance(corpus, str):
        raise RulesError(f"{path}: `corpus` must be a string path")

    return Rules(
        corpus=corpus,
        allow={str(item).strip() for item in allow_raw if str(item).strip()},
        ignored_sections=[key for key in raw if key in _FUTURE_SECTIONS],
        path=path,
    )


def empty() -> Rules:
    return Rules()
