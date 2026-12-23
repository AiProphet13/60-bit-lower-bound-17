# mutcheck_v3.py SCRATCH_DIR [PARALLEL] - do the differential tests notice a broken collapse table / inverse form?
# The two code reviewers ran 46 mutants of the v3 solver. They did not get to nine of them (time box) and one survived
# (system 5 of the pair table), which showed a gap in the tests. This script builds those ten mutants (one change each,
# in a scratch folder, never in place) and runs the differential test with the new puzzle kinds R and V on each.
# (Kind V was added after the first round of this script: the mutant without the difference + quotient system had
# survived kind R, so R alone did not reach that system.)
# A mutant is KILLED if a batch fails or the mutant crashes. m00 is the unchanged source and must pass.
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = (HERE / "eden_record_bound_double_lilypad.cpp").read_bytes().decode("utf-8")
DIFF = HERE.parent / "task1" / "difftest" / "difftest.py"
SCR = Path(sys.argv[1]).resolve()
PAR = int(sys.argv[2]) if len(sys.argv) > 2 else 2
SCR.mkdir(parents=True, exist_ok=True)
BATCHES = [("1500", "91", "R", "r"), ("2500", "5151", "V", "v"), ("2500", "13", "PPPPPNNNQ", "c"), ("1200", "12", "EFFFFFGGS", "b")]


def segment(a, b):
    i, j = SRC.index(a), SRC.index(b)
    assert 0 <= i < j
    return i, j


INV = segment("static inline void inv_forms(", "static inline void sort_unique")
PRS = segment("static void setup_pairs()", "static std::string solve()")
MUTANTS = [
    ("m00_unchanged", "nothing", None, None, None),
    ("ms3_drop_sys3", "pair table: drop the system a + b = t, a / b = u", PRS, "add(u * b, b, tt, uu, 3);", "(void)b;"),
    ("ms4_drop_sys4", "pair table: drop the system a - b = t, a / b = u", PRS, "add(u * b, b, tt, uu, 4);", "(void)b;"),
    ("ms5_drop_sys5", "pair table: drop the system a * b = t, a / b = u", PRS, "add(u * b, b, tt, uu, 5);", "(void)b;"),
    ("mi1_drop_half", "inverse forms of the collapse: drop t = h + h", INV, "if (!(t & 1)) add(t / 2);", ""),
    ("mi2_drop_sqrt", "inverse forms of the collapse: drop t = h * h", INV, "{ U q = isqrt_floor(t); if (q * q == t) add(q); }", ""),
    ("mi3_drop_x_minus_t", "inverse forms of the collapse: drop t = x - h", INV, "if (x > t) add(x - t);", ""),
    ("mi4_drop_t_plus_x", "inverse forms of the collapse: drop t = h - x", INV, "if (x <= I.lim - t) add(t + x);", ""),
    ("mi5_drop_x_div_t", "inverse forms of the collapse: drop t = x / h", INV, "if (x % t == 0) add(x / t);", ""),
    ("mi6_drop_t_times_x", "inverse forms of the collapse: drop t = h / x", INV, "if (x <= I.lim / t) add(t * x);", ""),
]


def one(m):
    mid, what, seg, old, new = m
    d = SCR / mid
    d.mkdir(exist_ok=True)
    src = SRC
    if seg is not None:
        part = SRC[seg[0]:seg[1]]
        assert part.count(old) == 1, (mid, "text not found exactly once", part.count(old))
        src = SRC[:seg[0]] + part.replace(old, new) + SRC[seg[1]:]
    (d / "m.cpp").write_bytes(src.encode("utf-8"))
    b = subprocess.run(["g++", "-O2", "-std=c++17", "-static", "-pthread", "-o", str(d / "m.exe"), str(d / "m.cpp")], capture_output=True, text=True, timeout=600)
    if b.returncode != 0:
        return mid, what, "BUILD FAILED", b.stderr[-300:]
    env = dict(os.environ, DIFFTEST_V3="1", DIFFTEST_SOLVER=str(d / "m.exe"), DIFFTEST_OUTROOT=str(d))
    detail = []
    for n, seed, kinds, tag in BATCHES:
        try:
            p = subprocess.run([sys.executable, "-B", str(DIFF), n, seed, kinds, tag], capture_output=True, text=True, env=env, timeout=1800)
            last = (p.stdout.strip().splitlines() or ["no output"])[-1]
            failed = p.returncode != 0
        except subprocess.TimeoutExpired:
            last, failed = "timeout", True
        detail.append("%s: %s" % (tag, last.replace("DIFFTEST: ", "")))
        if failed:
            return mid, what, "KILLED", "; ".join(detail)
    return mid, what, "SURVIVED", "; ".join(detail)


t0 = time.time()
with ThreadPoolExecutor(max_workers=PAR) as ex:
    res = list(ex.map(one, MUTANTS))
out = []
ok = True
for mid, what, outcome, detail in res:
    good = (outcome == "SURVIVED") if mid == "m00_unchanged" else (outcome == "KILLED")
    ok &= good
    out.append("%-20s %-52s %-9s %s  %s" % (mid, what, outcome, "as it should" if good else "<== TEST GAP", detail))
out.append("MUTCHECK V3: %s (%d mutants, %.0f s)" % ("every mutant killed, unchanged source passes" if ok else "see the lines marked TEST GAP", len(MUTANTS) - 1, time.time() - t0))
(HERE / "MUTCHECK-V3-RESULT.txt").write_bytes(("\n".join(out) + "\n").encode("ascii", "replace"))
print("\n".join(out))
sys.exit(0 if ok else 1)
