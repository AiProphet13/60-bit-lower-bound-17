# difftest.py [N_BASE] [SEED] [KINDS] [OUTPUT_SUBFOLDER] - differential test of the helper-search solver against the independent oracle.
#
# For N_BASE small random puzzles (starts, limit, targets, random target grouping) the oracle (plain memoised search, no
# tricks, written by another worker who never saw the solver) decides every helper budget NH = 0..NHmax. From that the
# smallest sufficient budget NH* is known. The solver is then run at NH* (a TIGHT yes: few solutions exist, so a wrongly
# pruned solution shows up as a false EXCLUDED) and at NH* - 1 (a TIGHT no), in every mode:
#   default (strong prune, bound filter, closure shortcut cross-checked), weak prune, no prune + no bound filter,
#   count-all, and "dedup one level deeper" (--dd NH-1).
# With the environment variable DIFFTEST_V3=1 (solver v3, task3-double-lilypad) also: non-square prune, two-helper collapse
# under every prune, streaming with --dd NH-3, and a comparison of the count-all runs with and without the collapse
# (the number of sets with two helpers left that have a completion must be the same).
# Any disagreement with the oracle is a bug in one of the two programs.
#
# Instance kinds (letters of KINDS, drawn at random):
#   A planted program, B planted with one target moved by 1 or 2, C like A, D random targets, T tiny universe / deeper budgets,
#   E tall (a few big targets above small ones), F tall with LARGE lower targets (the strong prune cuts more than the weak one),
#   Q last helper tied to a target by a QUOTIENT (t = x / h or t = h / x: the two rarest inverse forms),
#   G squaring chains where sqrt(min top) is far above the smallest target and the first target comes before the last helper
#     (the min(Tmin, Gh) in the strong threshold matters),
#   S four starts, several easy targets and a hard one (value sets of 9 or more values at the deduplicated levels),
#   P two last helpers h1, h2 with three or four single-target groups whose targets are built from h1, from h2 or from both
#     (the type patterns of the two-helper collapse),
#   N tall instances whose targets are products of two DIFFERENT large values (the non-square bound near its limit).
#   R last two helpers h1, h2 where one divides the other and the quotient is new: one target is the quotient, one is the
#     sum, difference or product of the two, the third comes from h2 and an older value; h2 is not one instruction
#     from the set before h1 (the three quotient systems of the collapse's pair table).
#   V like R, built so that the planned program is reachable ONLY through the pair (h1, h2) with the two targets
#     max - min and max / min: h2 = x - h1 or x / h1 for an older value x, every target forcing, h1 tied to no target
#     through an older value (the difference + quotient system of the pair table, which kind R did not reach).
# Three fixed instances found through the code reviewer's surviving mutants are always added (gap05, gap06, gap25).
import collections
import os
import random
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
T1 = HERE.parent
SOLVER = Path(os.environ.get("DIFFTEST_SOLVER", str(T1 / "eden_record_bound15_lilypad.exe")))   # the variable is for v3 and for mutation checks
ORACLE = T1 / "oracle" / "oracle_small.exe"
V3 = os.environ.get("DIFFTEST_V3", "") == "1"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 6000
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 20261223
KINDS = sys.argv[3] if len(sys.argv) > 3 else "AABBCDEEET"
OUT = Path(os.environ.get("DIFFTEST_OUTROOT", str(HERE))) / (sys.argv[4] if len(sys.argv) > 4 else "run1")
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(SEED)


def one_step(av, lim):
    out = set()
    for a in av:
        for b in av:
            for v in (a + b, a - b, a * b, (a // b if a % b == 0 else 0)):
                if 1 <= v <= lim and v not in av:
                    out.add(v)
    return out


def rand_program(starts, lim, steps, grow):
    av, order = set(starts), []
    for _ in range(steps):
        c = sorted(one_step(av, lim))
        if not c:
            break
        if grow and rng.random() < 0.6:
            v = c[min(len(c) - 1, int(len(c) * (0.7 + 0.3 * rng.random())))]      # prefer large values
        else:
            v = rng.choice(c)
        av.add(v)
        order.append(v)
    return order


def groups(nt, force_two=False):
    k = rng.choice([2, 3]) if force_two else rng.choice([1, 2, 3])
    k = min(k, nt)
    cuts = sorted(rng.sample(range(1, nt), k - 1)) if k > 1 else []
    return [b - a for a, b in zip([0] + cuts, cuts + [nt])]


def base(i, kind, lim, starts, targets, nhmax, sizes=None, force_two=False, single_groups=False):
    targets = sorted({t for t in targets if 1 <= t <= lim and t not in starts})
    if not targets:
        return None
    if single_groups:
        sizes = [1] * len(targets)
    elif sizes is None or sum(sizes) != len(targets):
        sizes = groups(len(targets), force_two=(force_two and len(targets) >= 2))
    return dict(id="b%05d%s" % (i, kind), lim=lim, starts=sorted(starts), targets=targets, sizes=sizes, nhmax=nhmax)


def make_q(i):
    starts = sorted(rng.sample(range(2, 41), rng.choice([2, 2, 3])))
    lim = rng.choice([400, 2000, 10000, 1000000])
    nhmax = 3 if lim <= 10000 else 2
    order = rand_program(starts, lim, rng.randint(0, nhmax - 1), grow=False)
    av = set(starts) | set(order)
    cands = []
    for h in one_step(av, lim):
        for x in av:
            if x % h == 0 and x // h >= 2 and x // h not in av and x // h != h:
                cands.append((h, x // h))              # t = x / h
            if h % x == 0 and h // x >= 2 and h // x not in av and h // x != h:
                cands.append((h, h // x))              # t = h / x
    if not cands:
        return None
    h, t = rng.choice(sorted(cands))
    targets = [t]
    r = rng.random()
    if r < 0.35:
        targets.append(t + rng.choice(starts))
    elif r < 0.6 and order:
        targets.append(rng.choice(order))
    if rng.random() < 0.25:
        targets.append(t * rng.choice(starts))
    return base(i, "Q", lim, starts, targets, nhmax)


def make_g(i):
    starts = sorted(rng.sample(range(2, 8), 2))
    lim = 10 ** rng.choice([9, 12, 15])
    order = rand_program(starts, 60, rng.randint(0, 1), grow=False)
    av = set(starts) | set(order)
    v = max(av)
    h1 = v * rng.choice(sorted(av))
    if h1 in av:
        return None
    lows, cur = [], h1
    for _ in range(rng.randint(1, 2)):
        nxt = cur * (cur if rng.random() < 0.8 else rng.choice(sorted(av)))
        if nxt * nxt > lim or nxt in av or nxt == cur:
            break
        lows.append(nxt)
        cur = nxt
    if not lows:
        return None
    h_last = cur * cur
    s = rng.choice(starts)
    tops = [h_last + s] if rng.random() < 0.7 else [h_last - s]
    if rng.random() < 0.3:
        tops.append(tops[0] + rng.choice(starts))
    targets = lows + tops
    if len(set(targets)) != len(targets) or max(targets) > lim:
        return None
    ntop = len(tops)
    return base(i, "G", lim, starts, targets, len(order) + 2, sizes=[ntop, len(targets) - ntop])


def make_s(i):
    starts = sorted(rng.sample(range(2, 10), 4))
    lim = rng.choice([40, 60, 100])
    easy_pool = sorted(one_step(set(starts), lim))
    if len(easy_pool) < 4:
        return None
    easy = rng.sample(easy_pool, rng.choice([3, 4]))
    order = rand_program(starts, lim, rng.randint(4, 7), grow=True)
    hard = [v for v in order[-2:] if v not in easy]
    if not hard:
        return None
    return base(i, "S", lim, starts, easy + hard[-rng.choice([1, 2]):], 5)


def op_results(a, b, lim):
    out = set()
    for x, y in ((a, b), (b, a)):
        for v in (x + y, x - y, x * y, (x // y if y and x % y == 0 else 0)):
            if 2 <= v <= lim:
                out.add(v)
    return out


def make_p(i):
    starts = sorted(rng.sample(range(2, 10), rng.choice([2, 2, 3])))
    lim = rng.choice([1000, 10000, 1000000])
    pre = rng.randint(0, 2)
    order = rand_program(starts, lim, pre, grow=False)
    av = set(starts) | set(order)
    n0 = one_step(av, lim)
    if not n0:
        return None
    h1 = rng.choice(sorted(n0))
    n1 = one_step(av | {h1}, lim)
    late = sorted(n1 - n0)                               # values that need h1
    if not n1:
        return None
    h2 = rng.choice(late) if (late and rng.random() < 0.65) else rng.choice(sorted(n1))
    used = av | {h1, h2}
    pools = {
        "1": sorted(set().union(*[op_results(h1, x, lim) for x in av | {h1}]) - used),
        "2": sorted(set().union(*[op_results(h2, x, lim) for x in av | {h2}]) - used),
        "12": sorted(op_results(h1, h2, lim) - used),
    }
    nt = rng.choice([3, 3, 3, 4])
    targets = []
    for _ in range(nt):
        kind = rng.choices(["1", "2", "12"], weights=[2, 4, 4])[0]
        pool = [v for v in pools[kind] if v not in targets]
        if not pool:
            pool = [v for k in ("2", "12", "1") for v in pools[k] if v not in targets]
        if not pool:
            return None
        targets.append(rng.choice(pool))
    return base(i, "P", lim, starts, targets, pre + 2, single_groups=True)


def make_n(i):
    starts = sorted(rng.sample(range(2, 8), 2))
    lim = 10 ** rng.choice([6, 9, 12])
    order = rand_program(starts, 400, rng.randint(1, 3), grow=True)
    av = sorted(set(starts) | set(order))
    if len(av) < 3:
        return None
    a, b = av[-1], av[-2]
    s = rng.choice(starts)
    top = rng.choice([a * b, a * b + s, a * b - s, a * a + s, a * a - s, a * b * 1 + 2 * s])
    lows = []
    for _ in range(rng.randint(1, 3)):
        x, y = rng.sample(av, 2)
        lows.append(rng.choice([x * y, x * y + rng.choice(starts), x + y, x * y - rng.choice(starts)]))
    tops = [top] + ([top + rng.choice(starts)] if rng.random() < 0.3 else [])
    targets = [t for t in lows if 2 <= t < top] + tops
    if len(set(targets)) != len(targets) or max(targets) > lim or min(targets) < 2:
        return None
    ntop = len(tops)
    if len(targets) == ntop:
        return base(i, "N", lim, starts, targets, len(order) + 1)
    return base(i, "N", lim, starts, targets, len(order) + 1, sizes=[ntop, len(targets) - ntop])


def make_r(i):
    starts = sorted(rng.sample(range(2, 13), rng.choice([2, 2, 3])))
    lim = rng.choice([1000, 10000, 1000000])
    pre = rng.randint(0, 2)
    order = rand_program(starts, lim, pre, grow=False)
    av = set(starts) | set(order)
    n0 = one_step(av, lim)
    if not n0:
        return None
    h1 = rng.choice(sorted(n0))
    n1 = one_step(av | {h1}, lim)
    cands = []
    for h2 in sorted(n1 - n0):                       # one instruction from the set with h1, not from the set before
        a, b = max(h1, h2), min(h1, h2)
        if a % b:
            continue
        q = a // b
        if q < 2 or q in av or q in (h1, h2):
            continue
        cands.append((h2, a, b, q))
    if not cands:
        return None
    h2, a, b, q = rng.choice(cands)
    used = av | {h1, h2}
    first = rng.choice([a + b, a - b, a * b])
    if first in used or first == q or not (2 <= first <= lim):
        return None
    both = op_results(h1, h2, lim)
    pool = sorted({v for x in av for v in op_results(h2, x, lim)} - used - both - {q, first})
    if not pool:
        return None
    return base(i, "R", lim, starts, [first, q, rng.choice(pool)], pre + 2, single_groups=True)


def make_v(i):
    starts = sorted(rng.sample(range(2, 60), rng.choice([2, 2, 3])))
    lim = rng.choice([1000, 10000, 1000000])
    pre = rng.randint(0, 1)
    order = rand_program(starts, lim, pre, grow=False)
    av = set(starts) | set(order)
    n0 = one_step(av, lim)
    cands = []
    for h1 in sorted(n0):
        if h1 < 2:
            continue
        for x in sorted(av):
            opts = set()
            if x > h1:
                opts.add(x - h1)
            if x % h1 == 0:
                opts.add(x // h1)
            for h2 in sorted(opts):
                if h2 < 2 or h2 == h1 or h2 in av or h2 in n0:      # new, and NOT one instruction from the set before h1
                    continue
                a, b = max(h1, h2), min(h1, h2)
                if a % b:
                    continue
                q, t = a // b, a - b
                if q < 2 or len({q, t} | av | {h1, h2}) != len(av) + 4:
                    continue
                cands.append((h1, h2, t, q))
    if not cands:
        return None
    h1, h2, t, q = rng.choice(cands)
    used = av | {h1, h2}
    both = op_results(h1, h2, lim)
    pool = sorted({v for x in av for v in op_results(h2, x, lim)} - used - both - {q, t})
    rng.shuffle(pool)
    for third in pool[:20]:
        tg = [t, q, third]
        forcing = all(tg[k] not in one_step(av | (set(tg) - {tg[k]}), lim) for k in range(3))
        untied = all(tg[k] not in {v for y in (av | {h1} | (set(tg) - {tg[k]})) for v in op_results(h1, y, lim)} for k in range(3))
        if forcing and untied:
            return base(i, "V", lim, starts, tg, pre + 2, single_groups=True)
    return None


def make_base(i):
    kind = rng.choice(KINDS)
    if kind == "V":
        return make_v(i)
    if kind == "R":
        return make_r(i)
    if kind == "Q":
        return make_q(i)
    if kind == "G":
        return make_g(i)
    if kind == "S":
        return make_s(i)
    if kind == "P":
        return make_p(i)
    if kind == "N":
        return make_n(i)
    starts = sorted(rng.sample([2, 3, 5, 7], rng.choice([1, 2, 2, 2, 3])))
    if kind == "T":                       # tiny universe, deeper budgets
        lim, nhmax = rng.choice([12, 16, 20, 24]), 6
    elif kind == "E":                     # tall: a few big targets above small ones (the strong prune's conditions)
        lim, nhmax = rng.choice([2000, 5000, 20000, 100000]), 3
    elif kind == "F":                     # tall with LARGE lower targets: the strong prune cuts more than the weak one
        lim, nhmax = rng.choice([500, 2000, 5000, 20000]), 4
    else:
        lim, nhmax = rng.choice([30, 60, 100, 200, 400]), 4
    nt = rng.randint(2, 5) if kind == "F" else rng.randint(1, 6)
    plan_nh = rng.randint(0, nhmax)
    targets = None
    if kind in "ABCEFT":
        order = rand_program(starts, lim, plan_nh + nt, grow=(kind in "EF"))
        if len(order) >= nt:
            if kind == "F":
                targets = sorted(order)[-nt:]          # the nt largest produced values
            elif kind == "E":
                srt = sorted(order)
                top = srt[-min(2, nt):]
                rest = [v for v in order if v not in top]
                targets = top + rng.sample(rest, min(len(rest), nt - len(top)))
            else:
                targets = rng.sample(order, nt)
            if kind == "B":
                j = rng.randrange(len(targets))
                targets[j] += rng.choice([-2, -1, 1, 2])
    if targets is None or kind == "D":
        targets = rng.sample(range(2, lim + 1), min(nt, lim - 1))
    return base(i, kind, lim, starts, targets, nhmax, force_two=(kind in "EF"))


FIXED = [
    dict(id="gap05", lim=1000000, starts=[11, 132], targets=[6], sizes=[1], nhmax=2),          # 22 = 11 + 11, 6 = 132 / 22
    dict(id="gap06", lim=1000000, starts=[4, 6], targets=[9], sizes=[1], nhmax=2),             # 36 = 6 * 6, 9 = 36 / 4
    dict(id="gap25", lim=100000000, starts=[2, 3], targets=[81, 6561, 43046723], sizes=[1, 2], nhmax=3),   # 9, [81, 6561], 6561^2, +2
]


def line(b, nh, with_groups):
    s = "%s_nh%d %d %d %d %d %s %s" % (b["id"], nh, b["lim"], nh, len(b["starts"]), len(b["targets"]),
                                       " ".join(map(str, b["starts"])), " ".join(map(str, b["targets"])))
    if with_groups:
        s += " G %d %s" % (len(b["sizes"]), " ".join(map(str, b["sizes"])))
    return s


def run(cmd, outfile):
    t = time.time()
    with open(outfile, "wb") as o, open(str(outfile) + ".err", "wb") as e:
        rc = subprocess.run([str(c) for c in cmd], stdout=o, stderr=e).returncode
    return rc, time.time() - t


def parse_solver(path):
    res, info, cur = {}, {}, None
    for ln in Path(path).read_text(errors="replace").splitlines():
        if ln.startswith("INSTANCE "):
            cur = ln.split()[1]
            info[cur] = {"strong": "high_conditions=hold" in ln, "ns": ("nonsquare=strong" in ln or "nonsquare=weak" in ln), "ns_strong": "nonsquare=strong" in ln}
        elif ln.startswith("LEVELS") and cur:
            info[cur]["pruned"] = int(re.search(r"pruned_by_growth: (\d+)", ln).group(1))
            m = re.search(r"large_sets: (\d+)", ln)
            info[cur]["large"] = int(m.group(1)) if m else 0
        elif ln.startswith("PHASE2") and cur:
            info[cur]["skipped"] = int(re.search(r"skipped_by_threshold=(\d+)", ln).group(1))
            m = re.search(r"dead_by_groups=(\d+) unforced=(\d+)", ln)
            info[cur]["dead"], info[cur]["unforced"] = int(m.group(1)), int(m.group(2))
            info[cur]["full"] = int(re.search(r"full_hits=(\d+)", ln).group(1))
        elif ln.startswith("DEPTHS") and cur:
            info[cur]["skipped"] = info[cur].get("skipped", 0) + sum(int(x) for x in re.findall(r"depth\d+_skipped=(\d+)", ln))
            info[cur]["prelast_hit"] = int(re.search(r"prelast_states_with_hit=(\d+)", ln).group(1))
            info[cur]["term_hit"] = int(re.search(r"terminals_with_hit=(\d+)", ln).group(1))
        elif ln.startswith("TWOHELPER") and cur:
            for k in ("collapsed", "not_collapsed", "hits_path1", "hits_path2a", "hits_path2b_alpha", "hits_path2b_beta"):
                info[cur][k] = int(re.search(r"\b%s=(\d+)" % k, ln).group(1))
        elif ln.startswith("RESULT "):
            p = ln.split()
            res[p[1]] = p[2]
    return res, info


bases = list(FIXED)
i = 0
while len(bases) < N + len(FIXED):
    i += 1
    b = make_base(i)
    if b:
        bases.append(b)
(OUT / "oracle_in.txt").write_bytes(("\n".join(line(b, nh, False) for b in bases for nh in range(b["nhmax"] + 1)) + "\n").encode("ascii"))
print("base puzzles: %d (seed %d, kinds %s) plus %d fixed%s" % (N, SEED, KINDS, len(FIXED), "; solver v3 modes ON" if V3 else ""), flush=True)
rc, sec = run([ORACLE, OUT / "oracle_in.txt", "20"], OUT / "oracle.out.txt")
oracle = {}
for ln in (OUT / "oracle.out.txt").read_text().splitlines():
    p = ln.split()
    if len(p) == 2:
        oracle[p[0]] = p[1]
print("oracle: rc %d, %.1f s, %d verdicts %s" % (rc, sec, len(oracle), dict(collections.Counter(oracle.values()))), flush=True)

selected, kindof, nh_of = [], {}, {}
mono_bad = skipped_bases = 0
for b in bases:
    v = [oracle.get("%s_nh%d" % (b["id"], nh)) for nh in range(b["nhmax"] + 1)]
    if any(x not in ("HIT", "EXCLUDED") for x in v):
        skipped_bases += 1                          # a timeout somewhere: skip this base
        continue
    first = next((k for k, x in enumerate(v) if x == "HIT"), None)
    if first is not None and any(x != "HIT" for x in v[first:]):
        mono_bad += 1                               # more budget can never hurt: the oracle would be wrong
    picks = [(b["nhmax"], "never_no")] if first is None else ([(first, "tight_yes")] + ([(first - 1, "tight_no")] if first >= 1 else []))
    if first is not None and first + 1 <= b["nhmax"] and rng.random() < 0.3:
        picks.append((first + 1, "loose_yes"))
    for nh, kind in picks:
        k = "%s_nh%d" % (b["id"], nh)
        selected.append(line(b, nh, True))
        kindof[k], nh_of[k] = kind, nh
print("oracle monotone in the budget: %s; bases skipped for an oracle timeout: %d" % ("yes" if mono_bad == 0 else "NO, %d bases" % mono_bad, skipped_bases))
(OUT / "instances.txt").write_bytes(("\n".join(selected) + "\n").encode("ascii"))
print("solver instances: %d %s" % (len(selected), dict(collections.Counter(kindof.values()))), flush=True)

problems = mono_bad
modes = [
    ("default_checkclose", ["--check-close", "--threads", "2"]),
    ("weak", ["--prune", "weak", "--threads", "2"]),
    ("none_nobound", ["--prune", "none", "--no-bound-filter", "--threads", "2"]),
    ("all", ["--all", "--threads", "3"]),
]
if V3:
    modes += [
        ("ns", ["--prune", "nonsquare", "--threads", "2"]),
        ("ns_two_checkclose", ["--prune", "nonsquare", "--two-helper", "--check-close", "--threads", "2"]),
        ("strong_two", ["--two-helper", "--threads", "2"]),
        ("none_nobound_two", ["--prune", "none", "--no-bound-filter", "--two-helper", "--threads", "2"]),
        ("all_two", ["--all", "--two-helper", "--threads", "3"]),
    ]
infos = {}
for name, opts in modes:
    rc, sec = run([SOLVER, "--file", OUT / "instances.txt"] + opts, OUT / ("solver_%s.out.txt" % name))
    res, info = parse_solver(OUT / ("solver_%s.out.txt" % name))
    infos[name] = info
    agree = dis = 0
    for k in kindof:
        if res.get(k) == oracle[k]:
            agree += 1
        else:
            dis += 1
            if dis <= 5:
                print("   DISAGREE %s (%s): oracle %s, solver(%s) %s" % (k, kindof[k], oracle[k], name, res.get(k)))
    problems += dis + (rc != 0)
    print("mode %-20s rc %d, %6.1f s: agree %d, DISAGREE %d" % (name, rc, sec, agree, dis), flush=True)
dd_modes = [("dd=NH-1", 1, [], 2)]
if V3:
    dd_modes += [("dd=NH-3", 3, [], 3), ("dd=NH-3 ns two", 3, ["--prune", "nonsquare", "--two-helper"], 3), ("dd=NH-4 ns two", 4, ["--prune", "nonsquare", "--two-helper"], 4)]
for label, back, extra, nhmin in dd_modes:
    for NH in range(nhmin, 7):
        sub = [s for s in selected if nh_of[s.split()[0]] == NH]
        if not sub:
            continue
        tag = "nh%d_back%d_%d" % (NH, back, len(extra))
        p = OUT / ("instances_%s.txt" % tag)
        p.write_bytes(("\n".join(sub) + "\n").encode("ascii"))
        rc, sec = run([SOLVER, "--file", p, "--dd", str(NH - back), "--threads", "2"] + extra, OUT / ("solver_dd_%s.out.txt" % tag))
        res, _ = parse_solver(OUT / ("solver_dd_%s.out.txt" % tag))
        agree = sum(1 for s in sub if res.get(s.split()[0]) == oracle[s.split()[0]])
        problems += (len(sub) - agree) + (rc != 0)
        print("mode %-16s NH=%d  rc %d, %6.1f s: agree %d, DISAGREE %d" % (label, NH, rc, sec, agree, len(sub) - agree), flush=True)

d, w, a = infos["default_checkclose"], infos["weak"], infos["all"]
by = collections.Counter()
if V3:
    a2, n2, nsi = infos["all_two"], infos["ns_two_checkclose"], infos["ns"]
    cmp_bad = 0
    for k in kindof:
        if k in a and k in a2 and (a[k].get("prelast_hit"), a[k].get("term_hit")) != (a2[k].get("prelast_hit"), a2[k].get("term_hit")):
            cmp_bad += 1
            if cmp_bad <= 5:
                print("   COUNT MISMATCH %s: sets with a completion (two helpers left, terminals): plain %s, collapse %s"
                      % (k, (a[k].get("prelast_hit"), a[k].get("term_hit")), (a2[k].get("prelast_hit"), a2[k].get("term_hit"))))
    problems += cmp_bad
    print("count-all with and without the collapse: sets with a completion differ in %d instances" % cmp_bad)
for k, kind in kindof.items():
    if k not in d:
        continue
    by["NH=%d %s" % (nh_of[k], kind)] += 1
    cut_d = d[k].get("pruned", 0) + d[k].get("skipped", 0)
    cut_w = w[k].get("pruned", 0) + w[k].get("skipped", 0)
    if d[k]["strong"]:
        by["strong prune active: %s" % kind] += 1
        if cut_d > cut_w:
            by["strong prune cut MORE than the weak one: %s" % kind] += 1
    if cut_d > 0:
        by["growth prune cut something: %s" % kind] += 1
    if d[k].get("dead", 0) > 0:
        by["group filter killed a last-helper call: %s" % kind] += 1
    if d[k].get("unforced", 0) > 0:
        by["unforced last helper (full enumeration): %s" % kind] += 1
    if d[k].get("large", 0) > 0:
        by["value sets of 9 or more values at the levels: %s" % kind] += 1
    if kind == "tight_yes":
        f = a[k].get("full", 0)
        by["tight_yes with %s solution paths (count-all)" % ("exactly 1" if f == 1 else "2 to 5" if f <= 5 else "6 or more")] += 1
    if V3:
        if nsi[k]["ns"]:
            by["non-square prune active (%s form): %s" % ("strong" if nsi[k]["ns_strong"] else "weak", kind)] += 1
            if nsi[k].get("pruned", 0) + nsi[k].get("skipped", 0) > cut_d:
                by["non-square prune cut MORE than the strong/weak one: %s" % kind] += 1
        if n2[k].get("collapsed", 0) > 0:
            by["two-helper collapse used: %s" % kind] += 1
        for p in ("hits_path1", "hits_path2a", "hits_path2b_alpha", "hits_path2b_beta"):
            if a2[k].get(p, 0) > 0:
                by["collapse found a completion through %s: %s" % (p[5:], kind)] += 1
        if kind == "tight_yes" and a2[k].get("collapsed", 0) > 0 and a2[k].get("hits_path1", 0) == 0 and (a2[k].get("hits_path2a", 0) + a2[k].get("hits_path2b_beta", 0)) > 0:
            by["tight_yes solved ONLY through path 2a / 2b-beta"] += 1
print("coverage:")
for k in sorted(by):
    print("   %-70s %6d" % (k, by[k]))
for g in ("gap05", "gap06", "gap25"):
    print("   fixed %s: %s" % (g, ", ".join("%s oracle %s" % (k, oracle[k]) for k in sorted(kindof) if k.startswith(g))))
print("DIFFTEST:", "PASS (0 disagreements)" if problems == 0 else "FAIL (%d problems)" % problems)
sys.exit(0 if problems == 0 else 1)
