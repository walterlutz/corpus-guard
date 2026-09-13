# Rationale

Why each rule exists, so a later fix does not re-introduce a bug that has
already been paid for.

## The governing constraint: a guard that blocks good text gets switched off

Same economics as any linter. A tool that blocks a true, well-sourced sentence
costs the writer a real edit cycle, and after the third time it gets bypassed,
commented out, or run with a flag that makes it advisory. A bypassed guard is
worse than no guard, because the pipeline still looks like it has one.

So when the choice was between catching more and blocking less, this blocks
less, and each of those choices is recorded below as a deliberate hole rather
than left as an accident.

## Why normalisation came first

`normalize.py` was written before any check, because every check depends on it
and because getting it wrong is invisible.

`31%`, `31 percent`, `thirty-one percent` and `0.31` are one fact. A guard
comparing strings blocks a draft saying `1,200` when the corpus says `1200`,
which is a false positive on a perfectly sourced number, which is the failure
that gets the tool switched off. The same guard approves `31%` against a corpus
saying nothing of the kind if the normalisation is too eager.

The module returns a set of keys per token rather than one canonical string,
so equivalence is an intersection test and new equivalences are additive.

## Why date indexing and matching are asymmetric

This is the subtlest decision in the repo and the one most likely to be
"simplified" later by someone making the code look symmetric.

A corpus date is indexed at every precision: `2026-01-14` contributes
`2026-01-14`, `2026-01` and `2026`. A draft claim is matched on its **most
specific key only**.

Making both sides use the full key set is the obvious implementation and it is
wrong. The corpus here mentions several January 2026 dates, so it contains the
key `2026`. A draft fabricating `2026-03-02` shares that key and passes. The
guard reports success on an invented date, silently, in precisely the category
it exists to catch.

The asymmetry also preserves the correct direction: a draft saying
"January 2026" still matches a corpus recording `2026-01-14`, because a more
specific source does support a less specific claim.

`test_indexing_and_matching_are_asymmetric` exists to keep this from being
undone. This bug was live in the first implementation and was caught only
because the hallucinated fixture planted a date as one of its three claims. Two
of three were caught and it would have been easy to call that a pass.

## Why small bare integers are not checked

`BARE_INTEGER_FLOOR = 100`. "Two weeks", "3 days", "16 workers" are prose, not
metrics. Flagging them is how a guard earns a reputation for noise in the first
ten minutes of use.

Currency and percentages are always checked no matter how small, because `$40`
and `7%` are claims regardless of magnitude. The floor applies only to bare
integers, where the ambiguity actually exists.

## Why proper-noun detection is admitted to be a heuristic

Capitalised-token matching is not named-entity recognition. It over-fires at
sentence starts and under-fires on lowercase product names. Both error modes
are in the README's limitations section rather than implied away.

Two suppressions keep the false-positive rate survivable:

- **Sentence-initial position.** A capitalised ordinary word after `.`, `!`,
  `?`, `:` or a newline is not a proper-noun claim.
- **Markdown structure.** `# Release 3.5.0` and `- Replaced the decoder` open a
  line. Without this, every heading and bullet in a document fires.

The under-firing has no mitigation. `npm`, `kubectl` and `curl` are invisible
to this check and always will be without a model. That is stated, not solved.

The alternative was a spaCy dependency in a tool whose entire value is being
small enough to drop into a pipeline. Adding 500MB of model weights to reduce a
heuristic's error rate is the wrong trade for v0, and if the heuristics turn out
not to be good enough, that belongs in the limitations section rather than in a
requirements file.

## Why derived facts are rejected, including the correct ones

"20+ years" computed from a 2003 start date is true, legitimate, and blocked.

The alternative is an inference engine that decides which arithmetic over
corpus values is permitted. That is a large project with its own failure modes,
and every one of them is a way for a fabricated number to acquire a veneer of
derivation. Requiring the derived form to be written down is honest, obvious,
and wrong in a way the writer can see immediately and fix in one line.

A derivation allowlist can come later if this ever actually bites. It has not
yet, which is the point.

## Why the corpus refuses to contain the draft

`corpus.load()` raises if the candidate file lives inside the corpus directory.

This is not defensive tidiness. If generated output is read back as source, the
guard starts approving whatever it previously invented, and every other check
here becomes worthless. The failure is silent, total, and compounding: each
generation widens the set of "verified" facts with its own fabrications.

It raises rather than warning because a warning in a CI log is not read.

## Why the rules file belongs to the user

The tool holds no opinions. Standards come from `voice.yaml`, which the writer
owns. When the guard blocks a draft it is quoting the writer's own rules back at
them, and the fix is either the draft or the rules file. Both are the writer's
call, so there is no argument to have with the tool.

v0 parses the `voice`, `tone` and `typography` sections and ignores them, and
**says so in the output** when they are present. Silently ignoring a section
someone wrote is how a config file becomes a lie.

## Why the control fixture does not use the allow list

`passing.md` passes against the corpus alone, with an empty allow list.

An earlier version leaned on two allow entries to pass. That is a control
testing its own suppressions: the allow list short-circuits the check before
the interesting logic runs, so the fixture would keep passing even if proper-
noun detection broke completely. Fixing the markdown-heading heuristic removed
the need for the entries, and the control is now a real test of the checker.

The allow-list feature is still covered, in `test_facts.py`, where it belongs.

## Why the two draft fixtures are nearly identical

`passing.md` and `hallucinated.md` differ by three claims and almost nothing
else, and a test asserts they stay that similar.

A hallucinated fixture that shared little with the control would let a sloppy
checker pass both tests for the wrong reasons: flag everything in one document,
flag nothing in the other, and the suite goes green. Near-identical fixtures
mean the only thing separating pass from fail is the three planted claims.

## Why the suggestion-reingestion loop is documented but not built

It is the most interesting idea here and it is deliberately not in v0.

The loop needs a reviewer model, a provider adapter, retry policy, and a
decision about what happens when a suggestion fails the guard three times in a
row. That is a project. The guard it would call is this repo, it is finished,
and it is useful on its own.

The failure mode for a small tool is not being too small. It is being started
too large and abandoned half built.
