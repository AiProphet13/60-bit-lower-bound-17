# Reviews of the v3 solver and its two new lemmas (2026-12-23, lab)

Four separate AI workers (the same kind of AI as the builder; each with its own scratch folder, none saw the others' work) attacked the two new lemmas and the new code before any 16-instruction run. Two more attacked the slice driver right before the real run (section 5) and two audited the final report (section 6): eight in all. Their findings were checked against the code by the builder. No human reviewer has looked at any of this.

## 1. The lemmas (two workers, brute force on small instances)
| Lemma | Checks | Violations | Controls (deliberately wrong variants) |
|---|---|---|---|
| S1 non-square growth bound | 10,307 (weak form) + 12,076 (strong form) | 0 | square target allowed, C2 dropped, C1 dropped, square root instead of cube root, no c0^2 term: each one produced violations |
| S2 two-helper collapse | 23,487 cases | 0 | Path 2a dropped, Path 2b dropped, (beta) dropped, Path 1 dropped, b1 instead of b2, an empty group: each one produced mismatches. Dropping (alpha) changed nothing: (alpha) is redundant with Path 1 |

Numbers for the 60-bit set were confirmed: c0 = 1001, G_ns = 660562, thresholds 660562 / 813 / 29 / 6 with one / two / three / four helpers left.
Wording fixes asked for by the workers are in `LEMMAS-V3.md` (non-empty groups, the difference and quotient case, fewer than r helpers).

## 2. The code (two workers: line-by-line read + mutation test)
Verdict of both: **no fatal and no serious defect**.

| Part | Mutants run | Killed by the tests | Equivalent (cannot change a verdict) | Test gap |
|---|---|---|---|---|
| two-helper collapse (two_helper, try_first, inv_forms, setup_pairs, step_bound) | 22 | 18 | 3 | 1 |
| non-square prune, streaming search, level construction, slices | 22 | 17 | 5 | 0 |

- The one test gap: deleting system 5 of the pair table (a * b = t, a / b = u) was not noticed. Six more mutants were prepared but not run for lack of time (systems 3 and 4; inverse forms t = h + h, t = h / x, t = x - h, t = h - x).
- What the builder did: a new puzzle kind R in the differential test (last two helpers where one divides the other, one target is the quotient), and `mutcheck_v3.py`, which builds those seven mutants plus two more inverse forms (t = h * h, t = x / h) and runs the tests on each. First round: eight killed, but the mutant without system 4 (a - b = t, a / b = u) SURVIVED: kind R did not reach that system. A second kind V was written for it (planned program reachable only through the difference + quotient pair); it gives 4,929 failures on that mutant. Second round, on the final files: **all nine killed, unchanged source passes** (`prep/final/16-MUTCHECK-V3.txt`, `MUTCHECK-V3-RESULT.txt`).
- Tally over both reviewers and the builder: 52 different mutants, 44 killed, 8 equivalent, none open.
- Equivalent mutants, with the reason: (alpha) without its call (never reached), the test "h2 is one instruction from close(K + h1)" in (beta) (always true), "K holds no target" (implied by forcing), cube root rounded down (weaker prune, still sound), "never prune a set that holds a target" removed twice (such a set has a largest value of at least the smallest target, which is at least the bound, except when the smallest target is 2 or 3; not the case for the 60-bit set), stored depth forced to NH - 3 (same search), and one algebraically identical rewrite.
- Minor findings: (1) the reach counts behind `--weighted` are 32-bit and feed only the WEIGHTED line, never a verdict; (2) a sliced run is only as safe as the merge step, so `run_slices.py` demands identical settings, identical fingerprint and total, contiguous ranges, `processed` equal to the range length and 0 hits in every slice; (3) under `--prune nonsquare` the header still prints the old bound G although only G_ns is used (cosmetic, left as it is).

## 3. After the reviews: two safety lines in the source
A control run of the builder at 9 helpers used the old default (levels 0..7 stored) and grew to 11 GiB before it was stopped. The source then got: (a) default stored depth 6 for 9 and 10 helpers (unchanged up to 8 helpers), (b) `--max-states` (default 40,000,000): the program stops with exit code 3 and no verdict if a stored level would hold more sets. By the builder's reading neither line can change a verdict (nobody else has reviewed them). Every check in `prep/final/` was run again on the build that contains them (the build identity is in `prep/final/00-build.txt`). The two code reviewers read the source before these lines were added.

## 4. What was NOT reviewed
- No human reviewer. One implementation at full size. The independent oracle reaches small puzzles; at full size it was only used for a spot check of 238 six-helper sets, last three helpers only (`RESULT-16.md`).
- `last_helper`, `direct`, `next_vec`, `close_all` are the functions of the reviewed v2 solver; they were not reviewed again line by line.
- Thread safety was read, not tested with a race detector.
- The proofs of S1 and S2 are text, not machine-checked (no Lean).

## 5. The slice driver and the run outputs (two more workers, right before the real run)
The verdict of a sliced run is the last line of `MERGED.txt`, so a wrong merge would be a wrong mathematical claim. Two workers looked at that step.

**Worker A wrote an independent verifier** (`independent/verify_slices_independent.py`), without using the code of `run_slices.py`. It reads the raw slice files and decides by itself whether a merged EXCLUDED is justified. Its own test: 34 deliberately damaged copies of a finished run (slice missing, slices swapped, processed lowered by 1, a hit, other fingerprint, other settings, other levels, gap, overlap, other total, a HIT slice, a truncated file, a failed exit code, a FAIL line, a pilot argument, an extra slice, changed counters ...): all 34 rejected, the untouched copy accepted.

**Worker B attacked the driver** with about 35 experiments on small problems (interrupted and repeated calls, truncated and empty files, leftovers, changed arguments, smuggled options, killed solver). Verdict: the documented use (`run_16.py main` or `all`, interrupted and repeated) could **not** be made to end in a false EXCLUDED. But driver version 1 had real weak spots outside the documented use:
| Finding (version 1) | Severity | What version 2 does |
|---|---|---|
| every guard was a Python `assert`; with `python -O` a folder re-used with other arguments gave EXCLUDED under the wrong arguments | serious | explicit checks that cannot be switched off |
| `plan.json` deleted + other arguments: old slices accepted under the new arguments | serious | a folder with slice files and no plan is refused; the plan stores the exact INSTANCE and LEVELS lines and every slice must match them |
| the solver build was not pinned | minor | sha256 of the program in the plan and in every slice record; a mismatch is refused |
| exit code 0 for HIT as well as EXCLUDED | minor | HIT = exit code 10; `run_16.py` prints one verdict line per configuration |
| an older `MERGED.txt` stayed in place when a later call failed | minor | moved to `MERGED.previous.txt` at the start of every call; the new one is written last, atomically |
| the solver's exit code was forgotten on resume | minor | a slice counts only with exit code 0 and with the sha256 of its output recorded when it ran |
| only the first puzzle of a multi-puzzle file was read | minor | an output with more than one INSTANCE or RESULT line is refused |
| a RESULT line cut in the middle crashed the driver | minor | treated as unfinished, the slice is run again |
| `--pilot`, `--only-terminal` are not shown in the INSTANCE line | serious (worker A) | refused after `--`; `processed` must equal the range length in the RESULT line and in the TERMINALS line |

`test_run_slices.py` repeats 20 of these attacks against version 2, including a puzzle that really has a program (must give HIT, exit code 10): all pass (`prep/final/17-DRIVER-SELFTEST.txt`). The independent verifier accepts the folder format of version 2 (`prep/final/18-INDEPENDENT-VERIFIER-nh8.txt`).

Order of events, stated plainly: the full-size planted rehearsal was started with driver version 1 and finished with it; the real runs use version 2. The real `main` run was started at 08:56 while that rehearsal (08:34 to 09:32) was still running; the rehearsal's PASS came 19 seconds after `main` had ended. The rehearsal was repeated with driver version 2 after the three real runs (`prep/rehearsal-v2/`). The solver program is the same in both (sha256 c9afb015...). Every real run is checked afterwards by `make_result_report.py` (the builder's own re-check from the raw files) and by the independent verifier.

## 6. Audit of the final report (two more workers, after the three runs)
**Numbers.** One worker recomputed from the raw slice files of the three runs, with its own script: slice ranges, totals, fingerprints, every counter sum, wall times, peak memory, exit codes, the sha256 of every slice output and of the program, the settings of each run, the ten counter identities, the 185,613,017 extra sets of `confirm1`, the 60,606 differential-test instances, the mutant, pilot, rehearsal and oracle files, and the byte identity of the copies that were sent for outside reading (to an AI reader outside the author's own sessions; no result from that reader is part of this folder). Everything matched except one number in the text: the repeat time was given as the pilot estimate (about 1 hour 35 minutes) and not as measured (35.0 + 20.5 + 59.1 minutes).

**Wording, limits, privacy.** The other worker read the copy that was sent for outside reading, whole; its privacy statement covered that copy only, not this package. Findings, all fixed in the regenerated reports:
- stale lines in `PREP-REPORT.md` that still spoke as if the run had not happened;
- "same program, settings and driver as the real run" was false for the rehearsal (it ran on driver version 1): now stated, and the rehearsal was repeated on version 2 (`prep/rehearsal-v2/`);
- "if S1 were wrong, confirm1 would still be right" was too strong: the confirmations only do not use one new lemma each; they share the program and the older lemmas L1 to L5;
- "each proved in LEMMAS-V3.md" covered streaming, which has no proof text;
- the headline stated non-existence as a bare fact; the label "independent verifier" could be read as a check of the mathematics (it checks the paperwork of the slices);
- `RESULT-16.md` had no limits section and did not say that the real `main` run was started before the first rehearsal and the oracle spot check had finished;
- the builder had written "30" and later "32" preparation gates in messages and records; the count that can be read off `prep/final/SUMMARY.txt` is 26 at the first report and 28 after two gates were added (driver self-test, independent verifier);
- the older lemmas L1 to L5 were not among the files sent for outside reading, and the repeat instruction did not work from the names of those files (now spelled out in `RESULT-16.md`);
- several terms were not explained for a reader who is not a specialist: `RESULT-16.md` now starts with a section in plain words.
