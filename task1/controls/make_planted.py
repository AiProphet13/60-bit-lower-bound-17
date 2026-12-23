# make_planted.py - three planted 15-instruction target sets (8 helpers + 7 targets), one per search case, plus one mutant each.
# Everything here is independent of the C++ solver: plain Python sets, written from the puzzle rules.
#   case 1: a target is computable after the first 6 helpers
#   case 2: no target after 6 helpers, one after 7
#   case 3: no target until all 8 helpers exist
# Checked here: every helper is one instruction from what exists before it; the classification above; all seven targets
# after 8 helpers; the two top targets are >= 2^58 - 1 and <= 10^18; no lower target divides a top target;
# min(top) > 2 * max(lower)  (the conditions under which the solver's strong prune is active).
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIM = 10 ** 18
STARTS = [3, 5]
P = lambda k: 1 << k


def direct(av, t):
    for a in av:
        for b in av:
            if a + b == t or a - b == t or a * b == t or (a % b == 0 and a // b == t):
                return True
    return False


def close(av, targets):
    av = set(av)
    changed = True
    while changed:
        changed = False
        for t in targets:
            if t not in av and direct(av, t):
                av.add(t)
                changed = True
    return av


def classify(helpers, targets):
    av = close(set(STARTS), targets)
    hits = [len(av & set(targets))]
    for h in helpers:
        assert h not in av and h not in targets, ("helper not new", h)
        assert 1 <= h <= LIM and direct(av, h), ("helper not one step away", h)
        av = close(av | {h}, targets)
        hits.append(len(av & set(targets)))
    return hits            # hits[k] = number of targets present after k helpers


def conditions(targets):
    t = sorted(targets)
    top, low = t[5:], t[:5]
    assert len(set(t)) == 7 and all(1 <= x <= LIM for x in t)
    assert min(top) >= P(58) - 1, "top targets must be at least 2^58 - 1"
    assert min(top) > 2 * max(low), "min(top) > 2*max(lower) fails"
    for a in top:
        for b in low:
            assert a % b != 0, ("a lower target divides a top target", a, b)
    assert not (set(t) & set(STARTS))
    return t


CHAIN6 = [8, 64, 4096, P(24), P(48), P(54)]
PLANTS = {
    # first target (2^54 + 5) right after 6 helpers; then 2^57, 2^58
    "plant_case1": dict(case=1, helpers=CHAIN6 + [P(57), P(58)],
                        targets=[P(34), P(34) + 3, P(34) + 8, P(52), P(54) + 5, P(58) + 3, P(58) + 5]),
    # first target (5 * 2^57) after 7 helpers; the 8th helper 3 * 2^57 gives the rest
    "plant_case2": dict(case=2, helpers=CHAIN6 + [P(57), 3 * P(57)],
                        targets=[3 * P(33), 3 * P(33) + 5, 3 * P(33) + 8, 3 * P(51), 3 * P(51) + 5, 3 * P(57) + 3, 5 * P(57)]),
    # nothing until the 8th helper 2^58
    "plant_case3": dict(case=3, helpers=CHAIN6 + [P(57), P(58)],
                        targets=[P(34), P(34) + 3, P(34) + 8, P(52), P(52) + 5, P(58) + 3, P(58) + 5]),
}
# one changed target each (index in the sorted list, amount added).
# History: the first mutant of case 3 was "+1" (2^52 + 6). The solver answered HIT with a real, different 15-instruction
# program (helpers 2, 6, 8, 64, 512, 2^18, 2^17, 2^58; replayed by hand and by check_controls.py), so that mutant was not
# impossible. It is kept below as "alt_case3" (expected HIT), and the case-3 mutant now uses an offset no short chain gives.
MUTANTS = {"mut_case1": ("plant_case1", 4, 1), "mut_case2": ("plant_case2", 4, 1), "mut_case3": ("plant_case3", 4, 999978)}
ALT = {"alt_case3": ("plant_case3", 4, 1)}


def line(name, targets):
    return "%s %d 8 2 7 %s %s G 3 2 2 3" % (name, LIM, " ".join(map(str, STARTS)), " ".join(map(str, sorted(targets))))


meta = {}
out_p, out_m = [], []
for name, d in PLANTS.items():
    t = conditions(d["targets"])
    hits = classify(d["helpers"], t)
    assert hits[8] == 7 and hits[7] < 7, (name, hits)
    assert all(h == 0 for h in hits[:6]), (name, "a target appears before the 6th helper", hits)
    case = 1 if hits[6] > 0 else (2 if hits[7] > 0 else 3)
    assert case == d["case"], (name, "planned case", d["case"], "actual", case, hits)
    meta[name] = dict(case=case, helpers=d["helpers"], targets=t, targets_present_after_k_helpers=hits)
    out_p.append(line(name, t))
    print("%-12s case %d  targets present after 0..8 helpers: %s" % (name, case, hits))
for name, (src, idx, delta) in MUTANTS.items():
    t = sorted(PLANTS[src]["targets"])
    old = t[idx]
    t[idx] = old + delta
    t = conditions(t)
    hits = classify(PLANTS[src]["helpers"], t)
    assert hits[8] < 7, (name, "the planted helpers still solve the mutant", hits)
    meta[name] = dict(mutant_of=src, changed_target=[old, old + delta], targets=t, planted_helpers_reach=hits[8])
    out_m.append(line(name, t))
    print("%-12s mutant of %s: target %d -> %d; the planted helpers now reach %d of 7 targets" % (name, src, old, old + delta, hits[8]))
out_a = []
for name, (src, idx, delta) in ALT.items():
    t = sorted(PLANTS[src]["targets"])
    old = t[idx]
    t[idx] = old + delta
    t = conditions(t)
    meta[name] = dict(variant_of=src, changed_target=[old, old + delta], targets=t)
    out_a.append(line(name, t))
for nm, ln in zip(PLANTS, out_p):
    (HERE / (nm + ".txt")).write_bytes((ln + "\n").encode("ascii"))
(HERE / "alt_instances.txt").write_bytes(("\n".join(out_a) + "\n").encode("ascii"))
(HERE / "planted_instances.txt").write_bytes(("\n".join(out_p) + "\n").encode("ascii"))
(HERE / "mutant_instances.txt").write_bytes(("\n".join(out_m) + "\n").encode("ascii"))
(HERE / "planted_meta.json").write_bytes(json.dumps(meta, indent=1).encode("ascii"))
print("written: planted_instances.txt, mutant_instances.txt, planted_meta.json")
