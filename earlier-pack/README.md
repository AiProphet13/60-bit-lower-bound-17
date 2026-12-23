# 60-bit record: 15 <= L_min <= 23 (computer-assisted, replayed locally)

**Status:** computer-assisted results, reproduced from the sources in this folder with `python replay_60bit.py OUT_DIR` (6 checks, about 35 seconds). It is NOT a machine-checked proof. No outside human review, no novelty check, no competition submission and no prize claim.

## The puzzle
Two of six registers start with the numbers 3 and 5. An instruction `[op, i, j, k]` sets register k to (register i op register j), where op is `+`, `-`, `*` or an exact division. Every value must stay between 1 and 10^18. The goal is to have produced all seven targets 1000000007, 1000000012, 2000000014, 1000000000039, 1000000000044, 288230376151711743 (2^58 - 1) and 288230376151711746 (2^58 + 2) with as few instructions as possible. L_min is that fewest number of instructions.

## What is shown
| claim | how | result here |
|---|---|---|
| L_min <= 23 | `witness/elf_record_register_schedule.json`: a 23-instruction program on 6 registers, replayed by `verify_witness.py` (own code, Python standard library only) | valid; the first target appears at instruction 9, the last at instruction 23 |
| no target can be produced before instruction 7, so L >= 13 | `src/eden_first_hit_all.cpp`, exact search in a relaxed model | `exact`, 114,251 visits |
| no 13-instruction program exists | `src/eden_record_bound.cpp` | EXCLUDED: 178,596 terminal states, 12 first-hit candidates, 0 full hits |
| no 14-instruction program exists | `src/eden_record_bound14_cluster.cpp` | EXCLUDED: 6,622,729 terminal states, 72 candidates, 0 full hits |

Together: **15 <= L_min <= 23**. The exclusions are made in a relaxed model (unlimited register values): a program that is legal with six registers is also legal in the relaxed model, so excluding every program there excludes it in the real puzzle too.

## Replay
```
python replay_60bit.py OUT_DIR
```
Needs Python 3.8+ and g++ with static linking (`g++ -O3 -std=c++17 -static`). `OUT_DIR` must be new or empty; the replay writes only there. Checks: (0) sha256 of all files against `MANIFEST.sha256`, (1) the witness, (2) build the three programs, (3) run them and compare with `expected/` (running times are ignored). The last result is in `REPLAY_RESULT.md`.

## Limits (plain words)
* This shows reproducibility, not an independent proof. The three programs and the witness are the research pack's own files, byte for byte; the replay shows they give the recorded numbers. The exclusions rest on the pack's own written arguments (the first-hit bound L >= m + d - 1, "exactly six helper values before the first target", inverse-operand pruning). The pack states cross-checks (1,200 small cases for the cluster filter, 320 first-hit cases against a tiny breadth-first search); they are not in this folder and were not re-run.
* The exclusions are only as sound as the pruning logic inside the three `.cpp` files (the first-hit bound, the cluster filter, the inverse-operand sets); beyond a careful reading it has had no independent review.
* The witness file carries the label `OPTIMAL_FIXED_DAG` and a `trials` list: they refer to a register-count search for this fixed instruction list (2 to 5 registers do not work, 6 do), not to the minimal length, which is open (15..23).
* Nothing here improves the record. The gap 15..23 is open: a 22-instruction program, or a proof of L >= 16, would be new work.
* The first-hit program stops at a visit cap of 160,000 per depth and then prints `budget` instead of `exact`; the cap was not reached.
* Provenance: the research pack `PRIME_EDEN_Full_Stack_Turnaround` (checkpoint dated 2026-12-19, written with AI tools). No license has been chosen yet.
