# 60-bit puzzle push (2026-12-23, lab): 17 <= L_min <= 23 (step 16 -> 17 in the block below; the report of step 15 -> 16 follows it)

> **Lab report, kept as it was written on 2026-12-23.** It is the working record of two steps (15 -> 16 and 16 -> 17). Some sentences describe the state of the lab at that time. The claim as of this release is on the front page, `README.md` (17 <= L_min <= 23): the statements below "Lower bound moved: L_min >= 16", "Interval now: 16 <= L_min <= 23" and "The gap 16..23 is open" belong to the earlier step and are superseded. Words of the lab (pack, builder, worker, hand-over, lilypad) are explained on the front page.

<!-- L17 RESULT BLOCK START -->
> **UPDATE 2026-12-23 11:04: 60-BIT LOWER BOUND 16 -> 17.** Claimed as a lab result (computer-assisted, one implementation, not machine-checked): no program with 16 or fewer instructions exists (unlimited-register model): EXCLUDED in all three configurations (main: S1 + S2; confirm1: does not use the non-square bound S1; confirm2: does not use the two-helper collapse S2; all three share one program and the older lemmas L1 to L5). Interval now 17 <= L_min <= 23.
> Result and checks: `task3-double-lilypad/RESULT-16.md`; preparation: `task3-double-lilypad/PREP-REPORT.md`. One implementation at full size, AI-reviewed only, not machine-checked.
> Everything below this block is the report of the earlier step (15 -> 16) and is unchanged.
<!-- L17 RESULT BLOCK END -->

Computer-assisted. NOT machine-checked (no Lean), no human review. The earlier pack (included here as `earlier-pack/`) was not touched (it still says 15..23).

## Result in four lines
* **Lower bound moved: L_min >= 16.** No program with 15 or fewer instructions produces the seven targets, even with unlimited registers. Exact search, `task1/eden_record_bound15_lilypad.cpp`, status EXCLUDED in three configurations (37 s, 65 s, 72 s on 8 cores).
* **Upper bound did not move: 23.** The hunt (`task2/hunt_22.cpp`) found no program with 22 or fewer instructions. That is a search result, not a proof that 23 is best.
* Interval before: 15 <= L_min <= 23. Interval now: **16 <= L_min <= 23**.
* The new bound rests on one program written today. What speaks for it is listed below; what does not is under Limits.

## Task 1: no program with 15 or fewer instructions
The puzzle: start 3 and 5; an instruction is v = a op b (+, -, *, exact division) with 1 <= v <= 10^18; targets 1000000007, 1000000012, 2000000014, 1000000000039, 1000000000044, 2^58 - 1, 2^58 + 2. A program with 15 instructions has at most 8 non-target ("helper") instructions.

Method (argument in `task1/PROOF-SKETCH.md`): helpers are searched in canonical order (every target is added as soon as it is computable). Helpers 1 to 7 are enumerated completely; the 8th comes from the exact inverse-operand filter over the three target clusters, followed by an exact test. The three cases of the task text (an assignment text that is not part of this folder; first target after 6, 7 or 8 helpers) are handled by one uniform enumeration and reported separately. The program prunes less than the task text asked (one size threshold for all target-free sets, no shortcut for the 7th helper), which is the safe direction.

Real target set, one build (source sha256 f5e7e309..., outputs in `task1/final/`):

| run | sets after 6 helpers | 7th-helper expansions | skipped by the size threshold | last-helper calls (case 1 / 2 / 3) | candidates | one step away | full hits | seconds |
|---|---|---|---|---|---|---|---|---|
| strong prune (thresholds 153 and 23171, as in the task text) | 6,834,330 | 560,852,353 | 407,976,320 | 152,876,033 (1,311 / 960 / 152,873,762) | 18,192 | 0 | **0** | 36.6 |
| weak prune (the pack's own threshold) | 8,759,580 | 692,329,454 | 102,315,756 | 590,013,698 (1,311 / 960 / 590,011,427) | 18,192 | 0 | **0** | 65.0 |
| NO size prune at all | 8,760,038 | 692,346,084 | 0 | 692,346,084 (1,311 / 960 / 692,343,813) | 18,192 | 0 | **0** | 72.2 |

Every set after 6 helpers was processed in each run (the program now refuses to print EXCLUDED otherwise). No candidate for the 8th helper was even one instruction away. The startup checks of the task text passed (2^58 - 1 and 2^58 + 2 are not divisible by any of the five lower targets). The run re-derives the pack's premise by itself: no set with 5 or fewer helpers holds a target; 9 sets with 6 helpers do.

Evidence collected for the program (not a proof of correctness; all on the same build; `task1/run_all_final.sh` repeats everything in about 9 minutes):
1. **Same numbers as the pack's own 13- and 14-instruction programs** (a separate code base of the same method). 13: levels 1, 8, 70, 845, 13,862, 178,596, pruned 287,124. 14: levels up to 311,216 and 6,622,729, pruned 5,264,540, 72 candidates, 9 first hits. Identical.
2. **Differential test against an oracle written by another worker who never saw the solver** (plain memoised search, no tricks; itself checked 400/400 and 200/200 against a naive Python twin): 39,024 small instances in three batches, built to be tight (the smallest sufficient helper budget and one below it), every solver mode: **0 disagreements**. 11,295 tight "yes" instances have exactly one solution path; the strong threshold cut more than the weak one in 3,771 instances.
3. **Planted controls with 60-bit sized targets** (top targets >= 2^58 - 1, same startup conditions as the real set), one per case: all three found, each through its planned case, the planted helper set listed; printed programs replayed by a separate script. **Mutants** (one target changed): EXCLUDED, three of three. The first mutant I tried for case 3 (+1 on a target) came back HIT with a real, different 15-instruction program (replayed by hand): the solver was right and the mutant was a bad choice; it is kept as the solvable variant `alt_case3`.
4. **Three configurations agree**, and the one without any size prune does not depend on the size lemma at all.
5. **Two separate AI reviewers (same model family as the author)** (`notes/REVIEW.md`). One attacked the argument with its own brute force without reading the program: 0 counterexamples in 42,475 last-helper cases and 838,408 canonical-form cases, and its deliberately wrong variants did fail. One read the code and made 36 single-line mutants: 27 killed, 5 cannot change a verdict, 4 exposed thin tests. I added three instance kinds for those four; all four are now killed (`task1/difftest/MUTCHECK-RESULT.txt`). Three small guards were added to the program after the review (the search is unchanged) and everything above was re-run on that source.

## Task 2: hunt for 22 or fewer
`task2/RESULT.md`. Best found: 23. Both known 23-instruction programs use the same 16 helpers (8, 64, 128, 2^14, 2^28, 2^29, 2^58, 1, 7, 25, 39, 125, 1000, 10^6, 10^9, 10^12).
* Exhaustive, unrestricted: remove any 1, 2, 3 or 4 of the 16 helpers (16 + 120 + 560 + 1,820 subsets) and try to finish with one helper fewer: **0 successes**. Read: no program with 22 or fewer instructions has at most 3 helpers outside the known 16.
* Windows of 5: exhaustive only inside a 5,529-value candidate universe: 0 successes. Windows of 6 and 7 (1 of 20 windows of size 6 finished, 0 of 19 of size 7) and most of the "replace a whole structural group" heuristic timed out: no conclusion.
* The "32-bridge and 16-bridge schedules" of the task text were not available (that text is not part of this package); only the two known programs were used, and they share one helper set.
* A free search for a different 15-helper skeleton was not built. No 6-register allocator was needed (nothing to allocate).
* Search wall time about 7.5 minutes. One program by an AI worker, 11 of 11 positive controls for re-finding a program, no control for a real saving, not reviewed.

## Limits (plain words)
* The lower bound is one new program at full size. Nothing else here can decide 8 helpers with 60-bit numbers, so at that size the evidence is: the pack-count regressions, the planted controls, and three configurations that share all code except the prune. A bug that only shows at full size and in all three configurations would not be caught.
* The argument (canonical form, complete levels, last-helper filter) is written, brute-forced on small cases and reviewed by AI reviewers of the same model family as the author. It is not machine-checked and no human has read it.
* The model is the relaxed one (unlimited registers), which makes the lower bound safe for the real 6-register puzzle.
* The upper bound hunt is local and heuristic. The gap 16..23 is open.
* Novelty against the literature was not checked. No prize or record claim.

## Time
Task 1: the three real runs 36.6 s + 65.0 s + 72.2 s; the whole final job (build, regressions, real runs, controls, three differential batches) 8 min 43 s. Task 2: about 7.5 minutes of search. Whole push, from the request to this report: about 1 hour.

## Files
`task1/eden_record_bound15_lilypad.cpp` (build line in its header), `task1/PROOF-SKETCH.md`, `task1/run_all_final.sh`, `task1/final/` (all outputs of the final build; `03-`, `04-`, `09-REAL-15-*.out.txt` are the three real runs), `task1/final-run1-before-review-guards/` (the same runs before the three guards were added: same counts), `task1/controls/` (planted sets, mutants, checker), `task1/difftest/` (generator, mutation re-check and the summaries; the three raw batch folders are not included in this package, see `CHANGES-FROM-LAB-FILES.md`), `task1/oracle/` (the independent oracle), `task2/` (hunt), `notes/REVIEW.md` (the two reviews and what was done).
