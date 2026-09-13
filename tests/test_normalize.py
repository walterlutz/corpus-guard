"""normalize.py is the load-bearing module, so it gets the most tests."""

from __future__ import annotations

import pytest

from corpus_guard.normalize import date_keys, date_match_key, number_keys, spelled_to_int


@pytest.mark.parametrize(
    "equivalent",
    [
        ["31%", "31 percent", "thirty-one percent", "0.31"],
        ["1,200", "1200", "1.2k"],
        ["$2,500,000", "2.5M", "2500000"],
        ["4.2", "4.2"],
        ["50", "50"],
    ],
)
def test_equivalent_forms_share_a_key(equivalent: list[str]) -> None:
    keysets = [number_keys(token) for token in equivalent]
    assert all(keysets), f"a form produced no keys: {equivalent}"
    assert set.intersection(*keysets), f"no shared key across {equivalent}"


@pytest.mark.parametrize(
    ("a", "b"),
    [("31%", "45%"), ("1200", "1300"), ("2.5M", "2.5k"), ("31%", "31000")],
)
def test_different_quantities_do_not_share_a_key(a: str, b: str) -> None:
    assert not (number_keys(a) & number_keys(b))


@pytest.mark.parametrize(
    ("phrase", "expected"),
    [
        ("thirty-one", 31),
        ("two thousand", 2000),
        ("one hundred", 100),
        ("nineteen", 19),
        ("two million", 2_000_000),
        ("not a number", None),
    ],
)
def test_spelled_to_int(phrase: str, expected: int | None) -> None:
    assert spelled_to_int(phrase) == expected


def test_garbage_yields_no_keys() -> None:
    assert number_keys("") == set()
    assert number_keys("abc") == set()
    assert date_keys("") == set()


@pytest.mark.parametrize(
    ("token", "expected_subset"),
    [
        ("2026-01-14", {"2026-01-14", "2026-01", "2026"}),
        ("January 2026", {"2026-01", "2026"}),
        ("Jan 14, 2026", {"2026-01-14", "2026-01", "2026"}),
        ("1/14/2026", {"2026-01-14", "2026-01", "2026"}),
    ],
)
def test_date_keys_cover_every_precision(token: str, expected_subset: set[str]) -> None:
    assert date_keys(token) == expected_subset


@pytest.mark.parametrize(
    ("token", "expected"),
    [("2026-01-14", "2026-01-14"), ("January 2026", "2026-01"), ("nonsense", None)],
)
def test_date_match_key_is_the_most_specific(token: str, expected: str | None) -> None:
    assert date_match_key(token) == expected


def test_indexing_and_matching_are_asymmetric() -> None:
    """The regression this asymmetry exists to prevent.

    A corpus mentioning any January 2026 date must not verify a fabricated
    March 2026 date, which is what happens if matching uses the whole key set.
    """
    indexed = date_keys("2026-01-14")
    assert "2026" in indexed  # the year is indexed
    assert date_match_key("2026-03-02") not in indexed  # but does not match on it
    assert date_match_key("January 2026") in indexed  # a month claim still matches
