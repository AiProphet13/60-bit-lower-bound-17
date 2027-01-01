"""Compare a full run of search_bloom.exe or search_fast.exe with the recorded main run of 2026-12-23
(../task3-double-lilypad/real16/main/MERGED.txt): the verdict, the fingerprint, the levels line and every counter of the TOTALS line.
   python compare_full.py runs/full_fast.out.txt"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MERGED = HERE.parent / "task3-double-lilypad" / "real16" / "main" / "MERGED.txt"
m = MERGED.read_bytes().decode("utf-8").splitlines()
totals = dict(kv.split("=") for kv in next(line for line in m if line.startswith("TOTALS ")).split()[1:])
levels_rec = next(line for line in m if line.startswith("LEVELS "))
out = (HERE / (sys.argv[1] if len(sys.argv) > 1 else "runs/full_fast.out.txt")).read_bytes().decode("utf-8").splitlines()
got = {}
for line in out:
    if line.startswith(("LEVELS", "STATUS", "INSTANCE")):
        continue
    for k, v in re.findall(r"(\w+)=(\d+)", line):
        got[k] = v
result = next((line for line in out if line.startswith("RESULT ")), "")
term = next((line for line in out if line.startswith("TERMINALS ")), "")   # a full run prints fingerprint and counts here
tm = dict(kv.split("=", 1) for kv in term.split()[1:] if "=" in kv)
got["terminals"] = tm.get("processed")
levels = next((line for line in out if line.startswith("LEVELS ")), "")
checks = [("verdict EXCLUDED", " EXCLUDED " in result + " "), ("fingerprint 10170580825471857338", tm.get("fingerprint") == "10170580825471857338"),
          ("every terminal set processed", tm.get("processed") == tm.get("total") == "8684434"), ("levels line identical", levels == levels_rec)]
bad = 0
for name, ok in checks:
    print("%s %s" % ("PASS" if ok else "FAIL", name))
    bad += not ok
for k in sorted(totals):
    ok = got.get(k) == totals[k]
    bad += not ok
    if not ok or k in ("collapsed", "path2b_candidates", "last_helper_calls", "path1_tried", "path2b_beta_tried", "terminals"):
        print("%s %-26s recorded %s, this run %s" % ("PASS" if ok else "FAIL", k, totals[k], got.get(k)))
print("%d of %d recorded counters equal; %s" % (len(totals) - sum(got.get(k) != totals[k] for k in totals), len(totals),
                                                 "ALL CHECKS PASS" if not bad else "%d CHECKS FAIL" % bad))
sys.exit(1 if bad else 0)
