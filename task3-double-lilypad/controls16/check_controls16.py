# check_controls16.py - reads the outputs of run_controls16.py (folder out/) and decides the teeth check of the v3 solver.
# Independent of the solver's code: it only reads printed lines and replays printed programs with Python integers.
#   planted sets (q8_*, p9_*): RESULT HIT, at least one hit of the planned case, the planted helper set listed under that
#       case, the planned collapse path counted at least once, and the number of sets with two helpers left that have a
#       completion is the SAME with the collapse and with plain enumeration
#   mutants: RESULT EXCLUDED with and without the collapse
#   the old 15-instruction controls of task1: decided by task1's own check_controls.py on the v3 outputs
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
OLD = HERE.parent.parent / "task1" / "controls"
meta = json.loads((HERE / "planted16_meta.json").read_text())
LIM = 10 ** 18
CASE = {"early": 1, "mid7": 2, "path1": 2, "path2a": 3, "path2b_beta": 3}
PATHKEY = {"path1": "hits_path1", "path2a": "hits_path2a", "path2b_beta": "hits_path2b_beta"}
lines_out, ok_all = [], True


def say(s):
    print(s)
    lines_out.append(s)


def text(tag):
    p = OUT / (tag + ".out.txt")
    return p.read_text() if p.exists() else ""


def result(txt):
    m = re.search(r"^RESULT \S+ (\S+)", txt, re.M)
    return m.group(1) if m else "NO_RESULT"


def kv(txt, tag):
    for ln in txt.splitlines():
        if ln.startswith(tag + " "):
            return {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", ln)}
    return {}


def case_counts(txt):
    m = re.search(r"full_hits=(\d+) \(early (\d+), case1 (\d+), case2 (\d+), case3 (\d+)\)", txt)
    return [int(x) for x in m.groups()] if m else None


def witness_has(txt, case, helpers):
    want = sorted(helpers)
    for ln in txt.splitlines():
        m = re.match(r"WITNESS case=(\d+) helpers=(\d+) : (.*)", ln)
        if m and int(m.group(1)) == case and sorted(int(x) for x in m.group(3).split()) == want:
            return True
    return False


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


for name, m in meta.items():
    if "expect" not in m:
        continue
    case, exp = CASE[m["expect"]], m["expect"]
    big = name.startswith("p9_")
    a_two = text(name + (".term_two" if big else ".all_two"))
    a_plain = text(name + (".term_plain" if big else ".all_plain"))
    t_two = text(name + ".term_two")
    cc = case_counts(a_two)
    th, d2, d1 = kv(a_two, "TWOHELPER"), kv(a_two, "DEPTHS"), kv(a_plain, "DEPTHS")
    listed = witness_has(t_two, case, m["helpers"]) or witness_has(a_two, case, m["helpers"])
    path_ok = True if exp not in PATHKEY else th.get(PATHKEY[exp], 0) >= 1
    if exp in ("early", "mid7"):
        path_ok = th.get("not_collapsed", 0) >= 1
    same = (d2.get("prelast_states_with_hit") == d1.get("prelast_states_with_hit") and d2.get("terminals_with_hit") == d1.get("terminals_with_hit")
            and d2.get("prelast_states_with_hit", 0) >= 1)
    good = result(a_two) == "HIT" and result(a_plain) == "HIT" and cc is not None and cc[1 + case] >= 1 and listed and path_ok and same
    extra = ""
    if not big:
        g2, steps, helpers = replay(text(name + ".first_two"), m["targets"], m["nh"])
        good &= g2 and result(text(name + ".first_two")) == "HIT"
        extra = "; first-hit program replayed here (%d instructions, %d helpers): %s" % (steps, helpers, "ok" if g2 else "PROBLEM")
    ok_all &= good
    say("%-10s NH=%d %-11s %s: result %s, hits by case %s, planted helper set listed under case %d: %s, planned path counted: %s (%s), "
        "sets with a completion, collapse vs plain: %s vs %s%s  => %s"
        % (name, m["nh"], exp, "one stored set" if big else "full run", result(a_two), cc, case, listed, path_ok,
           " ".join("%s=%d" % (k, th.get(k, 0)) for k in ("hits_path1", "hits_path2a", "hits_path2b_alpha", "hits_path2b_beta", "collapsed", "not_collapsed")),
           d2.get("prelast_states_with_hit"), d1.get("prelast_states_with_hit"), extra, "OK" if good else "PROBLEM"))

for name, m in meta.items():
    if "mutant_of" not in m or not name.startswith("q8m_"):
        continue
    r2, r1 = result(text(name + ".two")), result(text(name + ".plain"))
    good = r2 == "EXCLUDED" and r1 == "EXCLUDED"
    ok_all &= good
    say("%-10s NH=%d mutant of %s (target %d -> %d): with the collapse %s, plain %s  => %s"
        % (name, m["nh"], m["mutant_of"], m["changed_target"][0], m["changed_target"][1], r2, r1, "OK" if good else "PROBLEM"))

for tag, label in (("old_strong", "strong prune + collapse"),):
    p = subprocess.run([sys.executable, "-B", str(OLD / "check_controls.py"), str(OUT / (tag + ".planted_all.out.txt")),
                        str(OUT / (tag + ".mutants.out.txt")), str(OUT / (tag + ".planted_first.out.txt"))], capture_output=True, text=True, timeout=300)
    good = p.returncode == 0 and "TEETH CHECK: PASS" in p.stdout
    ok_all &= good
    say("old 15-instruction controls of task1, %s:" % label)
    for ln in p.stdout.splitlines():
        say("    " + ln[:230])
    say("    => %s" % ("OK" if good else "PROBLEM"))

say("TEETH CHECK V3: %s" % ("PASS" if ok_all else "FAIL"))
(HERE / "CONTROLS16-RESULT.txt").write_bytes(("\n".join(lines_out) + "\n").encode("ascii", "replace"))
sys.exit(0 if ok_all else 1)
