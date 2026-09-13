"""Corpus loading, and the guard against grading a draft against itself."""

from __future__ import annotations

from pathlib import Path

import pytest

from corpus_guard.corpus import CorpusError, load

FIXTURES = Path(__file__).parent / "fixtures"
CORPUS = FIXTURES / "corpus"


def test_loads_every_supported_suffix() -> None:
    corpus = load(CORPUS, candidate=FIXTURES / "passing.md")
    names = {p.name for p in corpus.files}
    assert names == {"commits.md", "benchmarks.json", "changelog.md"}


def test_json_values_are_indexed_not_just_keys() -> None:
    corpus = load(CORPUS, candidate=FIXTURES / "passing.md")
    assert corpus.has_number("12000")
    assert corpus.has_number("2.9")


def test_draft_inside_the_corpus_is_refused(tmp_path: Path) -> None:
    """The failure that makes every other check worthless.

    If generated output is read back as a source, the guard approves whatever
    it previously invented. It raises rather than warning, because the failure
    is silent and total.
    """
    corpus_dir = tmp_path / "sources"
    corpus_dir.mkdir()
    (corpus_dir / "a.md").write_text("The value is 4.2 seconds.")
    draft = corpus_dir / "draft.md"
    draft.write_text("The value is 9.9 seconds.")

    with pytest.raises(CorpusError, match="inside the corpus"):
        load(corpus_dir, candidate=draft)


def test_empty_corpus_raises_rather_than_flagging_everything(tmp_path: Path) -> None:
    (tmp_path / "notes.bin").write_bytes(b"\x00")
    with pytest.raises(CorpusError, match="no source files"):
        load(tmp_path)


def test_missing_corpus_directory_raises(tmp_path: Path) -> None:
    with pytest.raises(CorpusError, match="does not exist"):
        load(tmp_path / "nope")


def test_file_instead_of_directory_raises(tmp_path: Path) -> None:
    target = tmp_path / "a.md"
    target.write_text("x")
    with pytest.raises(CorpusError, match="must be a directory"):
        load(target)
