# test_run_slices.py SCRATCH_DIR - attacks on the slice driver (run_slices.py, version 2), each as a real experiment on a
# small problem (6 helpers, seconds). Every case states what the driver must do; the script prints PASS or FAIL per case.
# The cases come from the independent attack on driver version 1 (REVIEW-V3.md section 5) plus a real HIT.
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DRV = HERE / "run_slices.py"
SCR = Path(sys.argv[1]).resolve()
if SCR.exists():
    shutil.move(str(SCR), str(SCR) + "-old-%d" % int(time.time()))
SCR.mkdir(parents=True)
ARGS = ["--nh", "6", "--prune", "nonsquare", "--two-helper", "--threads", "1"]
ok_all = True


def drive(folder, nsl, sargs, env=None, py_opt=False):
    cmd = [sys.executable] + (["-O"] if py_opt else []) + ["-B", str(DRV), str(folder), str(nsl), "--"] + sargs
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=900, env=env)
    m = folder / "MERGED.txt"
    last = m.read_text().strip().splitlines()[-1] if m.exists() else "(no MERGED.txt)"
    return p.returncode, last, p.stdout


def case(name, cond, detail):
    global ok_all
    ok_all &= bool(cond)
    print("%-4s %-86s %s" % ("PASS" if cond else "FAIL", name, detail))


def fresh(tag, nsl=3):
    f = SCR / tag
    rc, last, _ = drive(f, nsl, ARGS)
    assert rc == 0 and last == "MERGED RESULT: EXCLUDED", (tag, rc, last)
    return f


f = fresh("base")
case("fresh run, 3 slices", True, "exit 0, EXCLUDED")
rc, last, out = drive(f, 3, ARGS)
case("same command again: nothing re-run, same verdict", rc == 0 and last == "MERGED RESULT: EXCLUDED" and " slice " not in out, "exit %d, %s" % (rc, last))

f = fresh("args_changed")
rc, last, out = drive(f, 3, ["--nh", "6", "--prune", "nonsquare", "--threads", "1"])
case("folder re-used with other solver arguments: refused, no verdict left standing", rc == 1 and last == "(no MERGED.txt)", "exit %d, %s" % (rc, last))
f = fresh("args_changed_O")
rc, last, out = drive(f, 3, ["--nh", "6", "--prune", "nonsquare", "--threads", "1"], env=dict(os.environ, PYTHONOPTIMIZE="1"), py_opt=True)
case("the same with python -O and PYTHONOPTIMIZE=1 (asserts off): still refused", rc == 1 and last == "(no MERGED.txt)", "exit %d, %s" % (rc, last))
f = fresh("slices_changed")
rc, last, out = drive(f, 2, ARGS)
case("slice count changed: refused", rc == 1 and last == "(no MERGED.txt)", "exit %d, %s" % (rc, last))

f = fresh("plan_deleted")
(f / "plan.json").rename(f / "plan.json.removed")
rc, last, out = drive(f, 3, ["--nh", "6", "--prune", "nonsquare", "--threads", "1"])
case("plan.json deleted, other arguments: refused (slice files without a plan)", rc == 1 and last == "(no MERGED.txt)", "exit %d, %s" % (rc, last))

f = fresh("slice_edited")
p = f / "slice_001.out.txt"
p.write_bytes(p.read_bytes().replace(b"full_hits=0 fingerprint", b"full_hits=0  fingerprint"))
rc, last, out = drive(f, 3, ARGS)
case("one slice output edited by one byte: not accepted, re-run, then EXCLUDED", rc == 0 and last == "MERGED RESULT: EXCLUDED" and "slice 2 of 3" in out, "exit %d, %s" % (rc, last))

f = fresh("slice_truncated")
p = f / "slice_001.out.txt"
p.write_bytes(p.read_bytes()[:-30])
rc, last, out = drive(f, 3, ARGS)
case("slice output cut inside the RESULT line: re-run, no crash", rc == 0 and last == "MERGED RESULT: EXCLUDED" and "slice 2 of 3" in out, "exit %d, %s" % (rc, last))

f = fresh("meta_rc")
m = f / "slice_002.meta.json"
d = json.loads(m.read_text())
d["rc"] = 1
m.write_bytes(json.dumps(d).encode())
rc, last, out = drive(f, 3, ARGS)
case("meta.json says the solver failed: slice re-run", rc == 0 and "slice 3 of 3" in out, "exit %d, %s" % (rc, last))
f = fresh("meta_missing")
(f / "slice_000.meta.json").rename(f / "slice_000.meta.json.removed")
rc, last, out = drive(f, 3, ARGS)
case("meta.json missing: slice re-run", rc == 0 and "slice 1 of 3" in out, "exit %d, %s" % (rc, last))

f = fresh("other_settings_slice")
g = SCR / "donor"
drive(g, 3, ["--nh", "6", "--prune", "nonsquare", "--threads", "1"])          # same terminal list, no collapse
shutil.copy2(g / "slice_001.out.txt", f / "slice_001.out.txt")
shutil.copy2(g / "slice_001.meta.json", f / "slice_001.meta.json")
rc, last, out = drive(f, 3, ARGS)
txt = (f / "slice_001.out.txt").read_text()
case("a slice made with other settings (same range, same fingerprint, valid hash) dropped in: re-run", rc == 0 and "slice 2 of 3" in out and "two_helper=1" in txt, "exit %d, %s" % (rc, last))

f = fresh("exe_changed")
P = json.loads((f / "plan.json").read_text())
P["exe_sha256"] = "0" * 64
(f / "plan.json").write_bytes(json.dumps(P).encode())
rc, last, out = drive(f, 3, ARGS)
case("the plan names another program build: refused", rc == 1 and last == "(no MERGED.txt)", "exit %d, %s" % (rc, last))

for bad in (["--pilot", "7"], ["--only-terminal", "3,5,8"], ["--range", "0", "0"]):
    rc, last, out = drive(SCR / ("smuggle" + bad[0].replace("-", "_")), 3, ARGS + bad)
    case("%s smuggled into the solver arguments: refused" % bad[0], rc == 1 and last == "(no MERGED.txt)", "exit %d, %s" % (rc, last))

f = fresh("failing_later_call")
rc, last, out = drive(f, 3, ARGS + ["--no-bound-filter"])
case("a failing later call leaves no older EXCLUDED standing", rc == 1 and last == "(no MERGED.txt)" and (f / "MERGED.previous.txt").exists(), "exit %d, %s" % (rc, last))

rc, last, out = drive(SCR / "one_slice", 1, ARGS)
case("one slice only", rc == 0 and last == "MERGED RESULT: EXCLUDED", "exit %d, %s" % (rc, last))
rc, last, out = drive(SCR / "zero_slices", 0, ARGS)
case("zero slices: refused", rc == 1 and last == "(no MERGED.txt)", "exit %d, %s" % (rc, last))

inst = SCR / "two_puzzles.txt"
inst.write_bytes(b"aaa 1000000 3 2 3 3 5 500009 777777 999983 G 3 1 1 1\nbbb 1000000 3 2 3 3 5 500009 777777 999983 G 3 1 1 1\n")
rc, last, out = drive(SCR / "two_puzzles", 2, ["--file", str(inst), "--threads", "1"])
case("a file with two puzzles: refused (no verdict for 'the first puzzle only')", rc == 1 and last == "(no MERGED.txt)", "exit %d, %s" % (rc, last))

hit = SCR / "solvable.txt"
hit.write_bytes(b"solvable 1000000 3 2 3 3 5 4096 4099 12288 G 3 1 1 1\n")        # 8, 64, 4096; 4099 = 4096 + 3; 12288 = 4096 * 3
rc, last, out = drive(SCR / "hit", 2, ["--file", str(hit), "--two-helper", "--threads", "1"])
case("a puzzle that HAS a program: HIT, exit code 10, never EXCLUDED", rc == 10 and last.startswith("MERGED RESULT: HIT"), "exit %d, %s" % (rc, last))

print("DRIVER SELF-TEST: %s" % ("PASS" if ok_all else "FAIL"))
sys.exit(0 if ok_all else 1)
