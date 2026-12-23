# summary_v3.py - reads prep/final/ (written by run_prep_final.sh) and checks every gate of the preparation.
# It compares the v3 solver with the printed outputs of the reviewed v2 solver (../task1/final) number by number.
# It reads files only; it starts no solver.
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
F = HERE / "prep" / "final"
V2 = HERE.parent / "task1" / "final"
out, bad = [], 0


def gate(name, ok, detail=""):
    global bad
    bad += not ok
    out.append("%-4s %-74s %s" % ("PASS" if ok else "FAIL", name, detail))


def rd(p):
    p = Path(p)
    return p.read_text(errors="replace") if p.exists() else ""


def line(txt, tag):
    for ln in txt.splitlines():
        if ln.startswith(tag + " "):
            return ln
    return ""


def kv(ln):
    return {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", ln)}


def levels(txt):
    ln = line(txt, "LEVELS")
    d = {}
    for key in ("states", "with_hits", "pruned_by_growth"):
        m = re.search(key + r": ([\d ]+?)(?: \||$)", ln)
        d[key] = m.group(1).strip() if m else None
    return d


def status(txt):
    ln = line(txt, "STATUS").split()
    return ln[2] if len(ln) > 2 else "NONE"


def secs(txt):
    m = re.search(r"seconds=([\d.]+)", line(txt, "STATUS"))
    return float(m.group(1)) if m else -1.0


# build identity
b = rd(F / "00-build.txt")
sha_src = hashlib.sha256((HERE / "eden_record_bound_double_lilypad.cpp").read_bytes()).hexdigest()
sha_exe = hashlib.sha256((HERE / "eden_record_bound_double_lilypad.exe").read_bytes()).hexdigest()
gate("the checks ran on the present source and program", sha_src in b and sha_exe in b, "source sha256 %s..." % sha_src[:16])

# v3 against the reviewed v2, number by number
PH = ("expansions", "skipped_by_threshold", "k1_case1", "k1_case2", "k1_case3", "last_helper_calls", "dead_by_groups", "unforced", "candidates", "one_step_ok", "partial_hits", "full_hits")
for new, old, label in (("01-regression-13", "01-regression-13", "13 instructions (6 helpers), the pack's settings"),
                        ("02-regression-14", "02-regression-14", "14 instructions (7 helpers), the pack's settings"),
                        ("03-nh8-strong", "03-REAL-15-strong", "15 instructions, strong prune"),
                        ("03b-nh8-weak", "04-REAL-15-weak", "15 instructions, weak prune"),
                        ("03c-nh8-none", "09-REAL-15-noprune", "15 instructions, no growth prune")):
    a, o = rd(F / (new + ".out.txt")), rd(V2 / (old + ".out.txt"))
    pa, po = kv(line(a, "PHASE2")), kv(line(o, "PHASE2"))
    # In the two pack regressions the stored level is the last one (--dd NH-1). There v2 printed 0 for the three
    # k1_case labels, while v3 labels every last-helper call with its case. These are labels of the same calls, so they are
    # not compared for those two runs; their sum must equal the number of last-helper calls.
    keys = [k for k in PH if not (new.startswith(("01-", "02-")) and k.startswith("k1_case"))]
    labels_ok = pa.get("k1_case1", 0) + pa.get("k1_case2", 0) + pa.get("k1_case3", 0) == pa.get("last_helper_calls")
    same = levels(a) == levels(o) and all(pa.get(k) == po.get(k) for k in keys) and len(pa) > 0 and labels_ok and status(a) == status(o) == "EXCLUDED"
    gate("v3 = reviewed v2: " + label, same, "states %s; last-helper calls %s; %s in %.0f s" % (levels(a)["states"], pa.get("last_helper_calls"), status(a), secs(a)))

# the new modes on the 15-instruction problem
base = {}
for tag, label in (("04-nh8-nonsquare", "non-square prune, plain"), ("05-nh8-nonsquare-two", "non-square prune + collapse"),
                   ("06-nh8-strong-two", "strong prune + collapse"), ("07-nh8-none-two", "no growth prune + collapse")):
    a = rd(F / (tag + ".out.txt"))
    p, t, th = kv(line(a, "PHASE2")), kv(line(a, "TERMINALS")), kv(line(a, "TWOHELPER"))
    ok = status(a) == "EXCLUDED" and p.get("full_hits") == 0 and p.get("one_step_ok") == 0 and p.get("candidates") == 18192 and t.get("processed") == t.get("total")
    if th:
        ok &= th["collapsed"] + th["not_collapsed"] == t.get("total") and th["not_collapsed"] == 9
    base[tag] = (levels(a), t.get("fingerprint"))
    gate("15 instructions, " + label, ok, "%s in %.0f s; %s sets%s" % (status(a), secs(a), t.get("total"), ("; collapsed %d, enumerated %d" % (th["collapsed"], th["not_collapsed"])) if th else ""))
pairs = (("04-nh8-nonsquare", "05-nh8-nonsquare-two"), ("03-nh8-strong", "06-nh8-strong-two"), ("03c-nh8-none", "07-nh8-none-two"))
for x, y in pairs:
    ax, ay = rd(F / (x + ".out.txt")), rd(F / (y + ".out.txt"))
    gate("same stored sets with and without the collapse: %s / %s" % (x, y), levels(ax) == levels(ay) and kv(line(ax, "TERMINALS")).get("fingerprint") == kv(line(ay, "TERMINALS")).get("fingerprint"),
         "fingerprint %s" % kv(line(ax, "TERMINALS")).get("fingerprint"))

# streaming cross-checks
cc = rd(HERE / "prep" / "crosscheck" / "RESULT.txt")
n_pass = len(re.findall(r"compare rc=0 WEIGHTED CROSS-CHECK: PASS", cc))
gate("streaming cross-checks: stored level (weighted) = streamed level, every counter", n_pass == 5 and "FAIL" not in cc and "DIFFERENT" not in cc, "%d of 5 pairs identical" % n_pass)

# sliced run = single run
m = rd(F / "09-slices-nh8" / "MERGED.txt")
tot = kv(line(m, "TOTALS"))
single = kv(line(rd(F / "05-nh8-nonsquare-two.out.txt"), "COUNTERS"))
same = "MERGED RESULT: EXCLUDED" in m and len(single) > 0 and all(tot.get(k) == v for k, v in single.items())
gate("5 slices merged = one run (15 instructions, real-run settings), every counter", same, "terminals %s, path2b candidates %s" % (tot.get("terminals"), tot.get("path2b_candidates")))

st = rd(F / "17-DRIVER-SELFTEST.txt")
gate("slice driver (version 2) refuses every attack case; a solvable puzzle gives HIT, exit code 10", "DRIVER SELF-TEST: PASS" in st and "FAIL" not in st, "%d cases" % st.count("PASS "))
iv = rd(F / "18-INDEPENDENT-VERIFIER-nh8.txt")
gate("independent verifier (other worker's code) accepts the 5-slice run", "INDEPENDENT VERDICT: EXCLUDED_JUSTIFIED" in iv and "FAIL " not in iv, "%d checks OK" % iv.count("OK   "))

# controls
c = rd(F / "11-CONTROLS-RESULT.txt")
gate("planted controls and mutants (15 and 16 instructions)", "TEETH CHECK V3: PASS" in c and "PROBLEM" not in c, "%d OK lines" % c.count("=> OK"))

# differential tests
total = 0
for tag, want in (("12-DIFFTEST-run1", 11263), ("13-DIFFTEST-run2-tall", 15905), ("14-DIFFTEST-run3-forms", 11856), ("15-DIFFTEST-run4-collapse", None), ("15b-DIFFTEST-run5-diffquot", None)):
    t = rd(F / (tag + ".txt"))
    mm = re.search(r"solver instances: (\d+)", t)
    n = int(mm.group(1)) if mm else 0
    total += n
    modes = len(re.findall(r"^mode .*DISAGREE 0$", t, re.M))
    ok = "DIFFTEST: PASS (0 disagreements)" in t and (want is None or n == want) and "differ in 0 instances" in t
    gate("differential test against the oracle: " + tag, ok, "%d instances, %d mode runs with 0 disagreements" % (n, modes))
gate("differential tests: instances in all five batches", total > 39024, "%d (the first three batches are the 39,024 of the v2 report)" % total)

mc = rd(F / "16-MUTCHECK-V3.txt")
gate("extra mutants (pair-table systems 3, 4, 5 and six inverse forms)", "MUTCHECK V3: every mutant killed, unchanged source passes" in mc, "%d killed" % mc.count(" KILLED "))

# pilots (no verdict, numbers only)
for tag, label in (("pilot-main", "non-square prune + collapse"), ("pilot-strong-two", "strong prune + collapse"), ("pilot-ns-plain", "non-square prune, plain")):
    pj = HERE / "prep" / tag / "PILOT.json"
    if pj.exists():
        p = json.loads(pj.read_text())
        ok = p["rc"] == 0 and "PARTIAL_NO_CLAIM" in p["status"]
        gate("1%% pilot of the 16-instruction run, %s" % label, ok, "%d of %d sets in %.0f s; projected %.0f minutes; peak memory %.2f GiB"
             % (p["terminals_sampled"], p["terminals_total"], p["wall_s"], p["projected_full_run_min"], p["peak_ram_gib"]))
    else:
        gate("1%% pilot of the 16-instruction run, %s" % label, False, "missing")

out.append("")
out.append("ALL GATES HOLD" if bad == 0 else "%d GATE(S) FAILED" % bad)
(F / "SUMMARY.txt").write_bytes(("\n".join(out) + "\n").encode("ascii", "replace"))
print("\n".join(out))
sys.exit(0 if bad == 0 else 1)
