# compare_weighted.py RUN_DD_WEIGHTED.out.txt RUN_DD_MINUS_1.out.txt
# Exact cross-check of the streaming code. Run A stores and deduplicates the sets after DD helpers and prints every counter
# weighted by the number of ways each set is reached (line WEIGHTED). Run B stores one level less (DD - 1) and expands the
# sets after DD helpers inside the workers, without deduplication (line COUNTERS). Both describe the same multiset of
# sets, so every counter below must be IDENTICAL. (The case-1 / case-2 labels are defined relative to the stored level,
# so their sum is compared.)
import re
import sys
from pathlib import Path


def kv(line):
    return {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", line)}


def grab(path, tag):
    for ln in Path(path).read_text().splitlines():
        if ln.startswith(tag + " "):
            return ln
    sys.exit("line %s not found in %s" % (tag, path))


a_txt, b_txt = sys.argv[1], sys.argv[2]
A, B = kv(grab(a_txt, "WEIGHTED")), kv(grab(b_txt, "COUNTERS"))
la, lb = grab(a_txt, "LEVELS"), grab(b_txt, "LEVELS")
dd_a = len(re.search(r"states:([ \d]+)\|", la).group(1).split()) - 1
dd_b = len(re.search(r"states:([ \d]+)\|", lb).group(1).split()) - 1
assert dd_b == dd_a - 1, (dd_a, dd_b)
gen_a = [int(x) for x in re.search(r"generated:([ \d]+)\|", la).group(1).split()]
prn_a = [int(x) for x in re.search(r"pruned_at:([ \d]+)$", la).group(1).split()]
sa, sb = grab(a_txt, "STATUS").split()[2], grab(b_txt, "STATUS").split()[2]
rows = [("verdict", sa, sb)]
rows.append(("children generated at depth %d (run A: level construction)" % dd_a, gen_a[dd_a], B["depth%d_generated" % dd_a]))
rows.append(("children pruned by growth at depth %d" % dd_a, prn_a[dd_a], B["depth%d_skipped" % dd_a]))
for k in sorted(A):
    if k in ("k1_case1", "k1_case2", "full_case1", "full_case2", "full_early"):
        continue
    if k not in B:
        sys.exit("counter %s missing in run B" % k)
    rows.append((k, A[k], B[k]))
rows.append(("k1_case1 + k1_case2", A["k1_case1"] + A["k1_case2"], B["k1_case1"] + B["k1_case2"]))
rows.append(("full_case1 + full_case2", A["full_case1"] + A["full_case2"], B["full_case1"] + B["full_case2"]))
bad = 0
for name, x, y in rows:
    ok = x == y
    bad += not ok
    print("%-62s %18s %18s  %s" % (name, x, y, "equal" if ok else "DIFFERENT"))
print("WEIGHTED CROSS-CHECK: %s (%d quantities compared, %d different)" % ("PASS" if bad == 0 else "FAIL", len(rows), bad))
sys.exit(0 if bad == 0 else 1)
