"""The setting of the 60-bit lower bound, written in plain Python from the TEXT only
(task1/PROOF-SKETCH.md and task3-double-lilypad/LEMMAS-V3.md), not from the Lean file.

It is used by check.py to compare close, next and "reachable with at most r helpers" with the Lean
version on small cases, and to compare the paths of S2 with plain search on random small cases.
Standard library only.
"""
from math import isqrt


def one_step(lim, K):
    """every value v = a op b with a, b in K and 1 <= v <= lim"""
    out = set()
    for a in K:
        for b in K:
            for v in (a + b, a - b, a * b):
                if 1 <= v <= lim:
                    out.add(v)
            if b != 0 and a % b == 0 and 1 <= a // b <= lim:
                out.add(a // b)
    return out


def close(lim, T, K):
    """K plus every target that becomes computable in one instruction, until nothing changes"""
    K = set(K)
    while True:
        new = (one_step(lim, K) & set(T)) - K
        if not new:
            return frozenset(K)
        K |= new


def nxt(lim, T, K):
    """all new non-target values one instruction away from K"""
    return one_step(lim, K) - set(K) - set(T)


def reach(lim, T, r, K):
    """can all targets be produced from the set K with at most r further helpers (canonical form)?"""
    if set(T) <= set(K):
        return True
    if r == 0:
        return False
    return any(reach(lim, T, r - 1, close(lim, T, set(K) | {h})) for h in nxt(lim, T, K))


def last(lim, T, X):
    """the last-helper search on X succeeds"""
    return any(set(T) <= close(lim, T, set(X) | {h}) for h in nxt(lim, T, X))


def is_square(n):
    return isqrt(n) ** 2 == n


# ---------------------------------------------------------------- S2: groups is a list of target lists
def avail(T, K, g):
    return set(K) | (set(T) - set(g))


def forcing(lim, T, K, g):
    return not (one_step(lim, avail(T, K, g)) & set(g))


def inverse_set(lim, T, K, g, bound):
    out = set()
    for t in g:
        for x in avail(T, K, g):
            out |= {t - x, x - t, t + x, t * x}
            if x and t % x == 0:
                out.add(t // x)
            if x % t == 0:
                out.add(x // t)
        if t % 2 == 0:
            out.add(t // 2)
        if is_square(t):
            out.add(isqrt(t))
    return {h for h in out if 1 <= h <= bound and h not in K and h not in T}


def step_bound(lim, M):
    return min(lim, max(M * M, 2 * M))


def paths(lim, T, K, groups):
    """(path 1, path 2a, path 2b as the program runs it): does each of them find a completion?"""
    T, K = set(T), set(K)
    M = max(K)
    b1 = step_bound(lim, M)
    b2 = step_bound(lim, b1)
    N = nxt(lim, T, K)
    group = {t: i for i, g in enumerate(groups) for t in g}
    inv1 = [inverse_set(lim, T, K, g, b1) for g in groups]
    p1 = False
    for h1 in set().union(*inv1) & N:
        X = close(lim, T, K | {h1})
        p1 = p1 or T <= X or last(lim, T, X)
    # Path 2a: one of a, b is h1 in next(K); the other one is any smaller or larger number
    p2a = False
    for h1 in N:
        X = close(lim, T, K | {h1})
        for h2 in range(1, lim + 1):
            if h2 == h1:
                continue
            a, b = max(h1, h2), min(h1, h2)
            res = [a + b, a - b, a * b] + ([a // b] if a % b == 0 else [])
            hit = {group[v] for v in res if v in T}
            if len(hit) >= 2 and last(lim, T, X):
                p2a = True
                break
        if p2a:
            break
    inv2 = [inverse_set(lim, T, K, g, b2) for g in groups]
    p2b = False
    for i in range(len(groups)):
        for j in range(i + 1, len(groups)):
            for h2 in inv2[i] & inv2[j]:
                if h2 in one_step(lim, K):
                    p2b = p2b or last(lim, T, close(lim, T, K | {h2}))
                else:
                    for h1 in N:
                        X = close(lim, T, K | {h1})
                        if h1 <= b1 and h2 not in X and h2 in one_step(lim, K | {h1}):
                            p2b = p2b or T <= close(lim, T, X | {h2})
    return p1, p2a, p2b
