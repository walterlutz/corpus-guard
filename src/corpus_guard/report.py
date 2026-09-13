"""Rendering.

Each finding shows the offending span, the line it is on, and the reason. The
reason names what was searched for, so the writer can tell a fabricated claim
from a gap in the corpus without rerunning anything.
"""

from __future__ import annotations

from .model import Finding, Report

_WIDTH = 46


def context(document: str, finding: Finding) -> str:
    lo = max(0, finding.span.start - _WIDTH)
    hi = min(len(document), finding.span.end + _WIDTH)
    prefix = "..." if lo > 0 else ""
    suffix = "..." if hi < len(document) else ""
    return prefix + document[lo:hi].replace("\n", " ").strip() + suffix


def render(report: Report, document: str, source: str) -> str:
    lines = [f"corpus-guard check {source}", ""]

    if report.ok:
        lines.append(
            f"PASS. {report.checked} checkable claim(s) all trace to "
            f"{report.corpus_files} corpus file(s)."
        )
        lines.append("")
        lines.append(
            "Only the `fact` category ran. Voice, tone and typography checks are not "
            "implemented, so this is not a statement about the writing."
        )
        return "\n".join(lines)

    noun = "finding" if len(report.findings) == 1 else "findings"
    lines.append(f"FAIL. {len(report.findings)} {noun}.")
    lines.append("")

    for finding in report.findings:
        line_no = finding.span.line_of(document)
        lines.append(f"  line {line_no}  [{finding.category}/{finding.rule}]  {finding.token!r}")
        lines.append(f"    why:  {finding.evidence}")
        lines.append(f"    at:   {context(document, finding)}")
        lines.append("")

    lines.append(
        f"{report.checked} checkable claim(s) examined against "
        f"{report.corpus_files} corpus file(s)."
    )
    return "\n".join(lines)
