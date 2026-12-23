#!/usr/bin/env python3
"""verify_saved_evidence.py - level A of the replay: verify the SAVED evidence of this package.
Standard library only (Python 3.8+), no compiler, no psutil, no program file (*.exe), read-only on the package:
everything that writes runs in a temporary copy that is deleted at the end.
usage: python verify_saved_evidence.py [PACKAGE_ROOT]      (default: the folder of this file)
exit code 0 = every check passed, 1 = at least one FAIL, 2 = Python too old.
It checks that the SAVED outputs of the three real 16-instruction runs say what the claim needs and that they agree with each
other; it does NOT redo the search (that needs the compiled solver and about 2 hours on 6 threads) and it does NOT prove the
solver is correct. It cannot tell a forged but internally consistent folder from the real one: to trust the folder itself,
compare MANIFEST.sha256 (or the git commit) with the copy that its author published.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

if sys.version_info < (3, 8):
    print("Python 3.8 or newer is needed")
    sys.exit(2)


def _crash(et, ev, tb):
    """an unexpected exception must never end without a verdict line"""
    import traceback
    traceback.print_exception(et, ev, tb)
    print("")
    print("VERIFY SAVED EVIDENCE: FAIL (the script itself stopped with %s: %s; the saved evidence could not be checked completely)" % (et.__name__, ev))


sys.excepthook = _crash

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
T3 = os.path.join(ROOT, "task3-double-lilypad")
T1 = os.path.join(ROOT, "task1")
TARGETS = "1000000007,1000000012,2000000014,1000000000039,1000000000044,288230376151711743,288230376151711746"
EXE_SHA = "c9afb015bf3076e9d580b377db65b4cb7282ac84f429839e270523af3207b3aa"      # the compiled program of the author (not in the package)
SRC_SHA = "f3db9b7085f5580b7609c143a78786444eed82e757bd17d95dbe8396bded0738"      # eden_record_bound_double_lilypad.cpp
EXPECT = {"main": (8684434, 10170580825471857338), "confirm1": (8759828, 10764227051779054293), "confirm2": (8684434, 10170580825471857338)}
COMMON = ["--nh", "9", "--dd", "6", "--require-strong"]
SETTINGS = {   # run -> (solver arguments without --threads, prune setting in the instance line, collapse setting in the instance line)
    "main": (COMMON + ["--prune", "nonsquare", "--two-helper"], "prune=nonsquare", "two_helper=1"),
    "confirm1": (COMMON + ["--prune", "strong", "--two-helper"], "prune=strong", "two_helper=1"),
    "confirm2": (COMMON + ["--prune", "nonsquare"], "prune=nonsquare", "two_helper=0"),
}
INSTANCE_TOKENS = ["NH=9", "lim=1000000000000000000", "starts=[3 5]", "targets=[%s]" % TARGETS.replace(",", " "), "group_masks=[96 24 7]",
                   "high_conditions=hold", "bound_filter=1", "dd=6", "all=0"]
bad = []


def check(ok, what, detail=""):
    print("%-4s %s%s" % ("PASS" if ok else "FAIL", what, (" : " + detail) if detail else ""))
    if not ok:
        bad.append(what)
    return ok


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def rd(path):
    with open(path, "rb") as f:
        return f.read().decode("utf-8", "replace").replace("\r\n", "\n")


def run_py(args, cwd=None):
    p = subprocess.run([sys.executable, "-B"] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd, timeout=1200)
    return p.returncode, p.stdout.decode("utf-8", "replace").replace("\r\n", "\n"), p.stderr.decode("utf-8", "replace")


def kv(line):
    return {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", line or "")}


def one(text, tag):
    """the line of this kind if there is exactly one, else None (same rule as run_slices.py)"""
    found = [ln for ln in text.splitlines() if ln.startswith(tag + " ")]
    return found[0] if len(found) == 1 else None


def strip_threads(args):
    out, skip = [], False
    for x in args:
        if skip:
            skip = False
        elif x == "--threads":
            skip = True
        else:
            out.append(x)
    return out


def no_threads(line):
    return re.sub(r"\s+threads=\d+", "", line or "")


def regen_merged(d):
    """MERGED.txt of one run, rebuilt from plan.json and the slice files with the same rule as run_slices.py (lines 224-247)"""
    P = json.load(open(os.path.join(d, "plan.json"), "rb"))
    nsl, N = P["nslices"], P["total"]
    lines = ["MERGE of %d slices, solver args: %s" % (nsl, " ".join(P["solver_args"]))]
    tot, wall, peak = {}, 0.0, 0.0
    for i in range(nsl):
        txt = rd(os.path.join(d, "slice_%03d.out.txt" % i))
        for k, v in kv(one(txt, "COUNTERS")).items():
            tot[k] = tot.get(k, 0) + v
        tot["terminals"] = tot.get("terminals", 0) + kv(one(txt, "TERMINALS"))["processed"]
        m = json.load(open(os.path.join(d, "slice_%03d.meta.json" % i), "rb"))
        wall += m.get("wall_s", 0.0)
        peak = max(peak, m.get("peak_gib", 0.0))
    lines += [P["instance"], P["levels"], "TOTALS " + " ".join("%s=%d" % (k, tot[k]) for k in sorted(tot)),
              "terminal sets: %d of %d processed, in %d slices without gap or overlap, fingerprint %d in every slice" % (tot["terminals"], N, nsl, P["fingerprint"]),
              "solver program sha256 %s (the same for the plan and every slice)" % P["exe_sha256"],
              "wall time of the slices: %.0f s (%.1f min); largest peak memory: %.2f GiB" % (wall, wall / 60, peak),
              "MERGED RESULT: EXCLUDED"]
    return "\n".join(lines) + "\n"


# 0a. MANIFEST.sha256: every file of this folder has the recorded sha256, none is missing, none is extra (an edited, damaged or added file fails here)
man = os.path.join(ROOT, "MANIFEST.sha256")
if os.path.isfile(man):
    listed, malformed = {}, []
    for ln in rd(man).split("\n"):
        if ln.strip():
            if "  " not in ln:
                malformed.append(ln[:40])
                continue
            h, rel = ln.split("  ", 1)
            if rel in listed:
                malformed.append("duplicate path " + rel[:40])
            listed[rel] = h
    present = set()
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in (".git", "__pycache__")]
        for f in fn:
            present.add(os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, "/"))
    present.discard("MANIFEST.sha256")
    badh = sorted(r for r in listed if r in present and sha(os.path.join(ROOT, r)) != listed[r])
    check(not malformed and not badh and set(listed) == present, "MANIFEST.sha256: %d files, every sha256 equal, none missing, none extra" % len(listed),
          ("malformed lines: %s; different: %s; missing: %s; extra: %s" % (malformed[:3], badh[:3], sorted(set(listed) - present)[:3], sorted(present - set(listed))[:3])) if (malformed or badh or set(listed) != present) else "")
else:
    check(False, "MANIFEST.sha256 is present")
nbad0 = len(bad)

# 0. the files the claim stands on are there
for n in EXPECT:
    for fn in ("plan.json", "plan.out.txt", "MERGED.txt") + tuple("slice_%03d.%s" % (i, e) for i in range(6) for e in ("out.txt", "err.txt", "meta.json")):
        if not os.path.isfile(os.path.join(T3, "real16", n, fn)):
            check(False, "real16/%s/%s present" % (n, fn))
if not check(len(bad) == nbad0, "all 3 x (plan.json, plan.out.txt, MERGED.txt, 6 x 3 slice files) present"):
    print("VERIFY SAVED EVIDENCE: FAIL (files missing, nothing else was checked)")
    sys.exit(1)

# 1. the independent verifier (another worker's code) on the raw slice files, WITHOUT --exe-sha256 (that option needs the program file),
#    the plan and the settings the README table names, and MERGED.txt regenerated line by line
for n, (total, fp) in EXPECT.items():
    d = os.path.join(T3, "real16", n)
    rc, out, err = run_py([os.path.join(T3, "independent", "verify_slices_independent.py"), d, "--expect-nh", "9", "--expect-targets", TARGETS])
    last = out.strip().splitlines()[-1] if out.strip() else ""
    nok, nfail = out.count("\nOK   ") + out.startswith("OK   "), out.count("\nFAIL ")
    check(rc == 0 and last == "INDEPENDENT VERDICT: EXCLUDED_JUSTIFIED" and nfail == 0 and nok == 259,
          "independent verifier on real16/%s" % n, "exit %d, %d OK, %d FAIL, %s" % (rc, nok, nfail, last))
    check(("SUM_PROCESSED %d of N=%d in 6 slices, fingerprint %d" % (total, total, fp)) in out, "real16/%s: all %d stored sets processed in 6 slices, fingerprint %d" % (n, total, fp))
    try:
        P = json.load(open(os.path.join(d, "plan.json"), "rb"))
        args, ptok, ttok = SETTINGS[n]
        po = rd(os.path.join(d, "plan.out.txt"))
        ok = (strip_threads(P["solver_args"]) == args and P["total"] == total and P["fingerprint"] == fp and P["nslices"] == 6
              and all(t in P["instance"] for t in INSTANCE_TOKENS + [ptok, ttok])
              and no_threads(P["instance"]) == no_threads(one(po, "INSTANCE")) and P["levels"] == one(po, "LEVELS"))
        pr = kv(one(po, "TERMINALS"))
        ok = ok and pr.get("total") == total and pr.get("fingerprint") == fp and pr.get("with_hits") == 9 and "PARTIAL_NO_CLAIM" in (one(po, "RESULT") or "") and "PARTIAL_NO_CLAIM" in (one(po, "STATUS") or "")
        metas = [json.load(open(os.path.join(d, "slice_%03d.meta.json" % i), "rb"))["solver_args"] for i in range(6)]
        k = len(P["solver_args"])
        ok = ok and all(m_[:k] == P["solver_args"] and m_[k:k + 1] == ["--range"] and len(m_) == k + 3 for m_ in metas)
        rng = [(int(m_[-2]), int(m_[-1])) for m_ in metas]
        ok = ok and rng[0][0] == 0 and rng[-1][1] == total and all(rng[i][1] == rng[i + 1][0] for i in range(5))
        check(ok, "real16/%s: plan.json carries the settings of the README table (arguments, instance line, levels), plan.out.txt and the six slice records agree with it (arguments, contiguous ranges 0 to %d)" % (n, total))
    except (KeyError, ValueError, TypeError, AttributeError, IndexError) as e:
        check(False, "real16/%s: plan.json carries the settings of the README table" % n, "unreadable: %r" % (e,))
    merged = rd(os.path.join(d, "MERGED.txt"))
    check(merged.rstrip("\n").splitlines()[-1:] == ["MERGED RESULT: EXCLUDED"], "real16/%s/MERGED.txt ends with MERGED RESULT: EXCLUDED" % n)
    try:
        want = regen_merged(d)
        check(merged == want, "real16/%s/MERGED.txt equals, line for line, what plan.json and the six slice files add up to" % n)
    except (KeyError, ValueError, TypeError, AttributeError, IndexError, OSError) as e:
        check(False, "real16/%s/MERGED.txt equals what plan.json and the six slice files add up to" % n, "could not be rebuilt: %r" % (e,))

# 2. the recorded hashes (the program is not in the package, so its hash is checked as recorded text)
build = rd(os.path.join(T3, "prep", "final", "00-build.txt"))
check(sha(os.path.join(T3, "eden_record_bound_double_lilypad.cpp")) == SRC_SHA and SRC_SHA in build, "source file hash = the hash in prep/final/00-build.txt", SRC_SHA[:16] + "...")
check(("%s *eden_record_bound_double_lilypad.exe" % EXE_SHA) in build, "prep/final/00-build.txt records the compiled program hash", EXE_SHA[:16] + "...")
for n in EXPECT:
    d = os.path.join(T3, "real16", n)
    try:
        plan = json.load(open(os.path.join(d, "plan.json"), "rb"))
        hashes = {plan.get("exe_sha256")} | {json.load(open(os.path.join(d, "slice_%03d.meta.json" % i), "rb")).get("exe_sha256") for i in range(6)}
        mm = re.findall(r"solver program sha256 ([0-9a-f]{64}) ", rd(os.path.join(d, "MERGED.txt")))
        check(hashes == {EXE_SHA} and mm == [EXE_SHA], "real16/%s: plan.json, 6 slice meta files and MERGED.txt all record the one program hash" % n)
        ok = True
        for i in range(6):
            meta = json.load(open(os.path.join(d, "slice_%03d.meta.json" % i), "rb"))
            ok &= meta.get("rc") == 0 and meta.get("out_sha256") == sha(os.path.join(d, "slice_%03d.out.txt" % i))
        check(ok, "real16/%s: every slice output file still has the sha256 recorded when it was written (and rc 0)" % n)
    except (KeyError, ValueError, TypeError, AttributeError, OSError) as e:
        check(False, "real16/%s: recorded program and slice hashes" % n, "unreadable: %r" % (e,))

# 3. counter identities inside one run and between runs (from the merged TOTALS lines)
tot = {}
for n in EXPECT:
    t = [ln for ln in rd(os.path.join(T3, "real16", n, "MERGED.txt")).splitlines() if ln.startswith("TOTALS ")]
    tot[n] = kv(t[0]) if len(t) == 1 else {}
try:
    m, c1, c2 = tot["main"], tot["confirm1"], tot["confirm2"]
    full = ("full_early", "full_case1", "full_case2", "full_case3", "one_step_ok", "partial_hits", "hits_path1", "hits_path2a", "hits_path2b_alpha", "hits_path2b_beta", "prelast_states_with_hit")
    check(all(tot[n].get(k, -1) == 0 for n in EXPECT for k in full), "no full hit, no one-step hit, no partial hit in any run")
    for n, d in (("main", m), ("confirm1", c1)):
        calls7 = d["depth7_generated"] - d["depth7_skipped"]
        check(d["collapsed"] + d["not_collapsed"] == calls7, "%s: sets with two helpers left = collapsed + enumerated" % n, "%d" % calls7)
    check(m["last_helper_calls"] == m["depth8_generated"] - m["depth8_skipped"] + m["path1_tried"] + m["path2a_tried"] + m["path2b_alpha_tried"], "main: last-helper calls identity")
    check(c2["last_helper_calls"] == c2["depth8_generated"] - c2["depth8_skipped"], "confirm2: last-helper calls = depth-8 sets not pruned")
    check(all(tot[n]["k1_case1"] + tot[n]["k1_case2"] + tot[n]["k1_case3"] == tot[n]["last_helper_calls"] for n in EXPECT), "case labels add up to the last-helper calls (all three)")
    check(m["candidates"] == c1["candidates"] == c2["candidates"] and m["depth7_generated"] == c2["depth7_generated"] and m["depth7_skipped"] == c2["depth7_skipped"], "same candidates in all three; main and confirm2 same depth-7 sets",
          "candidates %d" % m["candidates"])
    check((c1["depth7_generated"] - c1["depth7_skipped"]) - (m["depth7_generated"] - m["depth7_skipped"]) == 185613017, "confirm1 searched exactly the 185,613,017 extra sets that S1 prunes in main")
except KeyError as e:
    check(False, "counter identities of the three TOTALS lines", "a TOTALS line is missing or incomplete (counter %s)" % e)

# 4. everything below writes, so it runs in a temporary copy of the package (never in the package itself); a generator must RECREATE
#    its output file, so the shipped copy of that file is deleted in the temporary copy before the generator runs
tmp = tempfile.mkdtemp(prefix="verify-saved-evidence-")
try:
    cp = os.path.join(tmp, "pkg")
    shutil.copytree(ROOT, cp, ignore=shutil.ignore_patterns("*.exe", "teeth", ".git", "__pycache__"))
    t3, t1 = os.path.join(cp, "task3-double-lilypad"), os.path.join(cp, "task1")

    def same_as_shipped(rel):
        a, b = os.path.join(cp, rel), os.path.join(ROOT, rel)
        return os.path.isfile(a) and os.path.isfile(b) and open(a, "rb").read() == open(b, "rb").read()

    # 4a. the result report is regenerated from the raw files by the author's generator; only its one line that hashes the
    #     program file is replaced by the recorded hash (the program is not in the package)
    gen = os.path.join(t3, "make_result_report.py")
    src = open(gen, "rb").read().decode("utf-8")
    old = 'sha_exe = hashlib.sha256((HERE / "eden_record_bound_double_lilypad.exe").read_bytes()).hexdigest()'
    new = 'sha_exe = json.loads((HERE / "real16" / "main" / "plan.json").read_text())["exe_sha256"]'
    if check(src.count(old) == 1, "make_result_report.py: the line that hashes the program file is there exactly once"):
        open(gen, "wb").write(src.replace(old, new).encode("utf-8"))
        os.remove(os.path.join(t3, "RESULT-16.md"))
        rc, out, err = run_py([gen], cwd=t3)
        check(rc == 0 and same_as_shipped("task3-double-lilypad/RESULT-16.md"), "RESULT-16.md regenerated from the raw slice files is byte-identical to the shipped RESULT-16.md", "generator exit %d" % rc)
    os.remove(os.path.join(t3, "PREP-REPORT.md"))
    rc, out, err = run_py([os.path.join(t3, "make_prep_report.py")], cwd=t3)
    check(rc == 0 and same_as_shipped("task3-double-lilypad/PREP-REPORT.md"), "PREP-REPORT.md regenerated from the saved gate outputs is byte-identical to the shipped PREP-REPORT.md", "generator exit %d" % rc)
    # 4b. the two rehearsals (planted puzzles): the checker replays the printed program with Python integers
    for r in ("rehearsal", "rehearsal-v2"):
        rc, out, err = run_py([os.path.join(t3, "check_rehearsal16.py"), r], cwd=t3)
        check(rc == 0 and "REHEARSAL: PASS" in out and out == rd(os.path.join(T3, "prep", r, "REHEARSAL-RESULT.txt")), "check_rehearsal16.py %s = stored REHEARSAL-RESULT.txt" % r)
    # 4c. planted controls and their regeneration from the puzzle rules
    os.remove(os.path.join(t3, "controls16", "CONTROLS16-RESULT.txt"))
    rc, out, err = run_py([os.path.join(t3, "controls16", "check_controls16.py")], cwd=t3)
    check(rc == 0 and "TEETH CHECK V3: PASS" in out and same_as_shipped("task3-double-lilypad/controls16/CONTROLS16-RESULT.txt"),
          "controls16/check_controls16.py recreates CONTROLS16-RESULT.txt byte for byte")
    names = sorted(f for f in os.listdir(os.path.join(T3, "controls16")) if re.match(r"^(p9|p9m|q8|q8m)_\w+\.txt$|^planted16_meta\.json$", f))
    for f in names:
        os.remove(os.path.join(t3, "controls16", f))
    rc, out, err = run_py([os.path.join(t3, "controls16", "make_planted16.py")], cwd=t3)
    check(rc == 0 and len(names) > 0 and all(same_as_shipped("task3-double-lilypad/controls16/" + f) for f in names),
          "controls16/make_planted16.py recreates every planted instance file and planted16_meta.json byte for byte", "%d files" % len(names))
    # 4d. streaming cross-checks of the 15-instruction problem (five pairs)
    cc = os.path.join(t3, "prep", "crosscheck")
    for tag, a, b in (("A", "a1_strong_dd6_weighted", "a2_strong_dd5"), ("B", "b1_ns_two_dd6_weighted", "b2_ns_two_dd5"), ("C", "c1_ns_two_dd5_weighted", "c2_ns_two_dd4"),
                      ("D", "d1_ns_dd6_weighted", "d2_ns_dd5"), ("E", "e1_none_two_dd6_weighted", "e2_none_two_dd5")):
        rc, out, err = run_py([os.path.join(t3, "compare_weighted.py"), os.path.join(cc, a + ".out.txt"), os.path.join(cc, b + ".out.txt")])
        check(rc == 0 and out == rd(os.path.join(cc, tag + "-compare.txt")), "compare_weighted.py pair %s = stored %s-compare.txt" % (tag, tag), out.strip().splitlines()[-1] if out.strip() else "")
    # 4e. the 15-instruction controls of task1
    rc, out, err = run_py([os.path.join(t1, "controls", "check_controls.py"), os.path.join(t1, "controls", "planted_all.out.txt"),
                           os.path.join(t1, "controls", "mutants.out.txt"), os.path.join(t1, "controls", "planted_first.out.txt")], cwd=t1)
    check(rc == 0 and "TEETH CHECK: PASS" in out and out == rd(os.path.join(T1, "final", "06-CONTROLS-RESULT.txt")), "task1/controls/check_controls.py = stored task1/final/06-CONTROLS-RESULT.txt")
    # 4f. the independent verifier's own teeth (32 damaged copies must all be refused)
    rc, out, err = run_py([os.path.join(t3, "independent", "teeth.py"), os.path.join(t3, "prep", "final", "09-slices-nh8"), os.path.join(t3, "real16", "main")], cwd=t3)
    check(rc == 0 and "TEETH ALL AS EXPECTED" in out and out.count("| as expected |") == 33, "independent/teeth.py: untouched copy accepted, 32 damaged copies refused")
    # 4g. the pure-Python oracle on the saved small instances: it must give the saved compiled-oracle verdicts
    orc = os.path.join(t1, "oracle")
    rc, out, err = run_py([os.path.join(orc, "naive_tiny.py"), os.path.join(orc, "bench_instances.txt")])
    check(rc == 0 and out == rd(os.path.join(orc, "bench_oracle_out.txt")), "oracle/naive_tiny.py on bench_instances.txt = saved output of the compiled oracle (200 instances)")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
    if os.path.exists(tmp):
        print("WARN the temporary folder could not be removed: " + tmp)

print("")
print("VERIFY SAVED EVIDENCE: %s (%d check(s) failed)" % ("PASS" if not bad else "FAIL", len(bad)))
sys.exit(0 if not bad else 1)
