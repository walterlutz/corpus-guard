# corpus-guard

Generated text is blocked unless every checkable claim traces back to a source
corpus.

## The inversion worth leading with

The ordinary use is obvious: check a draft against its sources. The idea that
makes this more than a spell checker is what it does to a second model's
suggestions.

> A reviewer model can suggest a sharper claim. It cannot talk the pipeline
> into an unverifiable one. Every suggestion is re-run through the guard before
> it is applied.

That inverts the usual trust relationship with model output. A reviewer is
normally trusted more than the thing it reviews, because it came later and saw
more. Here it is trusted less: its output is input, and input is guilty until
traced. The reviewer can make the draft better, and it structurally cannot make
the draft less true.

It generalises well past the case it was built for: retrieval answers that must
cite, release notes that must trace to commits, incident summaries that must
trace to logs, and any pipeline where a second model edits a first model's work.

**That loop is design intent, not v0.** v0 gives you the guard the loop would
call. See "Not in v0" below, and `RATIONALE.md` for why it is staged that way.

## What it refuses to do

**It does not judge whether a claim is true.** It judges whether a claim is
traceable to the corpus you gave it. A corpus full of confident nonsense will
pass a draft full of the same confident nonsense, and that is the correct
behaviour. Curating sources is your job and the tool will not pretend to help.

**It does not do inference.** "20+ years" derived from a 2003 start date is a
legitimate claim and is rejected. v0 requires the derived form to appear in the
corpus. An engine that decides which arithmetic is allowed is a different and
much larger project.

**It does not have opinions.** Standards come from a rules file you own. When
the guard blocks a draft it is quoting your own rules back at you.

**It does not use an NLP model.** Proper-noun detection is capitalised-token
matching. That is a heuristic, it has named error modes, and they are in
Limitations rather than buried.

**It does not check writing quality.** Only the `fact` category ships. A pass
says nothing about voice, tone or typography, and the output says so on every
run rather than letting a green result imply more than it means.

## How it works

Three inputs:

1. A **corpus**: a directory of text, markdown or JSON. The set of things you
   are allowed to assert.
2. A **rules file** you own, `voice.yaml`. Corpus location and an allow list in
   v0; voice, tone and typography sections are parsed and ignored so a file
   written today keeps working when those checks ship.
3. The **candidate text**.

```sh
corpus-guard check draft.md --corpus ./sources
corpus-guard check draft.md --rules rules/example-voice.yaml
corpus-guard explain draft.md --span 412 --corpus ./sources
```

| Exit code | Meaning |
|---|---|
| 0 | Every checkable claim traces to the corpus |
| 1 | At least one claim does not |
| 2 | Could not run: missing corpus, missing draft, bad rules file |

## Worked example

The fixtures are a release-notes pipeline. The corpus is a commit log, a
benchmark JSON file and a changelog. `tests/fixtures/hallucinated.md` is the
same release note as `passing.md` with three claims altered.

```sh
corpus-guard check tests/fixtures/hallucinated.md --corpus tests/fixtures/corpus
```

```
FAIL. 3 findings.

  line 7  [fact/number-not-in-corpus]  '45 percent'
    why:  No source states '45 percent'. Equivalent forms were tried (commas, $,
          k/M/B, percent, ratio). Never invent a metric: either cite it in the
          corpus or remove it.
    at:   ...falls from 4.2s to 2.9s, an improvement of 45 percent across 50 runs...

  line 8  [fact/proper-noun-not-in-corpus]  'Redis'
    why:  'Redis' does not appear in the corpus. Proper-noun detection is
          heuristic: if this is a false positive, add the name to the corpus or
          to `allow` in the rules file.
    at:   ...rows per batch. Results were cached in Redis for the lifetime...

  line 10  [fact/date-not-in-corpus]  '2026-03-02'
    why:  No source states '2026-03-02'. Checked 3 corpus file(s) for any
          equivalent form.
    at:   ...The benchmark suite was last recorded on 2026-03-02.
```

Note the second finding. `4.2s`, `2.9s`, `50` and `12000` are all in the draft
and all pass, because they are in the benchmark file. Only the altered claims
fire.

## Normalisation is the load-bearing part

`31%`, `31 percent`, `thirty-one percent` and `0.31` are one fact. A guard that
compares strings approves a draft saying `31%` when the corpus says
`thirty-one percent`, or blocks `1,200` when the corpus says `1200`. Both
failures destroy trust, in opposite directions.

`normalize.py` returns a set of equivalent keys per token, and a claim matches
when the key sets intersect. It handles thousands separators, currency symbols,
`k`/`M`/`B` suffixes, `percent` as a word, spelled-out numbers, and the
percentage-to-ratio equivalence.

Dates are indexed and matched **asymmetrically**, which is the subtlest thing
in the repo. A corpus date is indexed at every precision, so `2026-01-14`
contributes `2026-01-14`, `2026-01` and `2026`. A draft is matched on its most
specific key only. Without that asymmetry, a corpus mentioning any January 2026
date would verify a fabricated `2026-03-02` on the shared year, which is a
silent false negative in exactly the category the tool exists to catch. It has
a regression test.

## Install

Requires Python 3.11 or newer. One dependency, PyYAML.

```sh
pip install -e ".[dev]"
pytest
```

## The hard parts, stated rather than hidden

- **Proper-noun detection without an NLP dependency is heuristic.**
  Capitalised-token matching over-fires at sentence starts and under-fires on
  lowercase product names like `npm` or `kubectl`. Sentence-initial and
  markdown-structural positions are suppressed, which helps and does not fix
  it. A lowercase product name is invisible to this check, full stop.
- **The percentage-to-ratio equivalence can under-fire.** `0.31 seconds` would
  satisfy a claim of `31%`. Permitting a true claim matters more here than
  catching every coincidence, because a guard that blocks good text gets
  switched off, and the same reasoning applies to every suppression above.
- **Derived facts are rejected, including correct ones.** See above. This is a
  deliberate false-positive source and the most likely reason you will reach
  for the allow list.
- **The corpus is trusted absolutely.** There is no provenance model, no
  recency check, no conflict detection. Two sources that contradict each other
  both verify claims.
- **No false-positive rate has been measured.** The control fixture proves the
  checker is silent on one clean draft. That is one draft, not a rate. Nothing
  here has been run against a corpus of real documents.

## Not in v0

Deliberately, so that what ships is finished rather than started:

- `voice`, `tone` and `typography` checks. Easy follow-ons, and not what makes
  the repo interesting.
- Any NLP model dependency. If the heuristics are not good enough, that belongs
  in Limitations, not in a spaCy install for a tool this small.
- The suggestion-reingestion loop described at the top. Documented as design
  intent, implemented in v1.

## Tests

`tests/test_control_fixture.py` is the one that matters. `passing.md` must
produce exactly zero findings, and it passes against the corpus alone with no
allow-list entries, because a control propped up by suppressions tests the
suppressions rather than the checker. There is also a test that the control
keeps making real claims, so it cannot be quietly weakened into something that
passes by asserting nothing.

If the control fails, the checker got looser. Fix the checker.

## License

Apache-2.0.
