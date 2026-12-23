# Separate AI attack on the 15-instruction exclusion (2026-12-23)

Two AI reviewers, in parallel, about 10 minutes each, with their own scratch folders (the project folder was read-only for them). Neither is a human; both are the same model family as the author. Their raw reports are not part of this package; this note is the author's summary, with what was done about each point.

## Reviewer 1: the argument (did not read the C++)
Verdict: **no counterexample and no real gap**. Own Python brute force:

| test | cases | mismatches |
|---|---|---|
| L3: the last-helper filter as the note describes it, against the plain truth (all h with a complete closure) | 42,475 (20,672 with a non-empty answer) | 0 |
| the same with the bound filter off | 42,475 | 0 |
| control: the filter MISREAD (inverse set from one target of the group only) | 42,475 | 855 (so the test can fail) |
| L4 strong: all helpers first, conditions C1-C3 hold: a helper >= Gh | 814 sequences, 121 instances | 0 |
| control: the same claim when C1-C3 do NOT hold | 1,314 sequences | 62 violations (the conditions are needed) |
| L4 in general with the strong threshold | 790 completable target-free states | 0 |
| L4 in general with the weak threshold | 1,528 | 0 |
| L1: plain search over instruction sequences against the canonical search | 593,583 (+ 244,825 with a start value 1) | 0 |

60-bit numbers re-computed and right: Gh = 2^29, thresholds 153 and 23171, C1, C2, C3.
Five MINOR wording gaps in the note (the inverse set must be the union over every target of the group; the forms h - h and h / h; the set A is a superset on purpose; unstated side steps in L4; the converse of L1) and one NOTE (quote the real puzzle's rules). **Done:** `task1/PROOF-SKETCH.md` was rewritten with all of them. The program already took the union over every target of the group (confirmed by reviewer 2's reading).
Its own limits: small instances only; the L4 sample is small (293 instances in 85 s); nothing at real size.

## Reviewer 2: the code and the teeth of the tests
Verdict: **no FATAL or SERIOUS defect**. Read the whole source against the note (overflow guards, the 64-byte storage of small sets, the closure shortcut, the growth prune and its exponents, the last-helper function, early exits and threads).
Three MINOR points, all **done** in the final source (guards only, the search is unchanged; everything was re-run afterwards):
* EXCLUDED is now only printed after `MUST(every terminal set was processed)`;
* numeric options are parsed strictly (a typo no longer becomes 0) and `--nh` is refused together with `--file`;
* the 64-byte storage has a size guard, and sets kept in the large container are counted in the output.

Mutation check of the differential test (reduced size, 2 runs of 1,500 bases): 36 single-line mutants.
* 27 KILLED (every form of `direct`, four of the six inverse forms, t/2, sqrt, free hit, unforced case, growth exponent, level loop, bound filter, the two strong-prune conditions, ...).
* 5 SURVIVED and are equivalent (cannot change a verdict): a partly hit group treated as forcing (the hit target is one step from K, so it is a free hit anyway); skipping the intersection (a superset of candidates, each still tested exactly); the growth prune applied to sets with a target (they have M >= Tmin >= G); the start-value condition C3 (a start >= Gh makes M >= G everywhere).
* 4 SURVIVED and exposed thin tests: the inverse forms h = x / t and h = t * x (my full batches did catch them, but only through 3 and 9 instances of 27,155); G = Gh instead of min(Tmin, Gh) (never exercised; it cannot matter for the 60-bit set, where Gh < Tmin); a 9-value set written into the 8-value key (the small tests never built such sets at the stored levels).
**Done:** three new instance kinds (quotient forms; squaring chains where sqrt(min top) is far above the smallest target; four starts with easy and hard targets, which builds sets of 9 or more values) and three fixed instances (two from the reviewer, one built by me for the threshold). `task1/difftest/MUTCHECK-RESULT.txt`: all four are now KILLED (95, 113, 1,326 and 1,056 disagreements in a 3,000-base batch; the unchanged source passes).
At full size the 9-value path is used by the 9 sets with a target after 6 helpers; the 14-instruction regression (9 first hits, 72 candidates, identical to the pack) and planted control 1 (found through a terminal that already holds a target) go through it.

## What the reviews do not give
* Both reviewers are AI agents of the same family as the author; no human and no other model family read the argument or the code.
* Nothing was re-implemented at full size. A defect that needs 8 helpers and 60-bit numbers to show, and shows the same way with and without the growth prune, would still be there.
* Reviewer 2 did not review the oracle, the planted controls or the real run's output.
