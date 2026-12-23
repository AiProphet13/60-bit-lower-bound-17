# make_planted16.py - planted target sets for the v3 solver, written from the puzzle rules only (plain Python sets,
# nothing shared with the C++ program).
#   NH = 9 (16 instructions): p9_early, p9_mid7, p9_path1, p9_path2a, p9_path2b      + mutants p9m_path2a, p9m_path2b
#   NH = 8 (15 instructions, no target is a perfect square, so the non-square prune is active):
#                             q8_path1, q8_path2a, q8_path2b                          + mutants q8m_*
# Every planted set comes with its helper list. Checked here for every one of them:
#   * each helper is ONE new instruction from what exists before it, and all seven targets exist after the last helper;
#   * the conditions the solver's prunes need: 7 distinct targets, min(top) > 2 * max(lower), no lower target divides a
#     top target, no target is a perfect square, starts below sqrt(min top);
#   * the search path the set is meant to exercise (label "expect"), decided by brute force from the definitions in
#     LEMMAS-V3.md: is a target present with two helpers left, is every group forcing, and how the first target of each
#     group uses the last two helpers h1, h2:
#        early        a target exists already at the stored level (6 helpers)
#        mid7         (NH = 9) first target after the 7th helper: the collapse must NOT be used there
#        path1        first target right after h1                      -> Path 1
#        path2a       no target after h1; two groups get their first target from two different operations of (h1, h2)
#                                                                      -> Path 2a
#        path2b_beta  no target after h1; two groups get their first target from h2 and an older value; h2 is NOT one
#                     instruction from the set before h1               -> Path 2b (beta)
#   p9_path2a / q8_path2a are also TIGHT for the non-square growth bound: the largest value with two helpers left is 1000
#   and the bound is ceil(sqrt(999000)) = 1000; with one helper left the largest value is 999000 = the bound itself.
import json
from math import isqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIM = 10 ** 18
STARTS = [3, 5]
SIZES = [2, 2, 3]                      # top, middle, low: counted from the largest target down
P = lambda k: 1 << k


def ops(a, b):
    """every value ONE instruction makes from the values a and b (either order; a may equal b)"""
    out = {a + b, a * b}
    if a != b:
        out.add(abs(a - b))
    hi, lo = max(a, b), min(a, b)
    if hi % lo == 0:
        out.add(hi // lo)
    return {v for v in out if 1 <= v <= LIM}


def direct(av, t):
    av = sorted(av)
    return any(t in ops(a, b) for i, a in enumerate(av) for b in av[i:])


def close(av, T):
    av = set(av)
    changed = True
    while changed:
        changed = False
        for t in T:
            if t not in av and direct(av, t):
                av.add(t)
                changed = True
    return av


def groups_of(T):
    t = sorted(T, reverse=True)
    out, k = [], 0
    for s in SIZES:
        out.append(set(t[k:k + s]))
        k += s
    return out


def conditions(T):
    t = sorted(T)
    assert len(set(t)) == 7 and all(1 <= x <= LIM for x in t) and not (set(t) & set(STARTS)), "targets"
    top, mid, low = groups_of(t)
    lower = mid | low
    assert min(top) > 2 * max(lower), "C1: min(top) > 2 * max(lower) fails"
    assert all(a % b for a in top for b in lower), "C2: a lower target divides a top target"
    assert all(isqrt(x) ** 2 != x for x in t), "C4: a target is a perfect square"
    assert all(s * s < min(top) for s in STARTS), "C3"
    return t


def analyse(nh, helpers, targets):
    T = conditions(targets)
    assert len(helpers) == nh
    av = close(set(STARTS), T)
    hits, sets = [len(av & set(T))], [set(av)]
    for h in helpers:
        assert h not in av and h not in T and 1 <= h <= LIM and direct(av, h), ("helper is not one new instruction", h)
        av = close(av | {h}, T)
        hits.append(len(av & set(T)))
        sets.append(set(av))
    assert hits[nh] == 7 and hits[nh - 1] < 7, hits
    K, h1, h2 = sets[nh - 2], helpers[nh - 2], helpers[nh - 1]
    G = groups_of(T)
    info = dict(targets_present_after_k_helpers=hits, stored_level_set=sorted(sets[6]))
    if hits[6] > 0:
        label = "early"
    elif hits[nh - 2] > 0:
        label = "mid7"
    else:
        forcing = [not any(direct(K | (set(T) - g), t) for t in g) for g in G]
        assert all(forcing), ("a group is not forcing with two helpers left", forcing)
        t1 = [any(t in ops(h1, x) for t in g for x in (K | (set(T) - g) | {h1})) for g in G]
        t2 = [any(t in ops(h2, x) for t in g for x in (K | (set(T) - g) | {h2})) for g in G]
        t12 = [sorted(t for t in g if t in ops(h1, h2)) for g in G]
        h2_from_K = direct(K, h2)
        h2_from_h1 = any(h2 in ops(h1, x) for x in K | {h1})
        info.update(first_target_uses_h1=t1, first_target_uses_h2=t2, targets_made_from_h1_and_h2=t12,
                    h2_one_instruction_from_the_set_before_h1=h2_from_K, largest_with_two_left=max(K), largest_with_one_left=max(K | {h1}))
        if hits[nh - 1] > 0:
            assert any(t1)
            label = "path1"
        elif sum(1 for x in t12 if x) >= 2:
            assert not any(t1)
            label = "path2a"
        elif sum(t2) >= 2 and not h2_from_K and h2_from_h1:
            assert not any(t1)
            label = "path2b_beta"
        else:
            label = "other"
    return T, label, info


CHAIN6 = [8, 64, 4096, P(24), P(48), P(54)]
B = 1000 * 999                 # 999000
A = B * B                      # 998001000000
PLANTS = {
    # first design (chain of powers of two with the target 2^54 + 5) had 599 completions under its stored set; the program
    # lists at most 200 witnesses, so the planted helper set was not in the list. This design has only a few completions.
    "p9_early": dict(nh=9, expect="early", helpers=[8, 25, 125, 1000, 2, 1, 999, B, A],
                     targets=[1001, A - B, A - B + 2, A + B, A + B + 25, A * B, A * B + 125]),
    "p9_mid7": dict(nh=9, expect="mid7", helpers=CHAIN6 + [P(57), P(58), P(59)],
                    targets=[P(35), P(35) + 3, P(35) + 8, P(53), P(57) + 5, P(59) + 3, P(59) + 5]),
    "p9_path1": dict(nh=9, expect="path1", helpers=CHAIN6 + [P(57), P(58), P(59)],
                     targets=[P(35), P(35) + 3, P(35) + 8, P(58) - 5, P(58) - 3, P(59) + 3, P(59) + 5]),
    "p9_path2a": dict(nh=9, expect="path2a", helpers=[8, 25, 125, 1000, 2, 1, 999, B, A],
                      targets=[A - B - 8, A - B, A - B + 2, A + B, A + B + 25, A * B, A * B + 125]),
    "p9_path2b": dict(nh=9, expect="path2b_beta", helpers=CHAIN6 + [P(57), P(58), P(59)],
                      targets=[P(35), P(35) + 3, P(35) + 8, P(53), P(53) + 5, P(59) + 3, P(59) + 5]),
    "q8_path1": dict(nh=8, expect="path1", helpers=CHAIN6 + [P(57), P(58)],
                     targets=[P(33), P(33) + 3, P(33) + 8, P(57) - 5, P(57) - 3, P(58) + 3, P(58) + 5]),
    "q8_path2a": dict(nh=8, expect="path2a", helpers=[8, 25, 125, 1000, 1, 999, B, A],
                      targets=[A - B - 8, A - B, A - B + 1, A + B, A + B + 25, A * B, A * B + 125]),
    "q8_path2b": dict(nh=8, expect="path2b_beta", helpers=[8, 25, 125, 1000, 1, 999, B, A],
                      targets=[A - 1000, A - 999, A - 125, A + 999, A + 1000, 1000 * A, 1000 * A + 125]),
}
# one target moved (index in the sorted list, amount): the planted helpers no longer give all seven targets
MUTANTS = {
    "q8m_path1": ("q8_path1", 5, 999978), "q8m_path2a": ("q8_path2a", 5, 999978), "q8m_path2b": ("q8_path2b", 5, 999978),
    "p9m_path2a": ("p9_path2a", 5, 999978), "p9m_path2b": ("p9_path2b", 5, 999978),
}


def line(name, nh, targets):
    return "%s %d %d 2 7 %s %s G 3 2 2 3" % (name, LIM, nh, " ".join(map(str, STARTS)), " ".join(map(str, sorted(targets))))


meta = {}
for name, d in PLANTS.items():
    T, label, info = analyse(d["nh"], d["helpers"], d["targets"])
    assert label == d["expect"], (name, "expected", d["expect"], "found", label, info)
    meta[name] = dict(nh=d["nh"], expect=label, helpers=d["helpers"], targets=T, **info)
    (HERE / (name + ".txt")).write_bytes((line(name, d["nh"], T) + "\n").encode("ascii"))
    print("%-10s NH=%d  %-11s targets present after 0..%d helpers: %s" % (name, d["nh"], label, d["nh"], info["targets_present_after_k_helpers"]))
for name, (src, idx, delta) in MUTANTS.items():
    d = PLANTS[src]
    t = sorted(d["targets"])
    old = t[idx]
    t[idx] = old + delta
    T = conditions(t)
    av = close(set(STARTS), T)
    for h in d["helpers"]:
        if h in av or h in T or not direct(av, h):
            break
        av = close(av | {h}, T)
    reach = len(av & set(T))
    assert reach < 7, (name, "the planted helpers still solve the mutant")
    meta[name] = dict(nh=d["nh"], mutant_of=src, changed_target=[old, old + delta], targets=T, planted_helpers_reach=reach)
    (HERE / (name + ".txt")).write_bytes((line(name, d["nh"], T) + "\n").encode("ascii"))
    print("%-10s NH=%d  mutant of %s: target %d -> %d; the planted helpers now reach %d of 7" % (name, d["nh"], src, old, old + delta, reach))
(HERE / "planted16_meta.json").write_bytes(json.dumps(meta, indent=1).encode("ascii"))
print("written: %d instance files and planted16_meta.json" % len(meta))
