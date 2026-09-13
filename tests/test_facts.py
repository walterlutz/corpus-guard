"""The fact check, including the suppressions that keep it usable."""

from __future__ import annotations

from pathlib import Path

import pytest

from corpus_guard.checks import facts
from corpus_guard.corpus import load

CORPUS = Path(__file__).parent / "fixtures" / "corpus"


@pytest.fixture(scope="module")
def corpus():
    return load(CORPUS, candidate=Path(__file__).parent / "fixtures" / "passing.md")


def rules_for(text: str, corpus, allowed=None) -> list[str]:
    return [f.rule for f in facts.check(text, corpus, allowed=allowed)]


def test_number_in_corpus_passes(corpus) -> None:
    assert rules_for("We measured 12000 rows per batch.", corpus) == []


def test_number_absent_from_corpus_is_caught(corpus) -> None:
    assert rules_for("We measured 99999 rows per batch.", corpus) == ["number-not-in-corpus"]


def test_equivalent_form_of_a_corpus_number_passes(corpus) -> None:
    """The corpus records 31 percent; the draft may say it differently."""
    assert rules_for("An improvement of thirty-one percent held.", corpus) == []


@pytest.mark.parametrize("phrase", ["two weeks", "3 days", "16 workers", "50 runs"])
def test_small_bare_integers_are_prose_not_metrics(phrase: str, corpus) -> None:
    """Flagging 'two weeks' is how a guard earns a reputation for noise."""
    assert rules_for(f"It took {phrase} to land.", corpus) == []


def test_currency_is_always_checked_even_when_small(corpus) -> None:
    assert rules_for("The budget was $40 total.", corpus) == ["number-not-in-corpus"]


def test_percentage_is_always_checked_even_when_small(corpus) -> None:
    assert rules_for("It improved by 7%.", corpus) == ["number-not-in-corpus"]


def test_sentence_initial_capital_is_not_a_proper_noun_claim(corpus) -> None:
    """Capitalised-token matching over-fires at sentence starts without this."""
    assert rules_for("Throughput rose. Batches settled.", corpus) == []


def test_proper_noun_in_corpus_passes(corpus) -> None:
    assert rules_for("We cached lookups in PostgreSQL for a batch.", corpus) == []


def test_proper_noun_absent_from_corpus_is_caught(corpus) -> None:
    assert rules_for("We cached lookups in Redis for a batch.", corpus) == [
        "proper-noun-not-in-corpus"
    ]


def test_allow_list_suppresses_a_finding(corpus) -> None:
    assert rules_for("We cached lookups in Redis.", corpus, allowed={"Redis"}) == []


def test_derived_facts_are_rejected_by_design(corpus) -> None:
    """'20+ years' from a start date is legitimate and still rejected.

    v0 requires the derived form to be written down. An inference engine that
    decides which arithmetic is allowed is a different and much larger project.
    """
    assert rules_for("That is 1300 rows more than before.", corpus) == ["number-not-in-corpus"]


def test_a_number_inside_a_date_is_judged_once(corpus) -> None:
    """Without this the year in 2026-01-14 reports as an unsourced number too."""
    assert rules_for("Recorded on 2026-01-14 by the suite.", corpus) == []


def test_findings_are_ordered_by_position(corpus) -> None:
    text = "We saw Redis and then 99999 rows and then Kafka."
    findings = facts.check(text, corpus)
    assert [f.span.start for f in findings] == sorted(f.span.start for f in findings)


def test_span_reports_the_right_line(corpus) -> None:
    text = "line one\nline two\nWe used Redis here.\n"
    findings = facts.check(text, corpus)
    assert findings[0].span.line_of(text) == 3
