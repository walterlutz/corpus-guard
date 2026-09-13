"""The fact check: every checkable claim must trace to the corpus.

Three kinds of claim are checked, and they are checked differently because
they fail differently.

  numbers   A fabricated metric is the failure mode that matters most, so
            numbers are held strictly to the corpus.
  dates     Same, with their own normalisation.
  nouns     Proper-noun detection without an NLP dependency is a heuristic and
            is documented as one. The suppressions below exist to keep its
            false-positive rate survivable.

Derived facts are deliberately not supported. "20+ years" computed from a 2003
start date is a legitimate claim that does not appear in the corpus, and it is
rejected. Requiring the derived form to be written down is honest and simple;
an inference engine that decides which arithmetic is allowed is neither.
"""

from __future__ import annotations

import re

from ..corpus import STOPWORDS, Corpus
from ..model import Finding, Span
from ..normalize import DATE_RE, NUMBER_RE

CATEGORY = "fact"

_PROPER_RE = re.compile(r"\b[A-Z][A-Za-z0-9+#./_-]{1,}\b")

# Below this, a bare integer is ordinary prose ("two weeks", "3 days") rather
# than a metric. Percentages and currency are always checked regardless.
BARE_INTEGER_FLOOR = 100

# Characters after which a capitalised word is structural, not a claim.
# Sentence punctuation plus the markdown markers that open a line.
SENTENCE_BOUNDARY = ".!?:\n#-*>|"


def _span(text: str, start: int, end: int) -> Span:
    return Span(start=start, end=end, text=text[start:end].strip())


def _is_small_bare_integer(token: str) -> bool:
    raw = token.strip()
    if raw.startswith("$") or "%" in raw or re.search(r"percent|pct", raw, re.I):
        return False
    bare = raw.replace(",", "").rstrip("kKmMbB").strip()
    try:
        return float(bare) < BARE_INTEGER_FLOOR
    except ValueError:
        return False


def check(text: str, corpus: Corpus, allowed: set[str] | None = None) -> list[Finding]:
    allowed_lower = {a.strip().lower() for a in (allowed or set())}
    findings: list[Finding] = []

    date_ranges: list[tuple[int, int]] = []
    for match in DATE_RE.finditer(text):
        date_ranges.append((match.start(), match.end()))
        token = match.group(0)
        if corpus.has_date(token) or token.strip().lower() in allowed_lower:
            continue
        findings.append(
            Finding(
                span=_span(text, match.start(), match.end()),
                category=CATEGORY,
                rule="date-not-in-corpus",
                evidence=(
                    f"No source states {token!r}. Checked {len(corpus.files)} corpus "
                    f"file(s) for any equivalent form."
                ),
            )
        )

    for match in NUMBER_RE.finditer(text):
        # A number inside a date was already judged as a date.
        if any(start <= match.start() < end for start, end in date_ranges):
            continue
        token = match.group(0).strip()
        if not token or _is_small_bare_integer(token):
            continue
        if corpus.has_number(token) or token.lower() in allowed_lower:
            continue
        findings.append(
            Finding(
                span=_span(text, match.start(), match.end()),
                category=CATEGORY,
                rule="number-not-in-corpus",
                evidence=(
                    f"No source states {token!r}. Equivalent forms were tried "
                    "(commas, $, k/M/B, percent, ratio). Never invent a metric: "
                    "either cite it in the corpus or remove it."
                ),
            )
        )

    for match in _PROPER_RE.finditer(text):
        token = match.group(0)
        lowered = token.lower()
        if lowered in STOPWORDS or lowered in allowed_lower:
            continue
        if len(token) <= 2 and token.isupper():
            continue
        if corpus.has_noun(token):
            continue
        if any(start <= match.start() < end for start, end in date_ranges):
            continue
        # A capitalised ordinary word at the start of a sentence is not a claim.
        # Markdown structure counts as a boundary too: "# Release 3.5.0" and
        # "- Replaced the decoder" open a new line, not a proper-noun claim.
        # Without this, every heading and bullet in a document over-fires.
        preceding = text[: match.start()].rstrip(" \t")
        if not preceding or preceding[-1] in SENTENCE_BOUNDARY:
            continue
        findings.append(
            Finding(
                span=_span(text, match.start(), match.end()),
                category=CATEGORY,
                rule="proper-noun-not-in-corpus",
                evidence=(
                    f"{token!r} does not appear in the corpus. Proper-noun detection is "
                    "heuristic: if this is a false positive, add the name to the corpus "
                    "or to `allow` in the rules file."
                ),
            )
        )

    findings.sort(key=lambda f: f.span.start)
    return findings


def count_claims(text: str) -> int:
    """How many checkable claims the draft makes, for the report's denominator."""
    return (
        len(DATE_RE.findall(text))
        + len([m for m in NUMBER_RE.finditer(text) if not _is_small_bare_integer(m.group(0))])
        + len(_PROPER_RE.findall(text))
    )
