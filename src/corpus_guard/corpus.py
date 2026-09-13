"""The corpus: the set of things a draft is allowed to assert.

A directory of text, markdown or JSON. Everything in it is treated as verified.
That is the whole contract, and it puts the burden where it belongs: on
curating sources, not on trusting the tool.

The one rule this module enforces on its own is that generated output must
never be read back in as source. If it were, the guard would start approving
whatever it had previously invented, and every other check here becomes
worthless. That failure is silent and total, so it raises rather than warns.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .normalize import DATE_RE, NUMBER_RE, date_keys, date_match_key, number_keys

TEXT_SUFFIXES = {".txt", ".md", ".markdown", ".json", ".rst"}

# Capitalised tokens that are not proper-noun claims. Kept small on purpose:
# a large hand-tuned list is a heuristic pretending to be a model.
STOPWORDS = {
    "a",
    "an",
    "the",
    "and",
    "but",
    "or",
    "so",
    "if",
    "when",
    "while",
    "that",
    "this",
    "these",
    "those",
    "it",
    "its",
    "we",
    "you",
    "your",
    "my",
    "me",
    "they",
    "their",
    "there",
    "here",
    "what",
    "which",
    "who",
    "how",
    "why",
    "at",
    "in",
    "on",
    "for",
    "from",
    "to",
    "with",
    "by",
    "of",
    "as",
    "is",
    "was",
    "were",
    "are",
    "be",
    "been",
    "do",
    "does",
    "did",
    "have",
    "has",
    "had",
    "will",
    "would",
    "can",
    "could",
    "should",
    "may",
    "might",
    "most",
    "more",
    "many",
    "some",
    "any",
    "all",
    "no",
    "not",
    "now",
    "then",
    "after",
    "before",
    "during",
    "since",
    "until",
    "because",
    "each",
    "every",
    "one",
    "two",
    "three",
    "our",
    "us",
    "i",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
}


class CorpusError(RuntimeError):
    """Raised when the corpus cannot be trusted as a source of truth."""


@dataclass
class Corpus:
    numbers: set[str] = field(default_factory=set)
    dates: set[str] = field(default_factory=set)
    nouns: set[str] = field(default_factory=set)
    files: list[Path] = field(default_factory=list)
    text: str = ""

    def has_number(self, token: str) -> bool:
        keys = number_keys(token)
        return bool(keys and keys & self.numbers)

    def has_date(self, token: str) -> bool:
        """Match on the draft's most specific key only, see normalize.date_match_key."""
        key = date_match_key(token)
        return bool(key and key in self.dates)

    def has_noun(self, token: str) -> bool:
        return token.strip().lower() in self.nouns

    def __len__(self) -> int:
        return len(self.files)


def _flatten_json(value: object, out: list[str]) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            out.append(str(key))
            _flatten_json(item, out)
    elif isinstance(value, list):
        for item in value:
            _flatten_json(item, out)
    elif value is not None:
        out.append(str(value))


def read_source(path: Path) -> str:
    raw = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() != ".json":
        return raw
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return raw
    parts: list[str] = []
    _flatten_json(parsed, parts)
    return "\n".join(parts)


# Proper nouns: a capitalised token, possibly containing digits or punctuation
# that product names use, e.g. PostgreSQL, Terraform, C#, .NET, Java 21.
_PROPER_RE = re.compile(r"\b[A-Z][A-Za-z0-9+#./_-]{1,}\b")


def index_text(text: str, corpus: Corpus) -> None:
    for match in NUMBER_RE.finditer(text):
        corpus.numbers |= number_keys(match.group(0))
    for match in DATE_RE.finditer(text):
        corpus.dates |= date_keys(match.group(0))
    for match in _PROPER_RE.finditer(text):
        token = match.group(0)
        if token.lower() not in STOPWORDS:
            corpus.nouns.add(token.lower())


def load(
    root: str | Path,
    *,
    candidate: str | Path | None = None,
    exclude: list[str] | None = None,
) -> Corpus:
    """Index every source file under `root`.

    `candidate` is the draft being checked. If it lives inside the corpus, the
    guard would be grading the draft against itself and would pass anything.
    That raises.
    """
    root = Path(root)
    if not root.exists():
        raise CorpusError(f"corpus directory does not exist: {root}")
    if not root.is_dir():
        raise CorpusError(f"corpus must be a directory, got a file: {root}")

    resolved_root = root.resolve()
    excluded = [Path(p).resolve() for p in (exclude or [])]

    if candidate is not None:
        candidate_path = Path(candidate).resolve()
        if candidate_path.is_relative_to(resolved_root):
            raise CorpusError(
                f"the draft being checked ({candidate_path}) is inside the corpus "
                f"({resolved_root}). Every claim would verify against itself and the "
                "guard would pass anything. Move the draft outside the corpus."
            )
        excluded.append(candidate_path)

    corpus = Corpus()
    chunks: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        resolved = path.resolve()
        if any(resolved == e or resolved.is_relative_to(e) for e in excluded if e.exists()):
            continue
        text = read_source(path)
        index_text(text, corpus)
        corpus.files.append(path)
        chunks.append(text)

    if not corpus.files:
        raise CorpusError(
            f"no source files found under {root}. Supported suffixes: "
            f"{', '.join(sorted(TEXT_SUFFIXES))}. An empty corpus would make the "
            "guard flag every claim, which reads as the tool being broken."
        )

    corpus.text = "\n".join(chunks)
    return corpus
