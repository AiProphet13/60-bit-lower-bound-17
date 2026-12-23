# check_controls.py PLANTED_ALL_OUTPUT MUTANT_OUTPUT [PLANTED_FIRSTHIT_OUTPUT]
# Reads the solver's printed output and decides the teeth check. Independent of the solver's code.
#   planted (run with --all --list-case K): RESULT HIT, at least one full hit counted for the planned case, and a WITNESS
#                             line with that case whose helper set is exactly the planted helper set
#   mutants: RESULT EXCLUDED
#   optional third file (planted, first hit only): every PROGRAM block is replayed here step by step
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
meta = json.loads((HERE / "planted_meta.json").read_text())
LIM = 10 ** 18
ok_all = True


def blocks(text):
    cur, out = None, {}
    for ln in text.splitlines():
        m = re.match(r"INSTANCE (\S+) ", ln)
        if m:
            cur = m.group(1)
            out[cur] = []
        if cur:
            out[cur].append(ln)
    return out


def result(lines):
    for ln in lines:
        m = re.match(r"RESULT \S+ (\S+)", ln)
        if m:
            return m.group(1)
    return "NO_RESULT"


pb = blocks(Path(sys.argv[1]).read_text())
for name in ("plant_case1", "plant_case2", "plant_case3"):
    lines = pb.get(name, [])
    res = result(lines)
    case = meta[name]["case"]
    want = sorted(meta[name]["helpers"])
    counts = None
    for ln in lines:
        m = re.search(r"full_hits=(\d+) \(early (\d+), case1 (\d+), case2 (\d+), case3 (\d+)\)", ln)
        if m:
            counts = [int(x) for x in m.groups()]
    found = False
    for ln in lines:
        m = re.match(r"WITNESS case=(\d+) helpers=(\d+) : (.*)", ln)
        if m and int(m.group(1)) == case and sorted(int(x) for x in m.group(3).split()) == want:
            found = True
    good = res == "HIT" and counts is not None and counts[1 + case] >= 1 and found
    ok_all &= good
    print("%-12s planned case %d: result %s, full hits %s (total, early, case1, case2, case3), planted helper set listed with case %d: %s  => %s"
          % (name, case, res, counts, case, found, "OK" if good else "PROBLEM"))

mb = blocks(Path(sys.argv[2]).read_text())
for name in ("mut_case1", "mut_case2", "mut_case3"):
    res = result(mb.get(name, []))
    good = res == "EXCLUDED"
    ok_all &= good
    ch = meta[name]["changed_target"]
    print("%-12s (one target changed: %d -> %d): result %s  => %s" % (name, ch[0], ch[1], res, "OK" if good else "PROBLEM"))

if len(sys.argv) > 3:
    fb = blocks(Path(sys.argv[3]).read_text())
    for name, lines in fb.items():
        targets = set(meta[name]["targets"])
        av = {3, 5}
        steps = helpers = 0
        good = True
        for ln in lines:
            m = re.match(r"\s+(\d+): (\d+) = (\d+) (.) (\d+)\s+\[(target|helper)\]", ln)
            if not m:
                continue
            v, x, op, y, kind = int(m.group(2)), int(m.group(3)), m.group(4), int(m.group(5)), m.group(6)
            val = x + y if op == "+" else x - y if op == "-" else x * y if op == "*" else (x // y if y and x % y == 0 else None)
            good &= (x in av and y in av and val == v and 1 <= v <= LIM and v not in av and (kind == "target") == (v in targets))
            av.add(v)
            steps += 1
            helpers += kind == "helper"
        good &= targets <= av and helpers <= 8 and steps == helpers + 7
        ok_all &= good
        print("%-12s printed program replayed here: %d instructions, %d helpers, all 7 targets: %s  => %s" % (name, steps, helpers, targets <= av, "OK" if good else "PROBLEM"))

print("TEETH CHECK:", "PASS" if ok_all else "FAIL")
sys.exit(0 if ok_all else 1)
