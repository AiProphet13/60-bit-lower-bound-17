# The 60-bit puzzle: claimed 17 <= L_min <= 23 (computer-assisted, no human review)

**Status: a computer-assisted claim.** The programs, the written arguments, the Lean proofs and the reports in this folder were produced by AI sessions and checked by AI sessions only. No human has reviewed the program or the arguments. **New on 2026-12-25:** the two rules by which the search skips sets (S1 and S2), the last-helper filter (L3) and the step from the real 6-register puzzle to the search are proved in Lean 4 (`lean-s1-s2/`). The search program and its runs are NOT machine-checked, so the bound itself is still not a machine-checked theorem. Read "What this does NOT show" before quoting the bound.

## In one paragraph

Start with the numbers 3 and 5. Each instruction makes one new number from two numbers you already hold (sum, difference, product, or an exact quotient), every number stays between 1 and 10^18, and seven fixed target numbers must each be produced. L_min is the length of the shortest such program. **Upper bound:** a 23-instruction program exists (replayed by a short Python script). **Lower bound:** one C++ program reports that no program with 16 or fewer instructions exists, even if the machine may keep every number it has made. The two pruning rules of its main run are proved in Lean 4; other parts of the argument that the search misses nothing are text only, and the program itself is not verified. So 17 <= L_min <= 23. That is a claim about the output of one program, not a theorem. The 17-to-22 gap is open; a hunt for a 22-instruction program found nothing, which proves nothing.

## The puzzle exactly

* Registers: the real puzzle has 6 registers; two of them start as 3 and 5, the other four are empty. An instruction `[op, i, j, k]` sets register k to (register i) op (register j) with op in `+`, `-`, `*`, exact division; i may equal j; k may overwrite any register.
* Every value, at every step, must be a whole number from 1 to 10^18. A difference is larger minus smaller (never 0 or negative). A quotient must be exact.
* Targets (all seven must be produced by some instruction): 1000000007, 1000000012, 2000000014, 1000000000039, 1000000000044, 288230376151711743 (2^58 - 1), 288230376151711746 (2^58 + 2). None of them is a start value.
* L = 7 + the number of other ("helper") instructions. A program with 16 instructions has 9 helpers.
* Where the puzzle statement comes from is not documented in this folder; the definition is whatever `earlier-pack/verify_witness.py` and `earlier-pack/src/eden_first_hit_input_60bit.txt` implement. It was not compared with any outside source.

## The claim, in two parts

1. **L_min <= 23.** `earlier-pack/witness/elf_record_register_schedule.json` is a 23-instruction program on 6 registers (first target at instruction 9, last at 23). `python earlier-pack/verify_witness.py` replays it with Python integers (standard library, under a second) and prints `VALID`.
2. **L_min >= 17.** The program `task3-double-lilypad/eden_record_bound_double_lilypad.cpp` enumerates every possible choice of the 9 helpers (canonical order, complete levels, exact last-helper filter) in the unlimited-register model, and finds none that works. A "no" in the unlimited-register model is a "no" for the real 6-register puzzle, because every 6-register program is also an unlimited-register program (a repeated value can be dropped). The argument for that, and for why the search is complete, is written in `task1/PROOF-SKETCH.md` (lemmas L1 to L5) and `task3-double-lilypad/LEMMAS-V3.md` (lemmas S1 and S2). These are text proofs that were tested by brute force on small cases. Since 2026-12-25 S1, S2, L3, the direction of L1 that a lower bound needs and the step from 6 registers to the unlimited-register model are also proved in Lean 4 (`lean-s1-s2/`). L2 (every helper on every level is tried, equal sets are merged without loss), L4 and L5 are text only, and no proof assistant has checked the C++ program.

The search was run three times, each time cut into 6 slices (6 threads, peak memory under 2 GiB):

| configuration | what it leaves out or uses | result | stored sets | fingerprint | time | peak memory |
|---|---|---|---|---|---|---|
| `main` | non-square prune (S1) and two-helper collapse (S2) | EXCLUDED | 8,684,434 | 10170580825471857338 | 35.0 min (shared the machine) | 1.84 GiB |
| `confirm1` | strong prune and S2, does not use S1 | EXCLUDED | 8,759,828 | 10764227051779054293 | 20.5 min | 1.80 GiB |
| `confirm2` | non-square prune (S1), plain enumeration, does not use S2 | EXCLUDED | 8,684,434 | 10170580825471857338 | 59.1 min | 1.83 GiB |

All three share the same program (source sha256 `f3db9b7085f5580b7609c143a78786444eed82e757bd17d95dbe8396bded0738`), the same 4,256,672 candidates, and every full-hit tally (`full_*`, `hits_*`, `one_step_ok`, `partial_hits`) is 0 (9 of the stored sets already hold one target, as in the earlier pack; no full hit was found). `confirm1` searched exactly the 185,613,017 extra sets that S1 prunes in `main` and found nothing in them. The full numbers, counter identities and the author's own re-check are in `task3-double-lilypad/RESULT-16.md`; the preparation before the real run (28 gates, planted controls, rehearsals) is in `task3-double-lilypad/PREP-REPORT.md`.

## What else supports the program

None of this proves the program correct; it is the evidence the author collected.

* Same numbers as the earlier pack's programs for 13 and 14 instructions (`earlier-pack/`; a separate code base of the same method, so this is a regression check, not an independent confirmation): states per level and pruned counts equal; for 14 instructions also the 72 candidates and 9 first hits. (For 13 instructions the earlier program counts 12 first-hit candidates and this one reports 0 under its stricter filter, so that one number is not equal.)
* The 15-instruction problem (`task1/`) excluded in three growth-prune settings (36.6 s, 65.0 s, 72.2 s with 8 threads; strong, weak, none) by a program that two AI reviewers checked (about 10 minutes each). The 16-instruction program was also run on the same 15-instruction problem in seven settings (`task3-double-lilypad/prep/final/03-` to `07-`, `prep/crosscheck/`): its strong-prune run equals the reviewed program's run, and the settings agree with each other where they must (same stored sets, same candidates with and without the collapse).
* Differential tests against a separately written oracle (plain memoised search written by another AI worker who never saw the solver): 39,024 small instances for the 15-instruction program and 60,606 for the 16-instruction program (five batches; the first three, 39,024 instances, are the same as for the 15-instruction program), 0 disagreements; all instances are small, none is of the 9-helper size. The oracle and its Python twin were checked by the same author, so they share one reading of the rules.
* Planted controls (made-up puzzles with 60-bit targets and a known solution; the program must find the planted program, and a printed program is replayed by a separate script) and mutants (the same puzzle with one target changed; the program must say EXCLUDED), at small size and in two full-size planted rehearsals.
* An oracle spot check at full size: 238 real six-helper sets (0.0027 % of the 8,684,434 stored sets) were decided by the separate oracle too, and all agree with the solver (EXCLUDED). All 238 have a largest value of at least 29, the S1 bound for sets with three helpers left, so `main` keeps every one of them at that level; 58 of them also reach 660562, the bound for one helper left. It covers the last three helpers only: a smoke test, not a sample of the search space.
* A separate verifier (`task3-double-lilypad/independent/`) that re-derives, from the raw slice output files only, that the merged EXCLUDED follows (259 checks without the compiled program, 260 with it; 0 failed, for each of the three runs). It checks the paperwork of the slices; it does not check that the solver searched correctly.
* 52 distinct mutants of the solver source were made by reviewers and the author; 44 were detected by the tests; 8 survived and were judged equivalent (not proved) by the reviewers and the author, with reasons (`task3-double-lilypad/REVIEW-V3.md`, `MUTCHECK-V3-RESULT.txt`).

## How to check it yourself (three levels)

You need Python 3.8 or newer. The scripts were run on Windows 11 with Python 3.12 and on Ubuntu (WSL2) with Python 3.14. Do not run the lab's own scripts inside this folder unless the text says so: several of them overwrite the saved evidence in place.

**Level A: verify the saved evidence (about 15 to 35 seconds depending on the machine, standard library only, no compiler).**

```
python verify_saved_evidence.py
```

It first checks every file of this folder against `MANIFEST.sha256` (an edited, damaged, missing or extra file fails; if a copy or checkout changed line endings, for example git without this folder's `.gitattributes`, the hashes fail too: keep the files byte for byte). Then it runs the separate verifier on the three saved real runs, checks that each `plan.json` carries the settings named in the table above (and that `plan.out.txt` and the six slice records agree with it), rebuilds each `MERGED.txt` from `plan.json` and the six slice files and requires it to be equal line for line, checks the recorded hashes of the slice files, checks the counter identities inside and between the runs, regenerates `RESULT-16.md`, `PREP-REPORT.md`, the planted-control files and their check result (each is deleted in a temporary copy first, so a generator that writes nothing fails) and requires them to be byte-identical, re-checks the rehearsals, and runs the verifier's own damaged-copy test. It only reads this folder (everything that writes runs in a temporary copy that is deleted). It ends with `VERIFY SAVED EVIDENCE: PASS (0 check(s) failed)` and exits 0, or says FAIL and exits 1. What it does not do: redo the search, or tell a forged but internally consistent copy from the real folder (compare `MANIFEST.sha256`, or the git commit, with the copy its author published). Files that neither Level A nor Level B re-derives rest on `MANIFEST.sha256` alone, for example the `progress.log` and `*.err.txt` files, `prep/final/09-slices-nh8-driver-v1/`, `prep/pilot-*`, `prep/oracle16/`, `prep/crosscheck/RESULT.txt`, the summaries in `task1/difftest/`, the inputs of `task1/controls/`, `run_slices.py`, `verify_real_run.py` and the prose files (`LEMMAS-V3.md`, the review notes, this README). Do not run `task3-double-lilypad/independent/teeth.py` inside this folder: it deletes and recreates a `teeth` folder next to itself (Level A runs it in a temporary copy).

**Level B: rebuild the programs and re-run the smaller runs (3.5 to 5 minutes on 6 to 8 cores, measured; slower with fewer cores).**

```
python replay_quick.py OUT_DIR
```

`OUT_DIR` must not exist or must be empty, and must be outside this folder; everything is written there (never into this folder). You need g++ (C++17, 64-bit; the code uses `unsigned __int128`), about 5 GiB of free memory, and for two steps the Python package `psutil` (`pip install psutil`; without it those two steps are reported as SKIPPED and the exit code is 4, never PASS). It builds the five C++ programs once (static on Windows, dynamic elsewhere), re-runs the 13-, 14- and 15-instruction problems, the reviewed 15-instruction program, five planted 16-instruction controls, the slice driver's 20-case self-test, a 5-slice run with the separate verifier and the earlier pack's programs, and requires every counter, fingerprint and verdict to equal the saved output (only running times and thread counts are masked). `python replay_quick.py --list` prints the plan (no OUT_DIR needed); `python replay_quick.py --teeth` checks that the comparison logic refuses damaged copies of saved files. A complete run ends with `ALL PASS` and exit code 0; a run restricted with `--only` or `--skip-slices` ends with `SUBSET ONLY` and exit code 4, and a `--only` that matches nothing fails. What it does not do: re-run the three 16-instruction runs.

**Level C: recompute the three 16-instruction runs from scratch (about 2 hours on 6 threads, under 2 GiB).** Work in a COPY of `task3-double-lilypad/`, never inside this folder:

```
cp -r task3-double-lilypad recompute        (any copy method)
cd recompute
rm -r real16                                (the copy's saved runs; run_16.py would otherwise try to resume them)
g++ -O3 -std=c++17 -static -pthread -o eden_record_bound_double_lilypad.exe eden_record_bound_double_lilypad.cpp
pip install psutil
python -B run_16.py all
```

It prints one `VERDICT` line per configuration and exits 0 only if all three say EXCLUDED. The file name must end in `.exe` on every system (the scripts look for that name). The program's sha256 will differ from the recorded `c9afb015...`: the recorded program was built on Windows with MSYS2 g++ 16.1.0, and a fresh build of the shipped source on that same toolchain differs from it in exactly 6 bytes (the PE link timestamp and checksum; with those two fields zeroed, both have sha256 `584a22e75cc8fab3444da70e18b17152ae19e81a1b1b55c58c41fd5f97db1b8e`, checked on the author's machine; other compilers were not checked). For that reason the shipped `real16` folders cannot be resumed with a rebuilt program, and a call of `run_16.py` in the shipped folder with a rebuilt program renames `real16/main/MERGED.txt` to `MERGED.previous.txt` before it refuses. The counters in the new `MERGED.txt` files are expected to equal the shipped ones apart from times and the program hash; the author verified that only for five small runs (the Level B steps do the same for more), not for the full run. Level C was not repeated for this package.

**The Lean proofs (under a minute once Lean is installed).**

```
python lean-s1-s2/check.py
```

You need Lean 4.36.0-rc1, the version named in `lean-s1-s2/lean-toolchain` (the Lean installer `elan` fetches it). The script lets Lean check the file, shows that the 22 final theorems rest only on Lean's three standard axioms, lets a second kernel check them again, and compares the runnable definitions with a separate Python version on small cases. It writes nothing into this folder. What it cannot do: tell whether the statements say what the text says; `lean-s1-s2/STATEMENTS-VS-TEXT.md` puts them side by side.

## What this does NOT show

* **No formal proof of the bound, no human review.** The lower bound is computer-assisted: an exhaustive search by one program plus arguments that the search is complete. S1, S2, L3 and the step from the real puzzle are proved in Lean 4; the other arguments are text, and neither the program nor its runs are verified. What Lean proves about the bound is only this: IF no choice of 9 helpers works, THEN every program has at least 17 instructions. The IF is what the C++ program reports. The program, the arguments and the Lean proofs were written by AI sessions and reviewed by AI sessions of the same model family (see "Review status").
* **One implementation at full size.** All three configurations share one program and the lemmas L1 to L3 and L5, so a defect that shows only with 9 helpers and 60-bit numbers, in all three, would not be caught. The separate oracle decides only small puzzles; at full size it covered 0.0027 % of the stored sets (last three helpers only).
* **Which lemma each configuration needs.** `main` uses S1 and S2; `confirm1` uses the older growth bound (L4) and S2 but not S1; `confirm2` uses S1 but not S2. S1 and S2 were text proofs by an AI; both are now also proved in Lean 4, by an AI. That the C++ code applies them as stated was checked by reading and by tests, not by a proof. No run without both S1 and S2 exists at 9 helpers (it would take hours).
* **The separate verifier is paperwork.** It checks that the merged verdict follows from the printed slice files, not that the search was right.
* **The puzzle is this exact puzzle:** start {3, 5}; operations `+ - * /`; every value 1 to 10^18; the seven targets above; 6 registers for the witness. The lower bound is claimed (computer-assisted, not proved) for the unlimited-register model and carries over only as a lower bound.
* **The upper bound 23 is not shown to be optimal.** The hunt for 22 or fewer (`task2/`) is local and heuristic: best found 23, 0 successes; nearly all windows of 6 and 7 timed out (1 of 20 windows of size 6 finished). The gap 17 to 22 is open. Nothing is claimed for 18 or more; `task3-double-lilypad/prep/pilot-nh10-main/` is a 0.1 % timing pilot of the 17-instruction question (10 helpers: projected about 44 hours, no verdict).
* **Reproduction.** The results were produced on one Windows 11 machine (g++ 16.1.0 from MSYS2, `-O3 -std=c++17 -static -pthread`, 6 to 8 threads, Python 3.12). A rebuild reproduced the counters of five small runs exactly; on Ubuntu (WSL2, g++ 15.2.0) the Level B steps that do not need psutil gave the same counters as the saved Windows outputs. The full 16-instruction run was not repeated on another machine.
* **Novelty was not checked** against the literature. No record, prize or OEIS claim is made.
* **The raw reviewer reports and the first-run histories are not in this folder.** The first failures of two control checks are recorded only in files that were later superseded (see "Known slips"); their cause is not recorded.

## Review status

| what | who | what they did | what they did not do |
|---|---|---|---|
| 15-instruction step (`notes/REVIEW.md`) | 2 AI reviewers, about 10 minutes each | one brute-forced the argument without reading the C++ (42,475 last-helper cases and 838,408 canonical-form cases, 0 counterexamples); one read the whole source and made 36 single-line mutants (27 killed, 5 equivalent, 4 exposed thin tests that were then killed after the author added tests) | the oracle was written by a third worker and checked 400/400 and 200/200 against a Python twin by the same author |
| 16-instruction step (`task3-double-lilypad/REVIEW-V3.md`) | 8 AI workers | 2 brute-forced the lemmas (S1: 22,383 checks, S2: 23,487 cases, 0 violations; deliberately wrong variants failed); 2 read the code and mutated it (22 + 22 mutants, no fatal or serious defect); 2 attacked the slice driver and wrote the separate verifier; 2 audited the final report (one wrong number found and fixed) | only 4 of the 8 looked at the mathematics or the program; the other 4 looked at paperwork. "Eight reviewers" would overstate it |
| 22-hunt (`task2/`) | none | written by an AI worker; positive controls only | not reviewed |
| Not reviewed by anyone else | | two safety lines added after the code review (default stored depth 6, `--max-states`), thread safety (read, not race-tested), the streaming cross-checks (no proof text), the first rehearsal (driver version 1) | |
| Lean proofs (`lean-s1-s2/`, added 2026-12-25) | 2 AI readers, separate from the session that wrote them | one compared the setting, S1, L1 and the 6-register step with the text and tried to refute S1 (381,423 random small cases in its own Python model, 0 violations); one read all final statements beside the text and tried to fool the check script. Wrong or too strong sentences on the two pages and weak spots in the script were found and repaired; no wrong theorem was found | S2 and L3 were read, not attacked in the same way; nobody proved that the C++ code does what the Lean statements say; the repaired pages were not read again by the two readers |
| This package (privacy, wording, replay scripts) | AI workers | read-only analysis and three rounds of separate AI review of this folder before it was released | they checked the package's statements, privacy and replay, not the mathematics, and are not reviewers of the bound |

There is no human review, no other model family, no outside review and no formal verification of the program or of its runs.

## Where things are

| path | what it is |
|---|---|
| `README.md` | this front page (the claim as of this release) |
| `LAB-REPORT.md` | the lab report of the two steps (15 -> 16 and 16 -> 17), kept as written; some sentences describe the state of the lab at the time |
| `verify_saved_evidence.py`, `replay_quick.py` | replay levels A and B (new for this package) |
| `MANIFEST.sha256`, `.gitattributes` | sha256 of every file in this folder except the manifest itself; `* -text` keeps every file byte for byte (the saved outputs contain Windows line ends and are hashed) |
| `CHANGES-FROM-LAB-FILES.md` | exactly what differs from the author's working files: omitted files, path scrubs, wording edits, with sha256 before and after |
| `earlier-pack/` | the earlier sealed pack: the puzzle in code (`verify_witness.py`, `src/eden_first_hit_input_60bit.txt`), the 23-instruction witness, three small C++ programs with their expected outputs (first target, 13- and 14-instruction exclusions), and `replay_60bit.py` (6 checks, 30 to 60 seconds, needs g++). Unchanged byte for byte except its `MANIFEST.sha256`, which has one added line for `replay_60bit.py`. Its own README still says `15 <= L_min <= 23`, "no licence" and calls itself a "record" with "new work" still to do; this front page supersedes those statements: this folder claims no record and no novelty. |
| `task1/` | the 15-instruction exclusion: solver `eden_record_bound15_lilypad.cpp`, `PROOF-SKETCH.md` (lemmas L1 to L5), `run_all_final.sh`, `final/` (outputs of the final build; `03-`, `04-` and `09-REAL-15-*.out.txt` are the three real runs), `final-run1-before-review-guards/` (the same five runs before three safety guards were added: same counts, a complete second output set, not the final one), `controls/`, `difftest/` (generator, mutation re-check, summaries), `oracle/` (the sources of the separately written oracle) |
| `task2/` | the hunt for 22 or fewer instructions (`hunt_22.cpp`, `RESULT.md`, logs) |
| `task3-double-lilypad/` | the 16-instruction exclusion: solver `.cpp`, `run_16.py`, `run_slices.py` (slice driver version 2), `real16/{main,confirm1,confirm2}/` (the three real runs, raw slice outputs and merged verdicts), `RESULT-16.md`, `PREP-REPORT.md`, `LEMMAS-V3.md` (S1, S2), `REVIEW-V3.md`, `independent/` (the separate verifier and its damaged-copy test), `controls16/`, `prep/` (the 28 preparation gates, rehearsals, cross-checks, pilots) |
| `lean-s1-s2/` | added on 2026-12-25: the Lean 4 proofs of S1, S2, L3, one direction of L1 and the step from the 6-register puzzle (`DoubleLilyPad.lean`, imports nothing), `README.md` in plain words, `STATEMENTS-VS-TEXT.md` (every final theorem beside the text), `check.py` (one command), `CHECK-RESULT.txt` (its last result), `text_model.py` (the setting in Python) |
| `notes/REVIEW.md` | the two reviews of the 15-instruction step |

No compiled programs and no raw differential-test batch outputs are included (see `CHANGES-FROM-LAB-FILES.md`).

## Words used in the lab texts

* **lab**: the author's working folder where this was produced. **builder**: the AI session that wrote the solver, the lemma proofs and the reports. **worker**: another AI session with its own scratch folder. **owner**: the person who directed the work. First-person sentences ("I added ...") in the lab texts are the builder's.
* **pack / earlier pack**: the sealed research pack in `earlier-pack/`. **task text / Task 1 / Task 2**: the assignment wording given to the AI workers; it is not part of this folder. **hand-over files / copies sent for outside reading**: copies that went to an AI reader outside the author's own sessions; no review result from that reader is part of this folder and none is claimed. **EDEN / PRIME_EDEN_Full_Stack_Turnaround**: the author's own project name and the name of the earlier research pack mentioned in `earlier-pack/README.md`; they have no meaning for the mathematics. **elf / OPTIMAL_FIXED_DAG**: names inside the witness file of the earlier pack (the status only says that for this fixed instruction list 2 to 5 registers are impossible and 6 work; it does not say that 23 is minimal).
* **lilypad / double lilypad**: nicknames of the 15- and 16-instruction helper-search programs (`task1/`, `task3-double-lilypad/`); they have no mathematical meaning. The file-name prefix `eden_` is a project prefix and cannot be renamed because file names appear inside hashed logs. **atlas**: the name of a catalogue entry for a second known 23-instruction program that the hunt used for instruction orders; that program is not included.
* **computer-assisted**: an exhaustive search by a program plus written arguments that the search is complete. **machine-checked**: verified by a proof assistant such as Lean; here only the theorems in `lean-s1-s2/` are. **independent** (in some lab texts, for example `PREP-REPORT.md`, `REVIEW-V3.md`, `oracle_spotcheck16.py`): written separately by another AI session of the same kind; it does not mean independent of the model family or of the author's reading of the rules.
* **helper**: a non-target instruction. **stored sets / level**: all sets of the first 6 helpers that the program then has to finish. **prune**: a rule that drops sets whose numbers are too small to reach the targets (S1 is the new sharper rule, "strong" the older one, "weak" the earliest). **collapse (S2)**: a shortcut that finds the last two helpers directly. **slice**: one of the 6 parts the work was cut into. **fingerprint**: a 64-bit hash of the list of stored sets (equal hashes mean the same sets unless there is a collision). **EXCLUDED / HIT**: no program found / a program found. **candidates**: sets that survive the last-helper filter.
* **planted control**: a made-up puzzle built to have a solution. **mutant**: the same puzzle with one target changed so that it has none, or a one-line change of the solver source. **teeth / teeth check**: a test that the checker itself can fail (it must refuse damaged inputs). **gate**: one of the 28 preparation checks. **driver version 1 / 2**: the slice driver before and after its hardening.

## Known slips in the lab texts (listed, not edited)

* The lab texts were written before the Lean proofs of 2026-12-25. They still say that S1 and S2 are text proofs and that nothing is machine-checked (`LAB-REPORT.md`, `task1/PROOF-SKETCH.md`, `task3-double-lilypad/RESULT-16.md`, `PREP-REPORT.md`, `REVIEW-V3.md`, and the first lines of the solver sources). For S1, S2, L3 and one direction of L1 the folder `lean-s1-s2/` supersedes that; for the programs and their runs it is still true.
* The stored verifier outputs and `RESULT-16.md` say "260 checks OK"; one of the 260 compares the sha256 of the author's compiled program, so a reader without that program gets 259 OK (Level A checks 259).
* `task3-double-lilypad/independent/README.md` and `REVIEW-V3.md` say "34 deliberately damaged copies"; `teeth.py` has 32 damaged copies plus the untouched one (33 cases).
* `task1/difftest/DIFFTEST-RESULT-run1.txt` (11,256 instances) and `-run2-tall.txt` (15,899) are first-run numbers; the totals used in the reports (11,263 + 15,905 + 11,856 = 39,024) are in `task1/final/07-`, `08-`, `10-`. `task1/controls/CONTROLS-RESULT.txt` is a first run that ended with `TEETH CHECK: FAIL`; `task1/final/06-CONTROLS-RESULT.txt` (PASS) came after the planted-set generator was changed. In the 16-instruction step `prep/final/00-time-part1.txt` line 13 records `controls rc=1` (the first control check failed and was re-run; `prep/final/11-CONTROLS-RESULT.txt` ends with PASS). The cause of either first failure is not recorded.
* `notes/REVIEW.md` says 5 equivalent mutants survived but lists four.
* `PREP-REPORT.md` says `run_prep_final.sh` repeats the gates in about 25 minutes; that is true only when its two parts run at the same time (about 35 minutes one after the other).
* Pilot projections appear as 18 / 21 / 55 minutes (without slice rebuilds) and as 19 / 21 / 56 (with); both come from the pilot files.
* The texts say "on 8 cores"; the files record `threads=8`. `task1/run_all_final.sh` says about 11 minutes (measured 8 min 43 s) and does not build `task1/oracle/oracle_small.exe`, which `difftest.py` needs.
* `RESULT-16.md` says all three configurations rely on the older lemmas L1 to L5; `main` and `confirm2` use S1 instead of the older growth bound L4, so L4 matters only for `confirm1`.
* The shell scripts call `py -3.12` (the Windows launcher), the scripts look for programs named `*.exe` on every system, and `run_16.py` / `run_slices.py` need `psutil`; `run_prep_final.sh` needs the scratch folder as its second argument.
* `task2/run_full.log` was produced by an earlier version of `hunt_22.cpp` (before its `argc > 5` mode was added).
* `LAB-REPORT.md` says `task1/run_all_final.sh` repeats everything "in about 9 minutes" (the script header says 11, measured 8 min 43 s) and that the earlier pack "was not touched" (its `MANIFEST.sha256` has one added line, see above); `earlier-pack/REPLAY_RESULT.md` says "sha256 of 9 files" while the shipped manifest now lists 10 (the replay reports 10).
* The separate verifier prints informational lines `collapsed+not_collapsed=... processed=...  (DIFFERENT)` for every slice; they compare two different quantities, never fail, and are not part of its 259 checks.
* The `.sh` scripts are started with `sh` (Git Bash on Windows), for example `sh task1/run_all_final.sh`; git on Windows does not keep an executable bit.
* `task3-double-lilypad/check_rehearsal16.py` reads only `MERGED.txt` and `plan.json` of the mutant rehearsal run, not its slice files, although its comment says so; Level A checks the slice files of the three real runs, not those of the mutant rehearsals.
* The solver does not validate its input files: a damaged control file crashes it (on Windows with exit code 3221226505) and the Level B step reports FAIL.

## What was changed from the lab files

Everything except the files listed in `CHANGES-FROM-LAB-FILES.md` is byte-identical to the author's working files. The changes are: omitted compiled programs and raw batch outputs; absolute paths of the author's machine replaced by placeholders in 23 files; a scratch-folder constant in `task1/difftest/mutcheck.py` replaced by an environment variable; and wording that was only true in the lab (sentences about what was published, hand-over folders, "the owner's word") rewritten, in `RESULT-16.md` and `PREP-REPORT.md` also in the generator scripts so that regenerating them gives the shipped bytes (Level A checks this). A few sentences that made the texts depend on files that are not here ("task text", "the first note", "independent" for things that are only separate) were made self-contained or toned down in `LAB-REPORT.md`, `task1/PROOF-SKETCH.md`, `task3-double-lilypad/LEMMAS-V3.md` and `notes/REVIEW.md`; one sentence of `task1/PROOF-SKETCH.md` that overstated an equality was corrected. The folder `lean-s1-s2/` was added on 2026-12-25; only this page, the title line of `LEMMAS-V3.md`, the change page and the file list changed with it. Details, with sha256 before and after: `CHANGES-FROM-LAB-FILES.md`.

## Licence and authorship

MIT licence, see `LICENSE` (copyright line: the author's GitHub handle, `AiProphet13`). No other author name or contact is given in this folder. The licence says nothing about the correctness of anything in this folder (see "What this does NOT show"). `earlier-pack/README.md` still says that no licence has been chosen: it is the sealed original and `LICENSE` supersedes that sentence.
