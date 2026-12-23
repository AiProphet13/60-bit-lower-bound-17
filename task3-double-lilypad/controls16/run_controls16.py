# run_controls16.py [THREADS] - the teeth check of the v3 solver (about 20 minutes on 6 threads). Nothing here runs the
# real 16-instruction problem.
#   R = the configuration of the real run:  --prune nonsquare --require-strong --two-helper
#   1) q8_* (planted 15-instruction sets, no square target): all hits counted with and without the collapse, the planted
#      helper set listed, first-hit program; mutants with and without the collapse
#   2) p9_* (planted 16-instruction sets): only the stored set that leads to the planted helpers is processed
#      (--only-terminal), with and without the collapse, all hits counted
#   3) the three planted 15-instruction sets and three mutants of ../../task1/controls, with the collapse under the strong
#      prune (they contain square targets, so the non-square prune would switch itself off there)
# Then check_controls16.py reads the outputs.
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXE = HERE.parent / "eden_record_bound_double_lilypad.exe"
OLD = HERE.parent.parent / "task1" / "controls"
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
TH = sys.argv[1] if len(sys.argv) > 1 else "6"
ONLY = set(sys.argv[2:])                 # optional: run only these instance names (and skip the old task1 controls)
meta = json.loads((HERE / "planted16_meta.json").read_text())
R = ["--prune", "nonsquare", "--require-strong", "--two-helper"]
DD6 = ["--dd", "6"]            # 16-instruction sets: store levels 0..6 only (level 7 does not fit in memory)
PLAIN = ["--prune", "nonsquare", "--require-strong"]
CASE = {"early": 1, "mid7": 2, "path1": 2, "path2a": 3, "path2b_beta": 3}
log = []


def run(tag, args, append=False):
    t = time.time()
    with open(OUT / (tag + ".out.txt"), "ab" if append else "wb") as o, open(OUT / (tag + ".err.txt"), "ab" if append else "wb") as e:
        try:
            rc = subprocess.run([str(EXE)] + [str(a) for a in args] + ["--threads", TH], stdout=o, stderr=e, timeout=3600).returncode
        except subprocess.TimeoutExpired:
            rc = -999
    msg = "%-28s rc %d  %6.1f s" % (tag, rc, time.time() - t)
    print(msg, flush=True)
    log.append(msg)


t0 = time.time()
for name, m in meta.items():
    if ONLY and name not in ONLY:
        continue
    f = HERE / (name + ".txt")
    if name.startswith("q8_"):
        c = str(CASE[m["expect"]])
        term = ",".join(map(str, m["stored_level_set"]))
        run(name + ".all_two", ["--file", f] + R + ["--all", "--list-case", c])
        run(name + ".all_plain", ["--file", f] + PLAIN + ["--all", "--list-case", c])
        run(name + ".term_two", ["--file", f] + R + ["--all", "--list-case", c, "--only-terminal", term])
        run(name + ".first_two", ["--file", f] + R)
    elif name.startswith("q8m_"):
        run(name + ".two", ["--file", f] + R)
        run(name + ".plain", ["--file", f] + PLAIN)
    elif name.startswith("p9_"):
        c = str(CASE[m["expect"]])
        term = ",".join(map(str, m["stored_level_set"]))
        run(name + ".term_two", ["--file", f] + R + DD6 + ["--all", "--list-case", c, "--only-terminal", term])
        run(name + ".term_plain", ["--file", f] + PLAIN + DD6 + ["--all", "--list-case", c, "--only-terminal", term])
for tag, opts in (() if ONLY else (("old_strong", ["--prune", "strong", "--require-strong", "--two-helper"]),)):
    for k in (1, 2, 3):
        run(tag + ".planted_all", ["--file", OLD / ("plant_case%d.txt" % k)] + opts + ["--all", "--list-case", str(k)], append=(k > 1))
    run(tag + ".mutants", ["--file", OLD / "mutant_instances.txt"] + opts)
    run(tag + ".planted_first", ["--file", OLD / "planted_instances.txt"] + opts)
    run(tag + ".planted_first", ["--file", OLD / "alt_instances.txt"] + opts, append=True)
log.append("total %.0f s" % (time.time() - t0))
(OUT / ("run_log_only.txt" if ONLY else "run_log.txt")).write_bytes(("\n".join(log) + "\n").encode("ascii"))
print(log[-1])
