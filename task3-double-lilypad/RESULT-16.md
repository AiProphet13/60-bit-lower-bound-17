# The 16-instruction exclusion for the 60-bit puzzle: RESULT (2026-12-23, lab)

**Lab result (computer-assisted, one implementation of the solver, AI-reviewed only, not machine-checked): all three configurations of the search say EXCLUDED, that is, the search found that no program with at most 16 instructions exists in the unlimited-register model. Claimed bound: 17 <= L_min <= 23.**

The limits are listed in the section "Limits and order of events" below; read them before quoting the bound.

## In plain words
- The puzzle: start with the numbers 3 and 5. Each instruction makes one new number from two numbers you already have (plus, minus, times, or a division that comes out even), and every number stays between 1 and 10^18. The program must produce seven fixed target numbers. L_min is the length of the shortest program that does it.
- A program with 16 instructions would be 7 instructions that produce the 7 targets plus 9 in-between numbers, called helpers. The search asked: is there any choice of 9 helpers that works? All three runs answer no.
- The upper side did not change: a program with 23 instructions is known from the earlier pack. This work says nothing about whether 23 is the best possible.
- Unlimited-register model: the program may keep every number it has made. The real puzzle allows only 6 at a time, which can only make programs longer. So a "no" here is also a "no" for the real puzzle. The real 6-register puzzle was not searched directly.
- S1 and S2 are two new mathematical shortcuts (lemmas, `LEMMAS-V3.md`) that make the search fast. `main` uses both. Each confirmation run switches one of them off.
- Words used below. Stored sets: all groups of the first 6 helpers that the program then has to finish. Prune: a rule that throws away groups whose numbers are too small to ever reach the targets (S1 is the new, sharper rule; "strong" is the older one, which is why `confirm1` keeps more sets). Collapse (S2): a shortcut that finds the last two helpers directly instead of trying every one. Slices: the work was cut into 6 parts. Fingerprint: one number computed from all stored sets; the same number means the same sets. Planted control: a made-up puzzle built to have a solution, to show the program can find one. Mutant: the same made-up puzzle with one target changed so that it has none.

| Configuration | What it uses | Result | Stored sets | Time (6 threads) | Peak memory |
|---|---|---|---|---|---|
| `main` | non-square prune (S1) + two-helper collapse (S2) | **EXCLUDED** | 8,684,434 | 35.0 min | 1.84 GiB |
| `confirm1` | strong prune + two-helper collapse (does not use S1) | **EXCLUDED** | 8,759,828 | 20.5 min | 1.80 GiB |
| `confirm2` | non-square prune, plain enumeration (does not use S2) | **EXCLUDED** | 8,684,434 | 59.1 min | 1.83 GiB |

Times: the 1% pilots had projected 19, 21 and 56 minutes. `main` took longer because it shared the machine with the last slices of the first planted rehearsal and with the oracle spot check (it was started at 08:56, before that rehearsal had finished at 09:32; both finished clean). `confirm1` and `confirm2` ran alone.

Program: `eden_record_bound_double_lilypad.cpp`, source sha256 `f3db9b7085f5580b7609c143a78786444eed82e757bd17d95dbe8396bded0738`; compiled program sha256 `c9afb015bf3076e9d580b377db65b4cb7282ac84f429839e270523af3207b3aa` (this second value is the one printed in the MERGED files). Same build as the preparation gates: yes.

## `main`: non-square prune (S1) + two-helper collapse (S2)
The builder's own re-check from the raw slice files. The last line holds the program's internal tallies, kept for checkers; what matters there is that every hit tally is 0.
```
PASS the driver's merged verdict is EXCLUDED                                                          
PASS all 6 slices present, contiguous from 0 to 8684434, each processed exactly its range with 0 hits 8684434 sets
PASS same settings and same stored levels in every slice, same fingerprint                            fingerprint 10170580825471857338
PASS the instance is the real 60-bit puzzle with 9 helpers (targets, starts 3 5, limit 10^18)         
PASS no full hit of any kind                                                                          one_step_ok=0 partial_hits=0
PASS every set with two helpers left went through the collapse or the fallback                        417554652 = 417552381 collapsed + 2271 enumerated
PASS last-helper calls = sets with one helper left that were not pruned                               530446
PASS the three case labels add up to the last-helper calls                                            
counters: candidates=4256672 collapsed=417552381 dead_by_groups=0 depth7_generated=688406185 depth7_skipped=270851533 depth8_generated=393956 depth8_skipped=0 full_case1=0 full_case2=0 full_case3=0 full_early=0 hits_path1=0 hits_path2a=0 hits_path2b_alpha=0 hits_path2b_beta=0 k1_case1=226053 k1_case2=304387 k1_case3=6 last_helper_calls=530446 not_collapsed=2271 one_step_ok=0 partial_hits=0 path1_tried=136490 path2a_tried=0 path2b_alpha_tried=0 path2b_beta_tried=1549 path2b_candidates=7022080537 prelast_states_with_hit=0 terminals=8684434 unforced=0
```

## `confirm1`: strong prune + two-helper collapse (does not use S1)
The builder's own re-check from the raw slice files. The last line holds the program's internal tallies, kept for checkers; what matters there is that every hit tally is 0.
```
PASS the driver's merged verdict is EXCLUDED                                                          
PASS all 6 slices present, contiguous from 0 to 8759828, each processed exactly its range with 0 hits 8759828 sets
PASS same settings and same stored levels in every slice, same fingerprint                            fingerprint 10764227051779054293
PASS the instance is the real 60-bit puzzle with 9 helpers (targets, starts 3 5, limit 10^18)         
PASS no full hit of any kind                                                                          one_step_ok=0 partial_hits=0
PASS every set with two helpers left went through the collapse or the fallback                        603167669 = 603165398 collapsed + 2271 enumerated
PASS last-helper calls = sets with one helper left that were not pruned                               530446
PASS the three case labels add up to the last-helper calls                                            
counters: candidates=4256672 collapsed=603165398 dead_by_groups=0 depth7_generated=692338937 depth7_skipped=89171268 depth8_generated=393956 depth8_skipped=0 full_case1=0 full_case2=0 full_case3=0 full_early=0 hits_path1=0 hits_path2a=0 hits_path2b_alpha=0 hits_path2b_beta=0 k1_case1=226053 k1_case2=304387 k1_case3=6 last_helper_calls=530446 not_collapsed=2271 one_step_ok=0 partial_hits=0 path1_tried=136490 path2a_tried=0 path2b_alpha_tried=0 path2b_beta_tried=1549 path2b_candidates=7022080537 prelast_states_with_hit=0 terminals=8759828 unforced=0
```

## `confirm2`: non-square prune, plain enumeration (does not use S2)
The builder's own re-check from the raw slice files. The last line holds the program's internal tallies, kept for checkers; what matters there is that every hit tally is 0.
```
PASS the driver's merged verdict is EXCLUDED                                                          
PASS all 6 slices present, contiguous from 0 to 8684434, each processed exactly its range with 0 hits 8684434 sets
PASS same settings and same stored levels in every slice, same fingerprint                            fingerprint 10170580825471857338
PASS the instance is the real 60-bit puzzle with 9 helpers (targets, starts 3 5, limit 10^18)         
PASS no full hit of any kind                                                                          one_step_ok=0 partial_hits=0
PASS last-helper calls = sets with one helper left that were not pruned                               8638715041
PASS the three case labels add up to the last-helper calls                                            
counters: candidates=4256672 collapsed=0 dead_by_groups=8638184595 depth7_generated=688406185 depth7_skipped=270851533 depth8_generated=44185279819 depth8_skipped=35546564778 full_case1=0 full_case2=0 full_case3=0 full_early=0 hits_path1=0 hits_path2a=0 hits_path2b_alpha=0 hits_path2b_beta=0 k1_case1=226053 k1_case2=304387 k1_case3=8638184601 last_helper_calls=8638715041 not_collapsed=0 one_step_ok=0 partial_hits=0 path1_tried=0 path2a_tried=0 path2b_alpha_tried=0 path2b_beta_tried=0 path2b_candidates=0 prelast_states_with_hit=0 terminals=8684434 unforced=0
```

## Between configurations
```
PASS main and confirm2 searched the same stored sets and the same sets with two helpers left          417554652 sets with two helpers left
PASS the same last-helper candidates survive the group filter in both                                 4256672
```
In plain words: the new rule S1 throws away 185,613,017 sets (with two helpers left) in `main`. `confirm1` does not use S1, searched those sets anyway and found nothing in them, which is what S1 predicts: 11 of 11 later tallies are identical in the two runs (candidates, last_helper_calls, k1_case1, k1_case2, k1_case3, path1_tried, path2a_tried, path2b_candidates, path2b_beta_tried, depth8_generated, not_collapsed). This is an observation; these tallies are not forced to be equal.

## A second checker of the paperwork (`independent/verify_slices_independent.py`, written by another AI worker)
It reads the raw slice files without using the driver's code and demands: 9 helpers, the seven real targets, the solver build of the preparation gates, every slice present with its exact range, zero hits. This checks that the merged EXCLUDED follows from what the solver printed (no slice missing, no hit, same settings, same build). **It does not check that the solver searched correctly.**
```
main      INDEPENDENT VERDICT: EXCLUDED_JUSTIFIED   (260 checks OK, 0 failed)
confirm1  INDEPENDENT VERDICT: EXCLUDED_JUSTIFIED   (260 checks OK, 0 failed)
confirm2  INDEPENDENT VERDICT: EXCLUDED_JUSTIFIED   (260 checks OK, 0 failed)
```

## The separate oracle at full size: a spot check (`oracle_spotcheck16.py`)
The oracle of the 15-instruction work is a slow, simple second program: a plain search over all instruction orders, no shortcut, written by a worker who never saw the solver. It cannot do 9 helpers, but it can decide the LAST THREE helpers from a given set of six. Every sampled set must come back EXCLUDED; the planted controls show it finds a completion when there is one. Size, stated plainly: 238 sets against about 8.7 million stored sets is about 0.003 %. All 238 sets have a largest value of at least 29, the S1 bound for sets with three helpers left, so `main` keeps every one of them at that level; 58 of them also reach 660562, the S1 bound for one helper left. A spot check, not a second proof.
```
PASS control: planted set, expect EXCLUDED           2 sets: {'EXCLUDED': 2}
PASS control: planted set, expect HIT                5 sets: {'HIT': 5}
PASS real targets, random set                      220 sets: {'EXCLUDED': 220}
PASS real targets, structured set                   18 sets: {'EXCLUDED': 18}
sets with real targets whose largest value is at least 660562 (the S1 bound for one helper left): 58 of 238
oracle: exit code 0, 845 s on one thread, question per set: all targets with at most 3 more helpers, values up to 10^18
ORACLE SPOT CHECK AT 16 INSTRUCTIONS: PASS
```

## Full-size rehearsal with a planted puzzle (`run_rehearsal16.sh`)
The same run on a made-up puzzle that is known to have a 16-instruction program (it must be found and the printed program is replayed), and on the same puzzle with one target changed (it must go through every stored set and answer EXCLUDED). Same solver program and settings as the real run.
First rehearsal, 08:34 to 09:32, made with slice driver version 1 (it does not record the program's sha256 in its files). It overlapped the `main` run and its PASS came 19 seconds after `main` had ended:
```
p9_path2a   planted 16-instruction set: merged result HIT; program in slice_000.out.txt replayed here: 16 instructions, 9 helpers, all 7 targets  => OK
p9m_path2a  mutant (target 997002999000000000 -> 997002999000999978): merged result EXCLUDED; 8649814 of 8649814 stored sets processed in 6 slices; 57.0 min; peak memory 1.86 GiB  => OK
REHEARSAL: PASS
```
Repeat with the hardened driver version 2 (the one the real runs used), after the three real runs:
```
p9_path2a   planted 16-instruction set: merged result HIT; program in slice_000.out.txt replayed here: 16 instructions, 9 helpers, all 7 targets  => OK
p9m_path2a  mutant (target 997002999000000000 -> 997002999000999978): merged result EXCLUDED; 8649814 of 8649814 stored sets processed in 6 slices; 39.0 min; peak memory 1.86 GiB  => OK
REHEARSAL: PASS
```

## What each configuration does and does not use
- `main` uses both new lemmas (S1 and S2, `LEMMAS-V3.md`) on top of the reviewed v2 search.
- `confirm1` uses the old strong growth bound instead of S1. An error in S1 would not affect `confirm1`. It still relies on S2, on the old growth bound, on the older lemmas L1 to L5 and on the same program.
- `confirm2` enumerates the second-to-last helper instead of using S2. An error in S2 would not affect `confirm2`. It still relies on S1, on the older lemmas L1 to L5 and on the same program.
- All three share one program for everything else (closure, canonical order, last-helper filter, stored levels) and all three rely on the lemmas L1 to L5 of the 15-instruction work (`../task1/PROOF-SKETCH.md`). No configuration with neither new lemma was run at 9 helpers.

## Limits and order of events
- One implementation of the solver at full size. The separate oracle reaches small puzzles, and at full size only the spot check above. A defect that shows only with 9 helpers and 60-bit numbers in all three configurations would not be caught.
- S1 and S2 are text proofs by the builder. They were attacked by brute force on small instances only. Nothing is machine-checked (no Lean).
- Every reviewer was an AI worker of the same kind as the builder (eight in all: two attacked the lemmas, two reviewed the code, two looked at the slice driver and the run outputs, two audited this report). No human has read the program, the lemmas or this report.
- The two code reviewers read the solver before two safety lines were added to it (safe default depth, memory guard). By the builder's reading those lines cannot change a verdict; all gates were run again on the build that contains them.
- The slice driver was hardened (version 2) after the first rehearsal had started; the real runs used version 2. The `main` run was started at 08:56, while the first rehearsal (started 08:34, finished 09:32) was still running; the oracle spot check also ran during `main`. Both passed. The rehearsal and the spot check are not among the 28 preparation gates.
- The result is a lower bound in the unlimited-register model. It carries over to the 6-register puzzle as a lower bound only, and it says nothing about whether 23 is optimal.

## How to repeat
- In this package: `python verify_saved_evidence.py` (about 15 to 35 seconds, no compiler) checks the saved runs, and `python replay_quick.py OUT_DIR` (a few minutes, needs g++) rebuilds the programs and re-runs the smaller runs; see the front page `README.md`.
- To recompute the three 16-instruction runs from scratch (about 2 hours on 6 threads), work in a COPY of this folder: delete its `real16` folder, build with `g++ -O3 -std=c++17 -static -pthread -o eden_record_bound_double_lilypad.exe eden_record_bound_double_lilypad.cpp`, install the Python package `psutil`, then run `python -B run_16.py all`. Never run it inside the shipped folder: a rebuilt program has another sha256 (the linker stamps the build time), so the driver refuses the shipped `real16` folders. The counters (TOTALS lines of the new MERGED.txt files) are expected to come out the same; this was verified for five small runs, not for the full run.
- Measured here on 6 threads: 35.0 + 20.5 + 59.1 minutes (`main` shared the machine; the pilots had projected 19 + 21 + 56), peak memory under 2 GiB.
- The preparation gates: `PREP-REPORT.md`.
