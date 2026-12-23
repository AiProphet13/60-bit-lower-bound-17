# naive_tiny.py - even more naive checker, TINY instances only.
# No memo. Plain recursion over instruction sequences of length <= NH + nt.
# Same input line format as oracle_small:  <id> <lim> <NH> <ns> <nt> starts.. targets..
# Usage: py -3.12 -B naive_tiny.py instances.txt   -> prints "<id> HIT" / "<id> EXCLUDED"
import sys


def new_values(avail, lim):
    """All values v = a op b (a, b available) with 1 <= v <= lim, not yet available."""
    out = set()
    for a in avail:
        for b in avail:
            cands = [a + b, a - b, a * b]
            if a % b == 0:
                cands.append(a // b)
            for v in cands:
                if 1 <= v <= lim and v not in avail:
                    out.add(v)
    return out


def solve(lim, nh, starts, targets):
    targets = frozenset(targets)

    def rec(avail, helpers_left, steps_left):
        if targets <= avail:
            return True
        if steps_left == 0:
            return False
        for v in sorted(new_values(avail, lim)):
            if v in targets:
                if rec(avail | {v}, helpers_left, steps_left - 1):
                    return True
            elif helpers_left > 0:
                if rec(avail | {v}, helpers_left - 1, steps_left - 1):
                    return True
        return False

    return rec(frozenset(starts), nh, nh + len(targets))


def parse(line):
    p = line.split()
    ident = p[0]
    lim, nh, ns, nt = (int(x) for x in p[1:5])
    vals = [int(x) for x in p[5:]]
    assert len(vals) == ns + nt, line
    return ident, lim, nh, vals[:ns], vals[ns:]


def main():
    src = open(sys.argv[1]) if len(sys.argv) > 1 else sys.stdin
    for line in src:
        if not line.strip() or line.startswith("#"):
            continue
        ident, lim, nh, starts, targets = parse(line)
        print(ident, "HIT" if solve(lim, nh, starts, targets) else "EXCLUDED", flush=True)


if __name__ == "__main__":
    main()
