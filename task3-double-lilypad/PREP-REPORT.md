# 16-instruction exclusion for the 60-bit puzzle: the PREPARATION (2026-12-23, lab)

**State: all 28 preparation gates hold. This file is the preparation record. The real run was started on 2026-12-23 at 08:56 and has a result: `RESULT-16.md`. The full-size rehearsal and the oracle spot check finished after the `main` run had started; they are not among the gates.**

Lab work, computer-assisted, AI-reviewed only. Before the run the bound was 16 <= L_min <= 23.

## The run that was prepared (it has been run since: see `RESULT-16.md`)
- Question: is there a program with at most 16 instructions (9 helpers + the 7 targets) in the model with unlimited registers? If every configuration answers no, the lower bound moves from 16 to 17.
- Command, from this folder: `py -3.12 -B run_16.py main`. Estimate from a 1% pilot (86845 of 8684434 stored sets in 20 s): about **19 minutes on 6 threads** (18 without the six level rebuilds of the sliced run), **peak memory 1.9 GiB**. Six slices, resumable, memory watchdog at 10 GiB.
- Two confirmations that each leave out one of the new lemmas: `run_16.py confirm1` (strong prune + collapse, does not use S1: estimated 21 minutes) and `run_16.py confirm2` (non-square prune, no collapse, does not use S2: estimated 56 minutes). `run_16.py all` runs the three one after the other.
- Measured afterwards: 35.0, 20.5 and 59.1 minutes. `main` took longer than its estimate because it shared the machine with the first rehearsal and the oracle spot check.
- A configuration with neither new lemma (the plain v2 search) was not measured at 9 helpers; from the 15-instruction ratios it would take hours.
- The pilots give time and memory only. They are 1% samples and carry no verdict.

## What is new in the program (v3)
`eden_record_bound_double_lilypad.cpp` (source sha256 `f3db9b7085f5580b7609c143a78786444eed82e757bd17d95dbe8396bded0738`) is the reviewed v2 search plus three things. S1 and S2 have text proofs in `LEMMAS-V3.md` (by the builder, not machine-checked, attacked by brute force on small instances only). Streaming has no proof text; it is checked by the stored-versus-streamed cross-checks among the gates.
1. **S1, non-square growth bound.** No target is a perfect square, so a target-free set with r helpers left needs (largest value)^(2^(r-1)) >= 660562. Thresholds for the 60-bit set: 660562 / 813 / 29 with one / two / three helpers left (the old bound gave 23171 / 153 / 13).
2. **S2, two-helper collapse.** With two helpers left, no target present and all three target groups forcing, the last two helpers are found by three exact paths instead of trying every first helper. Otherwise the program enumerates as before.
3. **Streaming.** Levels 0..6 are stored and deduplicated; deeper levels are expanded inside the worker threads and never stored. Slices (`--range`) make the run resumable.

## Gates (28; one solver build; `run_prep_final.sh` repeats them in about 25 minutes, `summary_v3.py` reads the outputs)
```
PASS the checks ran on the present source and program                           source sha256 f3db9b7085f5580b...
PASS v3 = reviewed v2: 13 instructions (6 helpers), the pack's settings         states 1 8 70 845 13862 178596; last-helper calls 178596; EXCLUDED in 0 s
PASS v3 = reviewed v2: 14 instructions (7 helpers), the pack's settings         states 1 8 70 845 14097 311216 6622729; last-helper calls 6622729; EXCLUDED in 16 s
PASS v3 = reviewed v2: 15 instructions, strong prune                            states 1 8 70 845 14097 311385 6834330; last-helper calls 152876033; EXCLUDED in 44 s
PASS v3 = reviewed v2: 15 instructions, weak prune                              states 1 8 70 845 14097 311629 8759580; last-helper calls 590013698; EXCLUDED in 86 s
PASS v3 = reviewed v2: 15 instructions, no growth prune                         states 1 8 70 845 14097 311629 8760038; last-helper calls 692346084; EXCLUDED in 101 s
PASS 15 instructions, non-square prune, plain                                   EXCLUDED in 31 s; 4171716 sets
PASS 15 instructions, non-square prune + collapse                               EXCLUDED in 16 s; 4171716 sets; collapsed 4171707, enumerated 9
PASS 15 instructions, strong prune + collapse                                   EXCLUDED in 25 s; 6834330 sets; collapsed 6834321, enumerated 9
PASS 15 instructions, no growth prune + collapse                                EXCLUDED in 26 s; 8760038 sets; collapsed 8760029, enumerated 9
PASS same stored sets with and without the collapse: 04-nh8-nonsquare / 05-nh8-nonsquare-two fingerprint 12901629084766335513
PASS same stored sets with and without the collapse: 03-nh8-strong / 06-nh8-strong-two fingerprint 6098229139342335642
PASS same stored sets with and without the collapse: 03c-nh8-none / 07-nh8-none-two fingerprint 1181096522636494572
PASS streaming cross-checks: stored level (weighted) = streamed level, every counter 5 of 5 pairs identical
PASS 5 slices merged = one run (15 instructions, real-run settings), every counter terminals 4171716, path2b candidates 64382100
PASS slice driver (version 2) refuses every attack case; a solvable puzzle gives HIT, exit code 10 20 cases
PASS independent verifier (other worker's code) accepts the 5-slice run         215 checks OK
PASS planted controls and mutants (15 and 16 instructions)                      22 OK lines
PASS differential test against the oracle: 12-DIFFTEST-run1                     11263 instances, 17 mode runs with 0 disagreements
PASS differential test against the oracle: 13-DIFFTEST-run2-tall                15905 instances, 17 mode runs with 0 disagreements
PASS differential test against the oracle: 14-DIFFTEST-run3-forms               11856 instances, 13 mode runs with 0 disagreements
PASS differential test against the oracle: 15-DIFFTEST-run4-collapse            16495 instances, 17 mode runs with 0 disagreements
PASS differential test against the oracle: 15b-DIFFTEST-run5-diffquot           5087 instances, 13 mode runs with 0 disagreements
PASS differential tests: instances in all five batches                          60606 (the first three batches are the 39,024 of the v2 report)
PASS extra mutants (pair-table systems 3, 4, 5 and six inverse forms)           9 killed
PASS 1% pilot of the 16-instruction run, non-square prune + collapse            86845 of 8684434 sets in 20 s; projected 18 minutes; peak memory 1.87 GiB
PASS 1% pilot of the 16-instruction run, strong prune + collapse                87599 of 8759828 sets in 22 s; projected 21 minutes; peak memory 1.46 GiB
PASS 1% pilot of the 16-instruction run, non-square prune, plain                86845 of 8684434 sets in 45 s; projected 55 minutes; peak memory 1.44 GiB

ALL GATES HOLD
```

## Planted controls (`controls16/`)
```
p9_early   NH=9 early       one stored set: result HIT, hits by case [2, 0, 2, 0, 0], planted helper set listed under case 1: True, planned path counted: True (hits_path1=0 hits_path2a=0 hits_path2b_alpha=0 hits_path2b_beta=0 collapsed=0 not_collapsed=80), sets with a completion, collapse vs plain: 2 vs 2  => OK
p9_mid7    NH=9 mid7        one stored set: result HIT, hits by case [11, 0, 0, 11, 0], planted helper set listed under case 2: True, planned path counted: True (hits_path1=1 hits_path2a=0 hits_path2b_alpha=0 hits_path2b_beta=0 collapsed=84 not_collapsed=4), sets with a completion, collapse vs plain: 4 vs 4  => OK
p9_path1   NH=9 path1       one stored set: result HIT, hits by case [6, 0, 0, 6, 0], planted helper set listed under case 2: True, planned path counted: True (hits_path1=3 hits_path2a=0 hits_path2b_alpha=0 hits_path2b_beta=3 collapsed=87 not_collapsed=1), sets with a completion, collapse vs plain: 3 vs 3  => OK
p9_path2a  NH=9 path2a      one stored set: result HIT, hits by case [2, 0, 0, 0, 2], planted helper set listed under case 3: True, planned path counted: True (hits_path1=0 hits_path2a=2 hits_path2b_alpha=0 hits_path2b_beta=0 collapsed=63 not_collapsed=0), sets with a completion, collapse vs plain: 2 vs 2  => OK
p9_path2b  NH=9 path2b_beta one stored set: result HIT, hits by case [553, 0, 0, 546, 7], planted helper set listed under case 3: True, planned path counted: True (hits_path1=206 hits_path2a=0 hits_path2b_alpha=0 hits_path2b_beta=16 collapsed=85 not_collapsed=3), sets with a completion, collapse vs plain: 88 vs 88  => OK
q8_path1   NH=8 path1       full run: result HIT, hits by case [7052, 0, 7042, 10, 0], planted helper set listed under case 2: True, planned path counted: True (hits_path1=6 hits_path2a=0 hits_path2b_alpha=0 hits_path2b_beta=4 collapsed=4169852 not_collapsed=3339), sets with a completion, collapse vs plain: 954 vs 954; first-hit program replayed here (15 instructions, 8 helpers): ok  => OK
q8_path2a  NH=8 path2a      full run: result HIT, hits by case [7, 0, 0, 4, 3], planted helper set listed under case 3: True, planned path counted: True (hits_path1=4 hits_path2a=3 hits_path2b_alpha=0 hits_path2b_beta=0 collapsed=3923130 not_collapsed=9), sets with a completion, collapse vs plain: 4 vs 4; first-hit program replayed here (15 instructions, 8 helpers): ok  => OK
q8_path2b  NH=8 path2b_beta full run: result HIT, hits by case [5, 0, 0, 2, 3], planted helper set listed under case 3: True, planned path counted: True (hits_path1=2 hits_path2a=1 hits_path2b_alpha=0 hits_path2b_beta=2 collapsed=5559803 not_collapsed=134253), sets with a completion, collapse vs plain: 3 vs 3; first-hit program replayed here (15 instructions, 8 helpers): ok  => OK
q8m_path1  NH=8 mutant of q8_path1 (target 288230376151711747 -> 288230376152711725): with the collapse EXCLUDED, plain EXCLUDED  => OK
q8m_path2a NH=8 mutant of q8_path2a (target 997002999000000000 -> 997002999000999978): with the collapse EXCLUDED, plain EXCLUDED  => OK
q8m_path2b NH=8 mutant of q8_path2b (target 998001000000000 -> 998001000999978): with the collapse EXCLUDED, plain EXCLUDED  => OK
old 15-instruction controls of task1, strong prune + collapse:
    plant_case1  planned case 1: result HIT, full hits [121, 0, 116, 5, 0] (total, early, case1, case2, case3), planted helper set listed with case 1: True  => OK
    plant_case2  planned case 2: result HIT, full hits [160, 0, 118, 42, 0] (total, early, case1, case2, case3), planted helper set listed with case 2: True  => OK
    plant_case3  planned case 3: result HIT, full hits [32616, 0, 24742, 7782, 92] (total, early, case1, case2, case3), planted helper set listed with case 3: True  => OK
    mut_case1    (one target changed: 18014398509481989 -> 18014398509481990): result EXCLUDED  => OK
    mut_case2    (one target changed: 6755399441055749 -> 6755399441055750): result EXCLUDED  => OK
    mut_case3    (one target changed: 4503599627370501 -> 4503599628370479): result EXCLUDED  => OK
    plant_case1  printed program replayed here: 15 instructions, 8 helpers, all 7 targets: True  => OK
    plant_case2  printed program replayed here: 15 instructions, 8 helpers, all 7 targets: True  => OK
    plant_case3  printed program replayed here: 15 instructions, 8 helpers, all 7 targets: True  => OK
    alt_case3    printed program replayed here: 15 instructions, 8 helpers, all 7 targets: True  => OK
    TEETH CHECK: PASS
    => OK
TEETH CHECK V3: PASS
```

## Extra mutants (`mutcheck_v3.py`)
```
m00_unchanged        nothing                                              SURVIVED  as it should  r: PASS (0 disagreements); v: PASS (0 disagreements); c: PASS (0 disagreements); b: PASS (0 disagreements)
ms3_drop_sys3        pair table: drop the system a + b = t, a / b = u     KILLED    as it should  r: FAIL (589 problems)
ms4_drop_sys4        pair table: drop the system a - b = t, a / b = u     KILLED    as it should  r: PASS (0 disagreements); v: FAIL (4929 problems)
ms5_drop_sys5        pair table: drop the system a * b = t, a / b = u     KILLED    as it should  r: FAIL (536 problems)
mi1_drop_half        inverse forms of the collapse: drop t = h + h        KILLED    as it should  r: FAIL (5 problems)
mi2_drop_sqrt        inverse forms of the collapse: drop t = h * h        KILLED    as it should  r: PASS (0 disagreements); v: PASS (0 disagreements); c: FAIL (69 problems)
mi3_drop_x_minus_t   inverse forms of the collapse: drop t = x - h        KILLED    as it should  r: PASS (0 disagreements); v: FAIL (251 problems)
mi4_drop_t_plus_x    inverse forms of the collapse: drop t = h - x        KILLED    as it should  r: FAIL (10 problems)
mi5_drop_x_div_t     inverse forms of the collapse: drop t = x / h        KILLED    as it should  r: FAIL (1 problems)
mi6_drop_t_times_x   inverse forms of the collapse: drop t = h / x        KILLED    as it should  r: FAIL (22 problems)
MUTCHECK V3: every mutant killed, unchanged source passes (9 mutants, 222 s)
```

## Full-size rehearsal with a planted 16-instruction set (`run_rehearsal16.sh`)
Same solver program and settings as the real run, but with planted targets: one set that has a known 16-instruction program (must answer HIT with a valid program) and the same set with one target moved (must go through every stored set and answer EXCLUDED). The rehearsal is not one of the gates.
First rehearsal (08:34 to 09:32), made with slice driver version 1, which does not record the program's sha256 in its files. It was still running when the real `main` run was started at 08:56 and ended 19 seconds after it:
```
p9_path2a   planted 16-instruction set: merged result HIT; program in slice_000.out.txt replayed here: 16 instructions, 9 helpers, all 7 targets  => OK
p9m_path2a  mutant (target 997002999000000000 -> 997002999000999978): merged result EXCLUDED; 8649814 of 8649814 stored sets processed in 6 slices; 57.0 min; peak memory 1.86 GiB  => OK
REHEARSAL: PASS
```
Repeat with the hardened slice driver version 2 (the one the real runs used), after the three real runs:
```
p9_path2a   planted 16-instruction set: merged result HIT; program in slice_000.out.txt replayed here: 16 instructions, 9 helpers, all 7 targets  => OK
p9m_path2a  mutant (target 997002999000000000 -> 997002999000999978): merged result EXCLUDED; 8649814 of 8649814 stored sets processed in 6 slices; 39.0 min; peak memory 1.86 GiB  => OK
REHEARSAL: PASS
```

## One incident during the preparation
A control run at 9 helpers used the program's old default (levels 0..7 stored) and reached 11 GiB of memory after 5 minutes. I stopped it; nothing else was affected. The program now stores level 6 at most by default for 9 and 10 helpers, and stops by itself (exit code 3, no verdict) if a stored level would exceed 40 million sets. All gates above were run again on the build that has these two lines.

## Limits
- One implementation at full size. The independent oracle reaches small puzzles; at full size it was only used for a spot check of 238 six-helper sets (last three helpers), see `RESULT-16.md`. A defect that shows only with 9 helpers and 60-bit numbers in every configuration would not be caught.
- S1 and S2 are text proofs attacked by brute force on small instances; nothing is machine-checked (no Lean).
- All reviewers were AI workers of the same kind as the builder; no human has read the program or the lemmas. The two code reviewers read the source before the two safety lines were added.
- The result is a lower bound in the unlimited-register model (it carries over to the 6-register puzzle as a lower bound). It says nothing about whether 23 is optimal.

## Files
- `eden_record_bound_double_lilypad.cpp` the program; `LEMMAS-V3.md` the two lemmas; `REVIEW-V3.md` the reviews
- `run_16.py` the real run; `run_slices.py` the resumable driver (version 2, hardened after an independent attack: `REVIEW-V3.md` section 5; `test_run_slices.py` its 20 attack cases); `run_rehearsal16.sh`, `check_rehearsal16.py`
- `run_prep_final.sh`, `summary_v3.py`, `prep_crosscheck.sh`, `compare_weighted.py`, `mutcheck_v3.py`
- after the run: `RESULT-16.md` (written by `make_result_report.py`), `verify_real_run.py`, `independent/` (another worker's verifier), `oracle_spotcheck16.py`, `real16/` (raw slices of the three runs)
- `controls16/` planted sets (`make_planted16.py`, `run_controls16.py`, `check_controls16.py`)
- `prep/final/` every output of the gates; `prep/pilot-main`, `prep/pilot-strong-two`, `prep/pilot-ns-plain` (each with `PILOT.json`); `prep/crosscheck/`
