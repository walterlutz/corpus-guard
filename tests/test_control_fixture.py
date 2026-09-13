"""The test that must be able to fail.

passing.md is the control. Every claim in it traces to the corpus, so the
guard must stay completely silent. Without this, a suite that only asserts
"the hallucinations were caught" would pass just as happily if the checker
flagged every sentence in the document.

If this fails, the checker got looser. Fix the checker, not the fixture.
"""

from __future__ import annotations

from pathlib import Path

from corpus_guard.checks import facts
from corpus_guard.corpus import load

FIXTURES = Path(__file__).parent / "fixtures"
CONTROL = FIXTURES / "passing.md"
HALLUCINATED = FIXTURES / "hallucinated.md"
CORPUS = FIXTURES / "corpus"

# The control passes against the corpus alone. It deliberately does not lean on
# an allow list: a control propped up by suppressions tests the suppressions.
ALLOWED: set[str] = set()


def _check(path: Path):
    document = path.read_text(encoding="utf-8")
    corpus = load(CORPUS, candidate=path)
    return document, facts.check(document, corpus, allowed=ALLOWED)


def test_control_draft_produces_no_findings() -> None:
    _, findings = _check(CONTROL)
    assert findings == [], "\n".join(f"  {f.rule}: {f.token!r}" for f in findings)


def test_control_draft_actually_makes_claims() -> None:
    """Guard the guard.

    A control that asserted nothing would pass forever while proving nothing,
    so require it to carry real numbers, a real date and real proper nouns.
    """
    document = CONTROL.read_text(encoding="utf-8")
    assert facts.count_claims(document) >= 8
    assert "31 percent" in document
    assert "PostgreSQL" in document


def test_hallucinated_draft_catches_exactly_the_planted_three() -> None:
    _, findings = _check(HALLUCINATED)
    rules = sorted(f.rule for f in findings)
    assert rules == [
        "date-not-in-corpus",
        "number-not-in-corpus",
        "proper-noun-not-in-corpus",
    ], [f"{f.rule}:{f.token}" for f in findings]


def test_the_two_drafts_differ_only_where_intended() -> None:
    """The fixtures are near-identical on purpose.

    A hallucinated fixture that shared little with the control would let a
    sloppy checker pass both tests for the wrong reasons. These differ by
    three claims and almost nothing else.
    """
    control = set(CONTROL.read_text().split())
    bad = set(HALLUCINATED.read_text().split())
    assert len(control & bad) / len(control | bad) > 0.55
