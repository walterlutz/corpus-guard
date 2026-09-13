"""Command line entry point."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from . import corpus as corpus_mod
from . import rules as rules_mod
from .checks import facts
from .model import Report
from .report import context, render


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="corpus-guard",
        description=(
            "Block generated text unless every checkable claim traces back to a source corpus."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    check = subparsers.add_parser("check", help="verify a draft against the corpus")
    check.add_argument("draft", help="the candidate text to check")
    check.add_argument("--corpus", help="directory of source files (overrides the rules file)")
    check.add_argument("--rules", help="path to a rules file, e.g. rules/example-voice.yaml")

    explain = subparsers.add_parser("explain", help="explain one finding by character offset")
    explain.add_argument("draft")
    explain.add_argument("--span", type=int, required=True, help="character offset of the claim")
    explain.add_argument("--corpus")
    explain.add_argument("--rules")
    return parser


def _resolve(args: argparse.Namespace) -> tuple[rules_mod.Rules, str]:
    loaded = rules_mod.load(args.rules) if args.rules else rules_mod.empty()
    corpus_dir = args.corpus or loaded.corpus
    if not corpus_dir:
        raise rules_mod.RulesError(
            "no corpus given. Pass --corpus, or set `corpus:` in the rules file."
        )
    if loaded.path is not None and not Path(corpus_dir).is_absolute():
        candidate = loaded.path.parent / corpus_dir
        if candidate.exists():
            corpus_dir = str(candidate)
    return loaded, corpus_dir


def _analyse(draft_path: str, corpus_dir: str, allow: set[str]):
    document = Path(draft_path).read_text(encoding="utf-8")
    corpus = corpus_mod.load(corpus_dir, candidate=draft_path)
    findings = facts.check(document, corpus, allowed=allow)
    report = Report(
        findings=findings,
        checked=facts.count_claims(document),
        corpus_files=len(corpus.files),
    )
    return document, report


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        loaded, corpus_dir = _resolve(args)
        document, report = _analyse(args.draft, corpus_dir, loaded.allow)
    except (rules_mod.RulesError, corpus_mod.CorpusError) as exc:
        print(f"corpus-guard: {exc}", file=sys.stderr)
        return 2
    except FileNotFoundError as exc:
        print(f"corpus-guard: no such file: {exc.filename}", file=sys.stderr)
        return 2

    if args.command == "explain":
        matches = [f for f in report.findings if f.span.start <= args.span < f.span.end]
        if not matches:
            print(f"No finding covers offset {args.span}.")
            return 0
        for finding in matches:
            print(f"{finding.token!r}  [{finding.category}/{finding.rule}]")
            print(f"  line {finding.span.line_of(document)}")
            print(f"  why:  {finding.evidence}")
            print(f"  at:   {context(document, finding)}")
        return 1

    print(render(report, document, args.draft))
    if loaded.not_yet_implemented:
        print()
        print(
            "Note: the rules file defines "
            + ", ".join(loaded.not_yet_implemented)
            + ", which v0 parses but does not enforce."
        )
    return 0 if report.ok else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
