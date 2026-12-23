# gen_selfcheck.py - make random tiny instances, run oracle_small.exe and naive_tiny.py
# on them, compare, write selfcheck_instances.txt and selfcheck_log.txt.
# Usage: py -3.12 -B gen_selfcheck.py            (self-check, 400 instances)
#        py -3.12 -B gen_selfcheck.py --bench    (speed: 200 random, lim 200, NH 3, 4 targets)
import os
import random
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
EXE = os.path.join(HERE, "oracle_small.exe")
sys.path.insert(0, HERE)
import naive_tiny  # noqa: E402

START_PAIRS = [(3, 5), (3, 5), (3, 5), (2, 3), (2, 7), (4, 6), (1, 2), (5, 7), (3, 4), (6, 9)]


def step_values(avail, lim):
    out = set()
    for a in avail:
        for b in avail:
            for v in (a + b, a - b, a * b, (a // b if a % b == 0 else 0)):
                if 1 <= v <= lim and v not in avail:
                    out.add(v)
    return sorted(out)


def planted(rng, lim, nt):
    """Run a random short program; pick targets among the produced values."""
    starts = list(rng.choice(START_PAIRS))
    for _ in range(50):
        avail = set(starts)
        produced = []
        for _ in range(rng.randint(nt, nt + 2)):
            c = step_values(avail, lim)
            if not c:
                break
            v = rng.choice(c)
            avail.add(v)
            produced.append(v)
        if len(produced) >= nt:
            return starts, sorted(rng.sample(produced, nt))
    return None


def rand_inst(rng, lim, nt):
    starts = list(rng.choice(START_PAIRS))
    pool = [v for v in range(1, lim + 1) if v not in starts]
    return starts, sorted(rng.sample(pool, nt))


def run_oracle(path, budget="20"):
    t = time.time()
    r = subprocess.run([EXE, path, budget], capture_output=True, text=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    el = time.time() - t
    if r.returncode != 0:
        raise SystemExit("oracle failed rc=%d: %s" % (r.returncode, r.stderr))
    res = {}
    order = []
    for line in r.stdout.split("\n"):
        p = line.split()
        if len(p) == 2:
            res[p[0]] = p[1]
            order.append(p[0])
    return res, order, el


def selfcheck():
    rng = random.Random(20261223)
    lines = []
    n = 400
    for i in range(n):
        lim = rng.randint(20, 60)
        nh = rng.randint(0, 2)
        nt = rng.randint(1, 3)
        kind = "P" if i % 2 == 0 else "R"
        got = planted(rng, lim, nt) if kind == "P" else None
        if got is None:
            kind = "R"
            got = rand_inst(rng, lim, nt)
        starts, targets = got
        lines.append("%s%03d %d %d %d %d %s %s" % (kind, i, lim, nh, len(starts), nt,
                     " ".join(map(str, starts)), " ".join(map(str, targets))))
    inst = os.path.join(HERE, "selfcheck_instances.txt")
    with open(inst, "w", newline="\n") as f:
        f.write("\n".join(lines) + "\n")

    ores, order, oel = run_oracle(inst)
    ids = [ln.split()[0] for ln in lines]
    log = []
    agree = hit = exc = other = 0
    t = time.time()
    for ln in lines:
        ident, lim, nh, starts, targets = naive_tiny.parse(ln)
        nv = "HIT" if naive_tiny.solve(lim, nh, starts, targets) else "EXCLUDED"
        ov = ores.get(ident, "MISSING")
        same = (nv == ov)
        agree += same
        if ov == "HIT":
            hit += 1
        elif ov == "EXCLUDED":
            exc += 1
        else:
            other += 1
        log.append("%s oracle=%s naive=%s %s | %s" % (ident, ov, nv, "OK" if same else "DISAGREE", ln))
    nel = time.time() - t
    summary = [
        "instances=%d agree=%d disagree=%d" % (n, agree, n - agree),
        "oracle verdicts: HIT=%d EXCLUDED=%d other=%d" % (hit, exc, other),
        "planted-kind=%d random-kind=%d" % (sum(1 for x in ids if x[0] == "P"), sum(1 for x in ids if x[0] == "R")),
        "output order matches input order: %s" % (order == ids),
        "oracle wall=%.2fs naive wall=%.2fs" % (oel, nel),
        "RESULT: %s" % ("PASS (100 percent agreement)" if agree == n and other == 0 and order == ids else "FAIL"),
    ]
    with open(os.path.join(HERE, "selfcheck_log.txt"), "w", newline="\n") as f:
        f.write("\n".join(summary) + "\n\n" + "\n".join(log) + "\n")
    print("\n".join(summary))


def bench():
    rng = random.Random(777)
    lines = []
    for i in range(200):
        starts, targets = rand_inst(rng, 200, 4)
        starts = [3, 5]
        targets = sorted(rng.sample([v for v in range(1, 201) if v not in (3, 5)], 4))
        lines.append("B%03d 200 3 2 4 3 5 %s" % (i, " ".join(map(str, targets))))
    inst = os.path.join(HERE, "bench_instances.txt")
    with open(inst, "w", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    res, order, el = run_oracle(inst)
    c = {}
    for v in res.values():
        c[v] = c.get(v, 0) + 1
    msg = "bench: 200 random instances lim=200 NH=3 nt=4 starts 3 5: wall=%.2fs verdicts=%s" % (el, sorted(c.items()))
    with open(os.path.join(HERE, "bench_log.txt"), "w", newline="\n") as f:
        f.write(msg + "\n")
    print(msg)


if __name__ == "__main__":
    if "--bench" in sys.argv:
        bench()
    else:
        selfcheck()
