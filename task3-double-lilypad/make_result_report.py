# make_result_report.py - reads real16/<configuration>/ (written by run_16.py) and writes RESULT-16.md.
# It reads files only. For every configuration that has finished it repeats, from the raw slice files, the conditions
# under which a merged EXCLUDED is allowed, and checks counter identities that must hold inside one run and between
# runs. A configuration that has not finished is reported as "not finished"; nothing is concluded from it.
# (Wording revised after an independent audit of the report, 2026-12-23: REVIEW-V3.md section 6.)
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEST = len(sys.argv) > 2 and sys.argv[1] == "--test-dir"       # plumbing test on another folder: prints only, writes no report
R = Path(sys.argv[2]) if TEST else HERE / "real16"
CONFIGS = [("main", "non-square prune (S1) + two-helper collapse (S2)", True),
           ("confirm1", "strong prune + two-helper collapse (does not use S1)", True),
           ("confirm2", "non-square prune, plain enumeration (does not use S2)", False)]
REAL_T = [1000000007, 1000000012, 2000000014, 1000000000039, 1000000000044, 2 ** 58 - 1, 2 ** 58 + 2]


def kv(ln):
    return {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", ln or "")}


def first(txt, tag):
    for ln in txt.splitlines():
        if ln.startswith(tag + " "):
            return ln
    return ""


def audit(name, two):
    d = R / name
    res = dict(name=name, state="not started", checks=[], tot={}, wall=0.0, peak=0.0, total=None)
    if not (d / "plan.json").exists():
        return res
    plan = json.loads((d / "plan.json").read_text())
    N, nsl, fp = plan["total"], plan["nslices"], plan["fingerprint"]
    res["total"] = N
    bounds = [(i * N // nsl, (i + 1) * N // nsl) for i in range(nsl)]
    tot, heads, lvls, done, hit = {}, set(), set(), 0, False
    for i, (lo, hi) in enumerate(bounds):
        f = d / ("slice_%03d.out.txt" % i)
        if not f.exists():
            continue
        txt = f.read_text()
        r = first(txt, "RESULT")
        if " HIT" in r:
            hit = True
        m = re.search(r"PARTIAL_NO_CLAIM range=(\d+)-(\d+) of=(\d+) processed=(\d+) full_hits=(\d+) fingerprint=(\d+)", r)
        if not m or tuple(int(x) for x in m.groups()) != (lo, hi, N, hi - lo, 0, fp):
            continue
        done += 1
        for k, v in kv(first(txt, "COUNTERS")).items():
            tot[k] = tot.get(k, 0) + v
        tot["terminals"] = tot.get("terminals", 0) + kv(first(txt, "TERMINALS")).get("processed", 0)
        heads.add(re.sub(r" threads=\d+", "", first(txt, "INSTANCE")))
        lvls.add(first(txt, "LEVELS"))
        mf = d / ("slice_%03d.meta.json" % i)
        if mf.exists():
            mm = json.loads(mf.read_text())
            res["wall"] += mm.get("wall_s", 0.0)
            res["peak"] = max(res["peak"], mm.get("peak_gib", 0.0))
        err = d / ("slice_%03d.err.txt" % i)
        if err.exists() and re.search(r"^(FAIL|STOP)", err.read_text(errors="replace"), re.M):
            res["checks"].append(("no FAIL or STOP line in the slice logs", False, "slice %d" % (i + 1)))
    res["tot"] = tot
    if hit:
        res["state"] = "HIT"
        return res
    if done < nsl:
        res["state"] = "not finished (%d of %d slices)" % (done, nsl)
        return res
    merged = (d / "MERGED.txt").read_text() if (d / "MERGED.txt").exists() else ""
    C = res["checks"]
    C.append(("the driver's merged verdict is EXCLUDED", "MERGED RESULT: EXCLUDED" in merged, ""))
    C.append(("all %d slices present, contiguous from 0 to %d, each processed exactly its range with 0 hits" % (nsl, N), done == nsl and bounds[0][0] == 0 and bounds[-1][1] == N and tot.get("terminals") == N, "%d sets" % tot.get("terminals", 0)))
    C.append(("same settings and same stored levels in every slice, same fingerprint", len(heads) == 1 and len(lvls) == 1, "fingerprint %d" % fp))
    h = next(iter(heads)) if heads else ""
    tg = re.search(r"targets=\[([\d ]+)\]", h)
    C.append(("the instance is the real 60-bit puzzle with 9 helpers (targets, starts 3 5, limit 10^18)",
              bool(tg) and [int(x) for x in tg.group(1).split()] == REAL_T and " NH=9 " in h and "starts=[3 5]" in h and "lim=1000000000000000000 " in h and " dd=6 " in h, ""))
    C.append(("no full hit of any kind", all(tot.get(k, 0) == 0 for k in ("full_early", "full_case1", "full_case2", "full_case3")), "one_step_ok=%d partial_hits=%d" % (tot.get("one_step_ok", -1), tot.get("partial_hits", -1))))
    calls7 = tot.get("depth7_generated", 0) - tot.get("depth7_skipped", 0)
    if two:
        C.append(("every set with two helpers left went through the collapse or the fallback", tot.get("collapsed", 0) + tot.get("not_collapsed", 0) == calls7, "%d = %d collapsed + %d enumerated" % (calls7, tot.get("collapsed", 0), tot.get("not_collapsed", 0))))
        want = tot.get("depth8_generated", 0) - tot.get("depth8_skipped", 0) + tot.get("path1_tried", 0) + tot.get("path2a_tried", 0) + tot.get("path2b_alpha_tried", 0)
    else:
        want = tot.get("depth8_generated", 0) - tot.get("depth8_skipped", 0)
    C.append(("last-helper calls = sets with one helper left that were not pruned", tot.get("last_helper_calls") == want, "%d" % tot.get("last_helper_calls", -1)))
    C.append(("the three case labels add up to the last-helper calls", tot.get("k1_case1", 0) + tot.get("k1_case2", 0) + tot.get("k1_case3", 0) == tot.get("last_helper_calls"), ""))
    res["state"] = "EXCLUDED" if all(ok for _, ok, _ in C) else "CHECK FAILED"
    return res


results = [audit(n, two) for n, _, two in CONFIGS]
by = {r["name"]: r for r in results}
cross, info = [], []
if by["main"]["state"] == "EXCLUDED" and by["confirm2"]["state"] == "EXCLUDED":
    a, b = by["main"]["tot"], by["confirm2"]["tot"]
    cross.append(("main and confirm2 searched the same stored sets and the same sets with two helpers left",
                  by["main"]["total"] == by["confirm2"]["total"] and a.get("depth7_generated") == b.get("depth7_generated") and a.get("depth7_skipped") == b.get("depth7_skipped"),
                  "%d sets with two helpers left" % (a.get("depth7_generated", 0) - a.get("depth7_skipped", 0))))
    cross.append(("the same last-helper candidates survive the group filter in both", a.get("candidates") == b.get("candidates"), "%s" % a.get("candidates")))
if by["main"]["state"] == "EXCLUDED" and by["confirm1"]["state"] == "EXCLUDED":
    a, b = by["main"]["tot"], by["confirm1"]["tot"]
    extra = (b.get("depth7_generated", 0) - b.get("depth7_skipped", 0)) - (a.get("depth7_generated", 0) - a.get("depth7_skipped", 0))
    keys = ("candidates", "last_helper_calls", "k1_case1", "k1_case2", "k1_case3", "path1_tried", "path2a_tried", "path2b_candidates", "path2b_beta_tried", "depth8_generated", "not_collapsed")
    same = [k for k in keys if a.get(k) == b.get(k)]
    info.append("In plain words: the new rule S1 throws away {:,} sets (with two helpers left) in `main`. `confirm1` does not use S1, searched those sets anyway and found nothing in them, which is what S1 predicts: "
                "{} of {} later tallies are identical in the two runs ({}). This is an observation; these tallies are not forced to be equal.".format(extra, len(same), len(keys), ", ".join(same)))
sha_src = hashlib.sha256((HERE / "eden_record_bound_double_lilypad.cpp").read_bytes()).hexdigest()
sha_exe = hashlib.sha256((HERE / "eden_record_bound_double_lilypad.exe").read_bytes()).hexdigest()
build = (HERE / "prep" / "final" / "00-build.txt").read_text(errors="replace") if (HERE / "prep" / "final" / "00-build.txt").exists() else ""
same_build = sha_src in build and sha_exe in build
states = [r["state"] for r in results]
fin = [r for r in results if r["state"] == "EXCLUDED"]
QUAL = "Lab result (computer-assisted, one implementation of the solver, AI-reviewed only, not machine-checked)"
L = []
A = L.append
A("# The 16-instruction exclusion for the 60-bit puzzle: RESULT (2026-12-23, lab)")
A("")
if "HIT" in states:
    A("**A program with at most 16 instructions was FOUND. The lower bound does not move; the upper bound would drop. Replay the printed program before believing it.**")
elif any(s == "CHECK FAILED" for s in states) or not same_build:
    A("**NOT A RESULT: a check on the outputs failed (see below). Nothing is claimed.**")
elif len(fin) == 3:
    A("**%s: all three configurations of the search say EXCLUDED, that is, the search found that no program with at most 16 instructions exists in the unlimited-register model. Claimed bound: 17 <= L_min <= 23.**" % QUAL)
elif fin:
    A("**%s: %s say EXCLUDED (no program with at most 16 instructions). %d of 3 configurations finished so far; the others are listed below as not finished.**" % (QUAL, ", ".join(r["name"] for r in fin), len(fin)))
else:
    A("**No configuration has finished yet. Nothing is claimed.**")
A("")
A("The limits are listed in the section \"Limits and order of events\" below; read them before quoting the bound.")
A("")
A("## In plain words")
A("- The puzzle: start with the numbers 3 and 5. Each instruction makes one new number from two numbers you already have (plus, minus, times, or a division that comes out even), and every number stays between 1 and 10^18. The program must produce seven fixed target numbers. L_min is the length of the shortest program that does it.")
A("- A program with 16 instructions would be 7 instructions that produce the 7 targets plus 9 in-between numbers, called helpers. The search asked: is there any choice of 9 helpers that works? All three runs answer no.")
A("- The upper side did not change: a program with 23 instructions is known from the earlier pack. This work says nothing about whether 23 is the best possible.")
A("- Unlimited-register model: the program may keep every number it has made. The real puzzle allows only 6 at a time, which can only make programs longer. So a \"no\" here is also a \"no\" for the real puzzle. The real 6-register puzzle was not searched directly.")
A("- S1 and S2 are two new mathematical shortcuts (lemmas, `LEMMAS-V3.md`) that make the search fast. `main` uses both. Each confirmation run switches one of them off.")
A("- Words used below. Stored sets: all groups of the first 6 helpers that the program then has to finish. Prune: a rule that throws away groups whose numbers are too small to ever reach the targets (S1 is the new, sharper rule; \"strong\" is the older one, which is why `confirm1` keeps more sets). Collapse (S2): a shortcut that finds the last two helpers directly instead of trying every one. Slices: the work was cut into 6 parts. Fingerprint: one number computed from all stored sets; the same number means the same sets. Planted control: a made-up puzzle built to have a solution, to show the program can find one. Mutant: the same made-up puzzle with one target changed so that it has none.")
A("")
A("| Configuration | What it uses | Result | Stored sets | Time (6 threads) | Peak memory |")
A("|---|---|---|---|---|---|")
for (n, label, _), r in zip(CONFIGS, results):
    A("| `%s` | %s | **%s** | %s | %s | %s |" % (n, label, r["state"], "{:,}".format(r["total"]) if r["total"] else "-",
                                               ("%.1f min" % (r["wall"] / 60)) if r["wall"] else "-", ("%.2f GiB" % r["peak"]) if r["peak"] else "-"))
A("")
A("Times: the 1% pilots had projected 19, 21 and 56 minutes. `main` took longer because it shared the machine with the last slices of the first planted rehearsal and with the oracle spot check (it was started at 08:56, before that rehearsal had finished at 09:32; both finished clean). `confirm1` and `confirm2` ran alone.")
A("")
A("Program: `eden_record_bound_double_lilypad.cpp`, source sha256 `%s`; compiled program sha256 `%s` (this second value is the one printed in the MERGED files). Same build as the preparation gates: %s." % (sha_src, sha_exe, "yes" if same_build else "NO"))
A("")
for (n, label, _), r in zip(CONFIGS, results):
    if not r["checks"]:
        continue
    A("## `%s`: %s" % (n, label))
    A("The builder's own re-check from the raw slice files. The last line holds the program's internal tallies, kept for checkers; what matters there is that every hit tally is 0.")
    A("```")
    for name, ok, detail in r["checks"]:
        A("%-4s %-96s %s" % ("PASS" if ok else "FAIL", name, detail))
    t = r["tot"]
    A("counters: " + " ".join("%s=%d" % (k, t[k]) for k in sorted(t)))
    A("```")
    A("")
if cross or info:
    A("## Between configurations")
    if cross:
        A("```")
        for name, ok, detail in cross:
            A("%-4s %-96s %s" % ("PASS" if ok else "FAIL", name, detail))
        A("```")
    for ln in info:
        A(ln)
    A("")
iv = []
for n, _, _ in CONFIGS:
    f = R / n / "INDEPENDENT-VERIFIER.txt"
    if f.exists():
        t = f.read_text(errors="replace")
        iv.append("%-9s %s   (%d checks OK, %d failed)" % (n, (t.strip().splitlines() or ["?"])[-1], t.count("\nOK   ") + t.startswith("OK   "), t.count("\nFAIL ")))
if iv:
    A("## A second checker of the paperwork (`independent/verify_slices_independent.py`, written by another AI worker)")
    A("It reads the raw slice files without using the driver's code and demands: 9 helpers, the seven real targets, the solver build of the preparation gates, every slice present with its exact range, zero hits. "
      "This checks that the merged EXCLUDED follows from what the solver printed (no slice missing, no hit, same settings, same build). **It does not check that the solver searched correctly.**")
    A("```")
    L.extend(iv)
    A("```")
    A("")
p = HERE / "prep" / "final" / "19-ORACLE-SPOTCHECK-16.txt"
if p.exists():
    A("## The separate oracle at full size: a spot check (`oracle_spotcheck16.py`)")
    A("The oracle of the 15-instruction work is a slow, simple second program: a plain search over all instruction orders, no shortcut, written by a worker who never saw the solver. It cannot do 9 helpers, but it can decide the LAST THREE helpers from a given set of six. "
      "Every sampled set must come back EXCLUDED; the planted controls show it finds a completion when there is one. "
      "Size, stated plainly: 238 sets against about 8.7 million stored sets is about 0.003 %. All 238 sets have a largest value of at least 29, the S1 bound for sets with three helpers left, so `main` keeps every one of them at that level; 58 of them also reach 660562, the S1 bound for one helper left. A spot check, not a second proof.")
    A("```")
    A(p.read_text(errors="replace").rstrip("\n"))
    A("```")
    A("")
r1, r2 = HERE / "prep" / "rehearsal" / "REHEARSAL-RESULT.txt", HERE / "prep" / "rehearsal-v2" / "REHEARSAL-RESULT.txt"
if r1.exists() or r2.exists():
    A("## Full-size rehearsal with a planted puzzle (`run_rehearsal16.sh`)")
    A("The same run on a made-up puzzle that is known to have a 16-instruction program (it must be found and the printed program is replayed), and on the same puzzle with one target changed (it must go through every stored set and answer EXCLUDED). Same solver program and settings as the real run.")
    if r1.exists():
        A("First rehearsal, 08:34 to 09:32, made with slice driver version 1 (it does not record the program's sha256 in its files). It overlapped the `main` run and its PASS came 19 seconds after `main` had ended:")
        A("```")
        A(r1.read_text(errors="replace").rstrip("\n"))
        A("```")
    if r2.exists():
        A("Repeat with the hardened driver version 2 (the one the real runs used), after the three real runs:")
        A("```")
        A(r2.read_text(errors="replace").rstrip("\n"))
        A("```")
    else:
        A("A repeat with the hardened driver version 2 had not finished when this report was written.")
    A("")
A("## What each configuration does and does not use")
A("- `main` uses both new lemmas (S1 and S2, `LEMMAS-V3.md`) on top of the reviewed v2 search.")
A("- `confirm1` uses the old strong growth bound instead of S1. An error in S1 would not affect `confirm1`. It still relies on S2, on the old growth bound, on the older lemmas L1 to L5 and on the same program.")
A("- `confirm2` enumerates the second-to-last helper instead of using S2. An error in S2 would not affect `confirm2`. It still relies on S1, on the older lemmas L1 to L5 and on the same program.")
A("- All three share one program for everything else (closure, canonical order, last-helper filter, stored levels) and all three rely on the lemmas L1 to L5 of the 15-instruction work (`../task1/PROOF-SKETCH.md`). No configuration with neither new lemma was run at 9 helpers.")
A("")
A("## Limits and order of events")
A("- One implementation of the solver at full size. The separate oracle reaches small puzzles, and at full size only the spot check above. A defect that shows only with 9 helpers and 60-bit numbers in all three configurations would not be caught.")
A("- S1 and S2 are text proofs by the builder. They were attacked by brute force on small instances only. Nothing is machine-checked (no Lean).")
A("- Every reviewer was an AI worker of the same kind as the builder (eight in all: two attacked the lemmas, two reviewed the code, two looked at the slice driver and the run outputs, two audited this report). No human has read the program, the lemmas or this report.")
A("- The two code reviewers read the solver before two safety lines were added to it (safe default depth, memory guard). By the builder's reading those lines cannot change a verdict; all gates were run again on the build that contains them.")
A("- The slice driver was hardened (version 2) after the first rehearsal had started; the real runs used version 2. The `main` run was started at 08:56, while the first rehearsal (started 08:34, finished 09:32) was still running; the oracle spot check also ran during `main`. Both passed. The rehearsal and the spot check are not among the 28 preparation gates.")
A("- The result is a lower bound in the unlimited-register model. It carries over to the 6-register puzzle as a lower bound only, and it says nothing about whether 23 is optimal.")
A("")
A("## How to repeat")
A("- In this package: `python verify_saved_evidence.py` (about 15 to 35 seconds, no compiler) checks the saved runs, and `python replay_quick.py OUT_DIR` (a few minutes, needs g++) rebuilds the programs and re-runs the smaller runs; see the front page `README.md`.")
A("- To recompute the three 16-instruction runs from scratch (about 2 hours on 6 threads), work in a COPY of this folder: delete its `real16` folder, build with `g++ -O3 -std=c++17 -static -pthread -o eden_record_bound_double_lilypad.exe eden_record_bound_double_lilypad.cpp`, install the Python package `psutil`, then run `python -B run_16.py all`. Never run it inside the shipped folder: a rebuilt program has another sha256 (the linker stamps the build time), so the driver refuses the shipped `real16` folders. The counters (TOTALS lines of the new MERGED.txt files) are expected to come out the same; this was verified for five small runs, not for the full run.")
A("- Measured here on 6 threads: 35.0 + 20.5 + 59.1 minutes (`main` shared the machine; the pilots had projected 19 + 21 + 56), peak memory under 2 GiB.")
A("- The preparation gates: `PREP-REPORT.md`.")
bad = any(not ok for r in results for _, ok, _ in r["checks"]) or any(not ok for _, ok, _ in cross) or not same_build
if TEST:
    print("\n".join(L))
    sys.exit(0)
(HERE / "RESULT-16.md").write_bytes(("\n".join(L) + "\n").encode("utf-8"))
print("\n".join(L[:3]))
print("states:", states, "| checks failed:", bad)
sys.exit(1 if bad else 0)
