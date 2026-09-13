"""CLI behaviour and the exit-code contract."""

from __future__ import annotations

from pathlib import Path

import pytest

from corpus_guard.cli import main

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"
RULES = str(ROOT / "rules" / "example-voice.yaml")
CORPUS = str(FIXTURES / "corpus")
CONTROL = str(FIXTURES / "passing.md")
BAD = str(FIXTURES / "hallucinated.md")


def test_control_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["check", CONTROL, "--rules", RULES]) == 0
    assert "PASS" in capsys.readouterr().out


def test_pass_output_refuses_to_vouch_for_the_writing(capsys: pytest.CaptureFixture[str]) -> None:
    main(["check", CONTROL, "--rules", RULES])
    assert "not a statement about the writing" in capsys.readouterr().out


def test_hallucinated_exits_one_and_names_the_line(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["check", BAD, "--rules", RULES]) == 1
    out = capsys.readouterr().out
    assert "FAIL. 3 findings." in out
    assert "line 7" in out and "line 8" in out and "line 10" in out


def test_corpus_flag_overrides_the_rules_file(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["check", CONTROL, "--corpus", CORPUS]) == 0
    assert "PASS" in capsys.readouterr().out


def test_missing_corpus_exits_two(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["check", CONTROL, "--corpus", "/nonexistent/corpus"]) == 2
    assert "does not exist" in capsys.readouterr().err


def test_no_corpus_configured_exits_two(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["check", CONTROL]) == 2
    assert "no corpus given" in capsys.readouterr().err


def test_missing_draft_exits_two(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["check", str(FIXTURES / "nope.md"), "--corpus", CORPUS]) == 2
    assert "no such file" in capsys.readouterr().err


def test_unimplemented_rule_sections_are_declared(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A rules file asking for tone checks must not silently get none."""
    rules = tmp_path / "voice.yaml"
    rules.write_text(f"corpus: {CORPUS}\ntone:\n  banned_phrases: [best-in-class]\n")
    main(["check", CONTROL, "--rules", str(rules)])
    assert "v0 parses but does not enforce" in capsys.readouterr().out


def test_explain_reports_the_finding_at_an_offset(capsys: pytest.CaptureFixture[str]) -> None:
    document = Path(BAD).read_text()
    offset = document.index("Redis")
    assert main(["explain", BAD, "--span", str(offset), "--rules", RULES]) == 1
    out = capsys.readouterr().out
    assert "Redis" in out and "proper-noun-not-in-corpus" in out


def test_explain_on_a_clean_offset_says_so(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["explain", BAD, "--span", "0", "--rules", RULES]) == 0
    assert "No finding covers offset 0." in capsys.readouterr().out
