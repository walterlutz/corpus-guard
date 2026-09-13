"""Core types."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Span:
    """Where in the candidate text a claim appears."""

    start: int
    end: int
    text: str

    def line_of(self, document: str) -> int:
        return document.count("\n", 0, self.start) + 1


@dataclass(frozen=True)
class Finding:
    """One claim that does not trace back to the corpus.

    `evidence` says what the guard looked for and did not find. A finding
    without it is an accusation; with it, the writer can either fix the draft
    or add the missing source, and knows which.
    """

    span: Span
    category: str
    rule: str
    evidence: str

    @property
    def token(self) -> str:
        return self.span.text


@dataclass
class Report:
    findings: list[Finding]
    checked: int = 0
    corpus_files: int = 0

    @property
    def ok(self) -> bool:
        return not self.findings
