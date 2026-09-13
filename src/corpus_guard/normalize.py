"""Number, percentage and date normalisation.

This is the load-bearing module. "31%", "31 percent", "thirty-one percent" and
"0.31" are one fact, and a guard that compares strings will approve a draft
that says 31% while the corpus says "thirty-one percent", or block one that
says "1,200" while the corpus says "1200". Either failure destroys trust in the
tool, in opposite directions.

Everything here returns a set of equivalent keys rather than a single string.
A token matches the corpus when the two key sets intersect.
"""

from __future__ import annotations

import re

__all__ = [
    "number_keys",
    "date_keys",
    "date_match_key",
    "NUMBER_RE",
    "DATE_RE",
    "spelled_to_int",
]

# Digit-led quantities: $1,200  31%  4.5k  2.3M  1200
NUMBER_RE = re.compile(
    r"\$?\d[\d,]*(?:\.\d+)?\s*(?:%|percent\b|pct\b|[kKmMbB]\b)?",
    re.IGNORECASE,
)

# Spelled-out quantities, optionally followed by percent.
_ONES = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
}
_TENS = {
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}
_SCALES = {"hundred": 100, "thousand": 1_000, "million": 1_000_000, "billion": 1_000_000_000}

_WORD_NUM_RE = re.compile(
    r"\b(?:"
    + "|".join(sorted(list(_ONES) + list(_TENS) + list(_SCALES), key=len, reverse=True))
    + r")(?:[\s-]+(?:"
    + "|".join(sorted(list(_ONES) + list(_TENS) + list(_SCALES), key=len, reverse=True))
    + r"))*"
    r"(?:\s+(?:percent|per\s+cent))?\b",
    re.IGNORECASE,
)

_MONTHS = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}

DATE_RE = re.compile(
    r"\b(?:"
    r"\d{4}-\d{2}-\d{2}"
    r"|\d{1,2}/\d{1,2}/\d{2,4}"
    r"|(?:" + "|".join(sorted(_MONTHS, key=len, reverse=True)) + r")\.?\s+\d{4}"
    r"|(?:" + "|".join(sorted(_MONTHS, key=len, reverse=True)) + r")\.?\s+\d{1,2},?\s+\d{4}"
    r")\b",
    re.IGNORECASE,
)


def spelled_to_int(phrase: str) -> int | None:
    """Parse 'thirty-one' or 'two thousand' into an integer, or None."""
    words = re.split(r"[\s-]+", phrase.strip().lower())
    words = [w for w in words if w and w not in {"and"}]
    if not words:
        return None

    total = 0
    current = 0
    seen = False
    for word in words:
        if word in _ONES:
            current += _ONES[word]
            seen = True
        elif word in _TENS:
            current += _TENS[word]
            seen = True
        elif word in _SCALES:
            scale = _SCALES[word]
            if scale == 100:
                current = (current or 1) * 100
            else:
                total += (current or 1) * scale
                current = 0
            seen = True
        else:
            return None
    return total + current if seen else None


def _fmt(value: float) -> str:
    """Render a number canonically: 31 not 31.0, 4.5 stays 4.5."""
    if value == int(value):
        return str(int(value))
    return f"{value:g}"


def number_keys(token: str) -> set[str]:
    """Every canonical form this quantity could be written as.

    A percentage also yields its ratio form, so a corpus recording 0.31 matches
    a draft claiming 31%. That direction is deliberate and is a documented
    limitation: it can let "0.31 seconds" satisfy a claim of "31%". Permitting
    a true claim to pass matters more here than catching every coincidence,
    because a guard that blocks good text gets switched off.
    """
    raw = token.strip().lower()
    if not raw:
        return set()

    is_percent = False
    text = raw

    # Spelled-out forms: "thirty-one percent", "two thousand".
    word_match = _WORD_NUM_RE.fullmatch(text)
    if word_match:
        body = re.sub(r"\s*(?:percent|per\s+cent)\s*$", "", text).strip()
        if body != text:
            is_percent = True
        value = spelled_to_int(body)
        if value is None:
            return set()
        return _keys_from_value(float(value), is_percent)

    text = text.replace(",", "").replace("$", "").strip()
    if re.search(r"(?:%|percent|per cent|pct)\s*$", text):
        is_percent = True
        text = re.sub(r"\s*(?:%|percent|per cent|pct)\s*$", "", text)

    multiplier = 1.0
    suffix_match = re.search(r"([kmb])\s*$", text)
    if suffix_match:
        multiplier = {"k": 1e3, "m": 1e6, "b": 1e9}[suffix_match.group(1)]
        text = text[: suffix_match.start()].strip()

    try:
        value = float(text) * multiplier
    except ValueError:
        return set()

    return _keys_from_value(value, is_percent)


def _keys_from_value(value: float, is_percent: bool) -> set[str]:
    if is_percent:
        keys = {f"{_fmt(value)}%"}
        # Ratio equivalence: 31% and 0.31 are the same fact.
        keys.add(f"ratio:{_fmt(value / 100)}")
        return keys

    keys = {_fmt(value)}
    # A bare decimal below 1 may be the ratio form of a percentage.
    if 0 < value < 1:
        keys.add(f"ratio:{_fmt(value)}")
    return keys


def date_keys(token: str) -> set[str]:
    """Canonical forms of a date: ISO, year-month, and bare year."""
    raw = token.strip().lower().replace(".", "").replace(",", "")
    if not raw:
        return set()

    iso = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", raw)
    if iso:
        year, month, day = (int(g) for g in iso.groups())
        return {f"{year:04d}-{month:02d}-{day:02d}", f"{year:04d}-{month:02d}", str(year)}

    slash = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", raw)
    if slash:
        month, day, year = (int(g) for g in slash.groups())
        if year < 100:
            year += 2000 if year < 50 else 1900
        return {f"{year:04d}-{month:02d}-{day:02d}", f"{year:04d}-{month:02d}", str(year)}

    named_day = re.fullmatch(r"([a-z]+)\s+(\d{1,2})\s+(\d{4})", raw)
    if named_day and named_day.group(1) in _MONTHS:
        month = _MONTHS[named_day.group(1)]
        day, year = int(named_day.group(2)), int(named_day.group(3))
        return {f"{year:04d}-{month:02d}-{day:02d}", f"{year:04d}-{month:02d}", str(year)}

    named = re.fullmatch(r"([a-z]+)\s+(\d{4})", raw)
    if named and named.group(1) in _MONTHS:
        month, year = _MONTHS[named.group(1)], int(named.group(2))
        return {f"{year:04d}-{month:02d}", str(year)}

    return set()


def date_match_key(token: str) -> str | None:
    """The single most specific key for a date, used when matching a draft.

    Indexing and matching are deliberately asymmetric. The corpus indexes every
    precision of a date, so "2026-01-14" contributes 2026-01-14, 2026-01 and
    2026. A draft is matched on its most specific key only.

    Without the asymmetry, any corpus mentioning a 2026 date would verify any
    other 2026 date, and a fabricated "2026-03-02" would pass because the
    corpus happened to mention January. That is a silent false negative in the
    exact category the tool exists to catch, so it is covered by a test.

    The asymmetry still lets a less specific claim stand on a more specific
    source: a draft saying "January 2026" matches a corpus recording
    "2026-01-14", which is correct, because the source does support the claim.
    """
    keys = date_keys(token)
    if not keys:
        return None
    # Longer keys are more specific: YYYY-MM-DD > YYYY-MM > YYYY.
    return max(keys, key=len)
