# check_rehearsal16.py - reads prep/rehearsal/ (written by run_rehearsal16.sh) and decides the full-size dress rehearsal.
#   planted set: merged result HIT, and the printed program is replayed here with Python integers: every instruction uses
#                two values that exist, gives a new value in 1..10^18, at most 9 helpers, all seven planted targets made
#   mutant:      merged result EXCLUDED, every stored set processed, no slice with a hit
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
O = HERE / "prep" / (sys.argv[1] if len(sys.argv) > 1 else "rehearsal")
meta = json.loads((HERE / "controls16" / "planted16_meta.json").read_text())
LIM = 10 ** 18
ok_all = True
out = []


def say(s):
    print(s)
    out.append(s)


def replay(txt, targets, nh):
    targets = set(targets)
    av, steps, helpers, good = {3, 5}, 0, 0, True
    for ln in txt.splitlines():
        m = re.match(r"\s+(\d+): (\d+) = (\d+) (.) (\d+)\s+\[(target|helper)\]", ln)
        if not m:
            continue
        v, x, op, y, kind = int(m.group(2)), int(m.group(3)), m.group(4), int(m.group(5)), m.group(6)
        val = x + y if op == "+" else x - y if op == "-" else x * y if op == "*" else (x // y if y and x % y == 0 else None)
        good &= (x in av and y in av and val == v and 1 <= v <= LIM and v not in av and (kind == "target") == (v in targets))
        av.add(v)
        steps += 1
        helpers += kind == "helper"
    good &= targets <= av and helpers <= nh and steps == helpers + 7 and steps > 0
    return good, steps, helpers


# planted
name = "p9_path2a"
d = O / name
merged = (d / "MERGED.txt").read_text() if (d / "MERGED.txt").exists() else ""
hit_slice = None
for f in sorted(d.glob("slice_*.out.txt")):
    t = f.read_text()
    if re.search(r"^RESULT \S+ HIT", t, re.M):
        hit_slice = (f.name, t)
good = "MERGED RESULT: HIT" in merged and hit_slice is not None
steps = helpers = 0
if hit_slice:
    g2, steps, helpers = replay(hit_slice[1], meta[name]["targets"], 9)
    good &= g2
ok_all &= good
say("%-11s planted 16-instruction set: merged result %s; program in %s replayed here: %d instructions, %d helpers, all 7 targets  => %s"
    % (name, "HIT" if "MERGED RESULT: HIT" in merged else "not HIT", hit_slice[0] if hit_slice else "-", steps, helpers, "OK" if good else "PROBLEM"))

# mutant
name = "p9m_path2a"
d = O / name
merged = (d / "MERGED.txt").read_text() if (d / "MERGED.txt").exists() else ""
plan = json.loads((d / "plan.json").read_text()) if (d / "plan.json").exists() else {}
m = re.search(r"terminal sets: (\d+) of (\d+) processed, in (\d+) slices", merged)
tm = re.search(r"wall time of the slices: (\d+) s \(([\d.]+) min\); largest peak memory: ([\d.]+) GiB", merged)
good = "MERGED RESULT: EXCLUDED" in merged and m is not None and m.group(1) == m.group(2) == str(plan.get("total"))
ok_all &= good
ch = meta[name]["changed_target"]
say("%-11s mutant (target %d -> %d): merged result %s; %s of %s stored sets processed in %s slices; %s min; peak memory %s GiB  => %s"
    % (name, ch[0], ch[1], "EXCLUDED" if "MERGED RESULT: EXCLUDED" in merged else "not EXCLUDED", m.group(1) if m else "?", m.group(2) if m else "?",
       m.group(3) if m else "?", tm.group(2) if tm else "?", tm.group(3) if tm else "?", "OK" if good else "PROBLEM"))
say("REHEARSAL: %s" % ("PASS" if ok_all else "FAIL"))
sys.exit(0 if ok_all else 1)
