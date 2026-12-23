# oracle_spotcheck16.py [N_RANDOM] [SEED] - a small INDEPENDENT check at full 60-bit size.
# The independent oracle of task1 (plain memoised search over all instruction orders, no canonical form, no lemma, written
# by another worker who never saw the solver) cannot decide 9 helpers from {3, 5}. But it can decide the LAST THREE helpers
# from a given set of 6 earlier helpers. The 16-instruction result says: from NO set of 6 helpers can the seven real targets
# be completed with 3 more. This script lets the oracle test that statement on a sample of 6-helper sets:
#   * N_RANDOM random sets, biased towards large values (the sets that come closest), each a valid 6-helper program
#   * hand-made structured sets (chains of powers, prefixes of the known 23-instruction program)
#   every one of them must come back EXCLUDED; a single HIT would be a 16-instruction program and would refute the result
# Positive and negative controls at the same size: the planted 16-instruction sets of controls16/ (stored set + planted
# targets must be HIT; stored set + mutated targets must be EXCLUDED).
# This is a spot check of a few hundred sets out of millions. It is evidence that an unrelated program agrees on real
# data at full size, not a second proof.
import json
import random
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORACLE = HERE.parent / "task1" / "oracle" / "oracle_small.exe"
OUT = HERE / "prep" / "oracle16"
OUT.mkdir(parents=True, exist_ok=True)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 220
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 16
LIM = 10 ** 18
REAL = [1000000007, 1000000012, 2000000014, 1000000000039, 1000000000044, 2 ** 58 - 1, 2 ** 58 + 2]
rng = random.Random(SEED)


def ops(a, b):
    out = {a + b, a * b}
    if a != b:
        out.add(abs(a - b))
    hi, lo = max(a, b), min(a, b)
    if hi % lo == 0:
        out.add(hi // lo)
    return {v for v in out if 1 <= v <= LIM}


def next_vals(av, T):
    s = sorted(av)
    return sorted({v for i, a in enumerate(s) for b in s[i:] for v in ops(a, b)} - set(av) - set(T))


def close(av, T):
    av = set(av)
    changed = True
    while changed:
        changed = False
        s = sorted(av)
        for t in T:
            if t not in av and any(t in ops(a, b) for i, a in enumerate(s) for b in s[i:]):
                av.add(t)
                changed = True
    return av


def program(helpers, T):
    """the value set after these helpers, or None if one of them is not a single new instruction"""
    av = close({3, 5}, T)
    for h in helpers:
        if h in av or h in T or h not in next_vals(av, T):
            return None
        av = close(av | {h}, T)
    return av


def random_set(T):
    av = close({3, 5}, T)
    for _ in range(6):
        c = next_vals(av, T)
        if rng.random() < 0.65:
            h = c[min(len(c) - 1, int(len(c) * (0.75 + 0.25 * rng.random())))]
        else:
            h = rng.choice(c)
        av = close(av | {h}, T)
    return av


P = lambda k: 1 << k
STRUCTURED = [
    [8, 64, 4096, P(24), P(48), P(54)], [8, 64, 4096, P(24), P(48), P(51)], [8, 64, 4096, P(24), P(48), P(49)],
    [8, 64, 128, P(14), P(28), P(29)], [8, 64, 128, P(14), P(28), P(56)], [8, 64, 512, P(18), P(36), P(54)],
    [8, 64, 128, P(14), P(15), P(29)], [8, 64, 4096, P(13), P(26), P(29)], [2, 4, 16, 256, P(16), P(32)],
    [9, 81, 6561, 43046721, 43046721 ** 2, 15], [8, 25, 125, 1000, 1000000, 10 ** 12], [8, 25, 125, 1000, 1000000, 10 ** 9],
    [25, 625, 390625, 390625 ** 2, 8, 64], [8, 64, 128, P(14), P(28), P(35)], [8, 64, 128, P(14), P(28), P(42)],
    [8, 40, 200, 1000, 1000000, 10 ** 12], [8, 64, 512, P(18), P(36), P(45)], [2, 1, 8, 64, 4096, P(24)],
]
lines, kinds = [], {}
seen = set()


def add(name, av, T, kind):
    key = (tuple(sorted(av)), tuple(T))
    if key in seen:
        return
    seen.add(key)
    st = sorted(v for v in av if v not in T)
    tg = sorted(t for t in T if t not in av)
    lines.append("%s %d 3 %d %d %s %s" % (name, LIM, len(st), len(tg), " ".join(map(str, st)), " ".join(map(str, tg))))
    kinds[name] = kind


for i, h in enumerate(STRUCTURED):
    av = program(h, REAL)
    assert av is not None, ("structured set %d is not a valid 6-helper program" % i, h)
    add("s%03d" % i, av, REAL, "real targets, structured set")
k = 0
while sum(1 for v in kinds.values() if v.startswith("real targets, random")) < N:
    k += 1
    add("r%04d" % k, random_set(REAL), REAL, "real targets, random set")
meta = json.loads((HERE / "controls16" / "planted16_meta.json").read_text())
for name, m in meta.items():
    if m["nh"] != 9:
        continue
    src = meta[m["mutant_of"]] if "mutant_of" in m else m
    add("c_" + name, set(src["stored_level_set"]), m["targets"], "control: planted set, expect %s" % ("EXCLUDED" if "mutant_of" in m else "HIT"))
(OUT / "oracle_in.txt").write_bytes(("\n".join(lines) + "\n").encode("ascii"))
t0 = time.time()
with open(OUT / "oracle_out.txt", "wb") as o, open(OUT / "oracle_err.txt", "wb") as e:
    rc = subprocess.run([str(ORACLE), str(OUT / "oracle_in.txt"), "300"], stdout=o, stderr=e, timeout=6 * 3600).returncode
sec = time.time() - t0
res = dict(ln.split() for ln in (OUT / "oracle_out.txt").read_text().splitlines() if len(ln.split()) == 2)
rep, ok = [], rc == 0
for kind in sorted(set(kinds.values())):
    names = [n for n in kinds if kinds[n] == kind]
    cnt = {}
    for n in names:
        cnt[res.get(n, "MISSING")] = cnt.get(res.get(n, "MISSING"), 0) + 1
    want = "HIT" if kind.endswith("HIT") else "EXCLUDED"
    good = cnt == {want: len(names)}
    ok &= good
    rep.append("%-4s %-44s %4d sets: %s" % ("PASS" if good else "FAIL", kind, len(names), cnt))
big = sum(1 for ln in lines if ln[0] in "rs" and max(int(x) for x in ln.split()[5:5 + int(ln.split()[3])]) >= 660562)
rep.append("sets with real targets whose largest value is at least 660562 (the S1 bound for one helper left): %d of %d" % (big, sum(1 for n in kinds if n[0] in "rs")))
rep.append("oracle: exit code %d, %.0f s on one thread, question per set: all targets with at most 3 more helpers, values up to 10^18" % (rc, sec))
rep.append("ORACLE SPOT CHECK AT 16 INSTRUCTIONS: %s" % ("PASS" if ok else "FAIL"))
(HERE / "prep" / "final" / "19-ORACLE-SPOTCHECK-16.txt").write_bytes(("\n".join(rep) + "\n").encode("ascii"))
print("\n".join(rep))
sys.exit(0 if ok else 1)
