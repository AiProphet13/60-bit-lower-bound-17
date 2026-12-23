# make_prep_report.py - writes PREP-REPORT.md from the result files (prep/final/SUMMARY.txt, the controls result, the
# mutant result, the rehearsal results). It reads files only.
# (Wording revised after an independent audit of the report, 2026-12-23: REVIEW-V3.md section 6.)
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
F = HERE / "prep" / "final"


def rd(p):
    p = Path(p)
    return p.read_text(errors="replace").rstrip("\n") if p.exists() else "(not there yet)"


def pilot(tag):
    p = HERE / "prep" / tag / "PILOT.json"
    return json.loads(p.read_text()) if p.exists() else None


sha_src = hashlib.sha256((HERE / "eden_record_bound_double_lilypad.cpp").read_bytes()).hexdigest()
pm, p1, p2 = pilot("pilot-main"), pilot("pilot-strong-two"), pilot("pilot-ns-plain")
summary = rd(F / "SUMMARY.txt")
ready = "ALL GATES HOLD" in summary
ngates = sum(1 for ln in summary.splitlines() if ln.startswith("PASS "))
started = (HERE / "real16" / "main" / "plan.json").exists()
L = []
A = L.append
A("# 16-instruction exclusion for the 60-bit puzzle: the PREPARATION (2026-12-23, lab)")
A("")
if started:
    A("**State: %s. This file is the preparation record. The real run was started on 2026-12-23 at 08:56 and has a result: `RESULT-16.md`. "
      "The full-size rehearsal and the oracle spot check finished after the `main` run had started; they are not among the gates.**" % (("all %d preparation gates hold" % ngates) if ready else "a gate failed, see below"))
else:
    A("**State: %s. The real 16-instruction run has NOT been started; it waits for a go-ahead.**" % (("all %d preparation gates hold" % ngates) if ready else "NOT ready: a gate failed, see below"))
A("")
A("Lab work, computer-assisted, AI-reviewed only. Before the run the bound was 16 <= L_min <= 23.")
A("")
A("## The run that was prepared (it has been run since: see `RESULT-16.md`)" if started else "## The run that is waiting")
A("- Question: is there a program with at most 16 instructions (9 helpers + the 7 targets) in the model with unlimited registers? If every configuration answers no, the lower bound moves from 16 to 17.")
if pm:
    A("- Command, from this folder: `py -3.12 -B run_16.py main`. Estimate from a 1%% pilot (%d of %d stored sets in %.0f s): about **%.0f minutes on 6 threads** (%.0f without the six level rebuilds of the sliced run), **peak memory %.1f GiB**. Six slices, resumable, memory watchdog at 10 GiB."
      % (pm["terminals_sampled"], pm["terminals_total"], pm["wall_s"], pm["projected_with_slices_min"], pm["projected_full_run_min"], pm["peak_ram_gib"]))
if p1 and p2:
    A("- Two confirmations that each leave out one of the new lemmas: `run_16.py confirm1` (strong prune + collapse, does not use S1: estimated %.0f minutes) and `run_16.py confirm2` (non-square prune, no collapse, does not use S2: estimated %.0f minutes). `run_16.py all` runs the three one after the other."
      % (p1["projected_with_slices_min"], p2["projected_with_slices_min"]))
if started:
    A("- Measured afterwards: 35.0, 20.5 and 59.1 minutes. `main` took longer than its estimate because it shared the machine with the first rehearsal and the oracle spot check.")
A("- A configuration with neither new lemma (the plain v2 search) was not measured at 9 helpers; from the 15-instruction ratios it would take hours.")
A("- The pilots give time and memory only. They are 1% samples and carry no verdict.")
A("")
A("## What is new in the program (v3)")
A("`eden_record_bound_double_lilypad.cpp` (source sha256 `%s`) is the reviewed v2 search plus three things. S1 and S2 have text proofs in `LEMMAS-V3.md` (by the builder, not machine-checked, attacked by brute force on small instances only). Streaming has no proof text; it is checked by the stored-versus-streamed cross-checks among the gates." % sha_src)
A("1. **S1, non-square growth bound.** No target is a perfect square, so a target-free set with r helpers left needs (largest value)^(2^(r-1)) >= 660562. Thresholds for the 60-bit set: 660562 / 813 / 29 with one / two / three helpers left (the old bound gave 23171 / 153 / 13).")
A("2. **S2, two-helper collapse.** With two helpers left, no target present and all three target groups forcing, the last two helpers are found by three exact paths instead of trying every first helper. Otherwise the program enumerates as before.")
A("3. **Streaming.** Levels 0..6 are stored and deduplicated; deeper levels are expanded inside the worker threads and never stored. Slices (`--range`) make the run resumable.")
A("")
A("## Gates (%d; one solver build; `run_prep_final.sh` repeats them in about 25 minutes, `summary_v3.py` reads the outputs)" % ngates)
A("```")
A(summary)
A("```")
A("")
A("## Planted controls (`controls16/`)")
A("```")
A(rd(HERE / "controls16" / "CONTROLS16-RESULT.txt"))
A("```")
A("")
A("## Extra mutants (`mutcheck_v3.py`)")
A("```")
A(rd(HERE / "MUTCHECK-V3-RESULT.txt"))
A("```")
A("")
A("## Full-size rehearsal with a planted 16-instruction set (`run_rehearsal16.sh`)")
A("Same solver program and settings as the real run, but with planted targets: one set that has a known 16-instruction program (must answer HIT with a valid program) and the same set with one target moved (must go through every stored set and answer EXCLUDED). The rehearsal is not one of the gates.")
r1, r2 = HERE / "prep" / "rehearsal" / "REHEARSAL-RESULT.txt", HERE / "prep" / "rehearsal-v2" / "REHEARSAL-RESULT.txt"
A("First rehearsal (08:34 to 09:32), made with slice driver version 1, which does not record the program's sha256 in its files. It was still running when the real `main` run was started at 08:56 and ended 19 seconds after it:")
A("```")
A(rd(r1) if r1.exists() else "not finished when this report was written")
A("```")
if r2.exists():
    A("Repeat with the hardened slice driver version 2 (the one the real runs used), after the three real runs:")
    A("```")
    A(rd(r2))
    A("```")
else:
    A("A repeat with the hardened slice driver version 2 had not finished when this report was written.")
A("")
A("## One incident during the preparation")
A("A control run at 9 helpers used the program's old default (levels 0..7 stored) and reached 11 GiB of memory after 5 minutes. I stopped it; nothing else was affected. The program now stores level 6 at most by default for 9 and 10 helpers, and stops by itself (exit code 3, no verdict) if a stored level would exceed 40 million sets. All gates above were run again on the build that has these two lines.")
A("")
A("## Limits")
A("- One implementation at full size. The independent oracle reaches small puzzles; at full size it was only used for a spot check of 238 six-helper sets (last three helpers), see `RESULT-16.md`. A defect that shows only with 9 helpers and 60-bit numbers in every configuration would not be caught.")
A("- S1 and S2 are text proofs attacked by brute force on small instances; nothing is machine-checked (no Lean).")
A("- All reviewers were AI workers of the same kind as the builder; no human has read the program or the lemmas. The two code reviewers read the source before the two safety lines were added.")
A("- The result is a lower bound in the unlimited-register model (it carries over to the 6-register puzzle as a lower bound). It says nothing about whether 23 is optimal.")
A("")
A("## Files")
A("- `eden_record_bound_double_lilypad.cpp` the program; `LEMMAS-V3.md` the two lemmas; `REVIEW-V3.md` the reviews")
A("- `run_16.py` the real run; `run_slices.py` the resumable driver (version 2, hardened after an independent attack: `REVIEW-V3.md` section 5; `test_run_slices.py` its 20 attack cases); `run_rehearsal16.sh`, `check_rehearsal16.py`")
A("- `run_prep_final.sh`, `summary_v3.py`, `prep_crosscheck.sh`, `compare_weighted.py`, `mutcheck_v3.py`")
A("- after the run: `RESULT-16.md` (written by `make_result_report.py`), `verify_real_run.py`, `independent/` (another worker's verifier), `oracle_spotcheck16.py`, `real16/` (raw slices of the three runs)")
A("- `controls16/` planted sets (`make_planted16.py`, `run_controls16.py`, `check_controls16.py`)")
A("- `prep/final/` every output of the gates; `prep/pilot-main`, `prep/pilot-strong-two`, `prep/pilot-ns-plain` (each with `PILOT.json`); `prep/crosscheck/`")
(HERE / "PREP-REPORT.md").write_bytes(("\n".join(L) + "\n").encode("utf-8"))
print("PREP-REPORT.md written (%d lines); gates=%d ready=%s" % (len(L), ngates, ready))
