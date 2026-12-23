# run_16.py [main | confirm1 | confirm2 | all]     - the real 16-instruction exclusion (9 helpers + 7 targets).
#
#   main      non-square prune + two-helper collapse      pilot estimate 19 minutes on 6 threads; measured 35.0 (shared machine)
#   confirm1  strong prune + two-helper collapse          estimate 21, measured 20.5   (does not use lemma S1; same program otherwise)
#   confirm2  non-square prune, plain enumeration         estimate 56, measured 59.1   (does not use lemma S2; same program otherwise)
#   all       the three, one after the other              about 1 hour 40 minutes on a free machine
# If real16/<name>/ already holds the finished slices and the solver program is byte-identical to the one that made them, the run only re-reads and re-merges them (seconds).
# Every run: levels 0..6 stored (level 7 is never stored), 6 threads, 6 slices, resumable (run the same command again
# after an interruption: finished slices are kept), memory watchdog at 10 GiB (measured peak: under 2 GiB).
# The verdict of a run is the last line of real16/<name>/MERGED.txt, written by run_slices.py:
#   MERGED RESULT: EXCLUDED  only if every terminal set of every slice was processed by the same program with the same
#                            settings and no slice reports a hit (exit code 0)
#   MERGED RESULT: HIT       a program with at most 16 instructions was printed (exit code 10); it must be replayed, and
#                            the claim "L_min >= 17" would then be false
# Any other exit code means: stopped, no verdict. This script prints one verdict line per configuration at the end.
import subprocess
import sys
import time
from pathlib import Path

import psutil

HERE = Path(__file__).resolve().parent
BASE = ["--nh", "9", "--dd", "6", "--require-strong", "--threads", "6"]
CONFIGS = {
    "main": ["--prune", "nonsquare", "--two-helper"],
    "confirm1": ["--prune", "strong", "--two-helper"],
    "confirm2": ["--prune", "nonsquare"],
}
which = sys.argv[1] if len(sys.argv) > 1 else "main"
names = list(CONFIGS) if which == "all" else [which]
if not all(n in CONFIGS for n in names):
    print("use: main, confirm1, confirm2 or all")
    sys.exit(2)
verdicts = {}
for n in names:
    out = HERE / "real16" / n
    t = time.time()
    print("=== %s: started %s" % (n, time.strftime("%H:%M:%S")), flush=True)
    p = subprocess.Popen([sys.executable, "-B", str(HERE / "run_slices.py"), str(out), "6", "--max-hours", "4", "--"] + BASE + CONFIGS[n])
    try:
        rc = p.wait(timeout=5 * 3600)
    except subprocess.TimeoutExpired:
        for c in psutil.Process(p.pid).children(recursive=True):      # the driver and the solver it started
            c.kill()
        p.kill()
        rc = -999
    merged = out / "MERGED.txt"
    last = merged.read_text().strip().splitlines()[-1] if merged.exists() else ""
    if rc == 0 and last == "MERGED RESULT: EXCLUDED":
        verdicts[n] = "EXCLUDED"
    elif rc == 10 and last.startswith("MERGED RESULT: HIT"):
        verdicts[n] = "HIT"
    else:
        verdicts[n] = "NO VERDICT (exit code %d)" % rc
    print("=== %s: finished %s, %.1f minutes: %s" % (n, time.strftime("%H:%M:%S"), (time.time() - t) / 60, verdicts[n]), flush=True)
    if verdicts[n] != "EXCLUDED":
        break                      # a hit or a stop: the remaining configurations are not started
print("")
for n in names:
    print("VERDICT %-9s %s" % (n, verdicts.get(n, "not started")))
vals = set(verdicts.get(n, "not started") for n in names)
sys.exit(0 if vals == {"EXCLUDED"} else (10 if "HIT" in vals else 1))
