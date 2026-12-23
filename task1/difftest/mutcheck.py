# mutcheck.py - do the differential batches catch the four mutants that survived the code reviewer's reduced runs?
# Each mutant = the final solver source with ONE line changed. It is built in a scratch folder and run through the
# differential batch(es) named below; KILLED = the batch reports a disagreement or the mutant crashes.
# The original source and the task1 folder are only read.
import os
import subprocess
import sys
from pathlib import Path

T1 = Path(__file__).resolve().parent.parent
SRC = T1 / "eden_record_bound15_lilypad.cpp"
SCR = Path(os.environ.get("MUTCHECK_SCRATCH", "mutcheck_scratch")).resolve()   # any empty folder for the mutant builds
BATCHES = [("3000", "99", "QQQGGGSS", "forms"), ("2500", "5", "AABBCDEEET", "mixed")]
MUTANTS = [
    ("m05", "last helper: inverse form h = x / t dropped",
     "                if (x % t == 0) add(x / t);                                  // t = x / h\n", ""),
    ("m06", "last helper: inverse form h = t * x dropped",
     "                if (x <= I.lim / t) add(t * x);                              // t = h / x\n", ""),
    ("m25", "strong threshold G = Gh instead of min(Tmin, Gh)",
     "        if (ok) { I.G = std::min(Tmin, Gh); I.strong_ok = true; MUST(I.G >= Gw); }",
     "        if (ok) { I.G = Gh; I.strong_ok = true; MUST(I.G >= Gw); }"),
    ("m30", "level storage: a 9-value set goes into the 8-value key (now stopped by the size guard)",
     "                if (N.n <= 8) {\n", "                if (N.n <= 9) {\n"),
    ("m30b", "level storage: a 9-value set silently cut to 8 values (guard removed too)",
     "                if (N.n <= 8) {\n                    K8 k; std::memset(&k, 0, sizeof k); MUST(sizeof(U) * (size_t)N.n <= sizeof k.v); std::memcpy(k.v, N.v, 8 * N.n);\n",
     "                if (N.n <= 9) {\n                    K8 k; std::memset(&k, 0, sizeof k); std::memcpy(k.v, N.v, 8 * std::min(N.n, 8));\n"),
    ("m00", "no change (control: must pass)", None, None),
]
SCR.mkdir(parents=True, exist_ok=True)
src = SRC.read_bytes().decode("utf8")
lines = []
for mid, what, old, new in MUTANTS:
    t = src
    if old is not None:
        if t.count(old) != 1:
            lines.append("%-5s NOT APPLIED (pattern found %d times): %s" % (mid, t.count(old), what))
            continue
        t = t.replace(old, new)
    cpp, exe = SCR / (mid + ".cpp"), SCR / (mid + ".exe")
    cpp.write_bytes(t.encode("utf8"))
    b = subprocess.run(["g++", "-O3", "-std=c++17", "-static", "-pthread", "-o", str(exe), str(cpp)], capture_output=True, text=True)
    if b.returncode != 0:
        lines.append("%-5s BUILD FAILED: %s" % (mid, what))
        continue
    env = dict(os.environ, DIFFTEST_SOLVER=str(exe), DIFFTEST_OUTROOT=str(SCR / mid))
    res = []
    for n, seed, kinds, tag in BATCHES:
        r = subprocess.run([sys.executable, "-B", str(T1 / "difftest" / "difftest.py"), n, seed, kinds, tag], capture_output=True, text=True, env=env)
        last = (r.stdout.strip().splitlines() or ["(no output)"])[-1]
        res.append("%s: %s" % (tag, last.replace("DIFFTEST: ", "")))
    killed = any("FAIL" in x or "no output" in x for x in res)
    verdict = ("PASSES (control ok)" if not killed else "CONTROL FAILED") if old is None else ("KILLED" if killed else "SURVIVED")
    lines.append("%-5s %-20s %s | %s" % (mid, verdict, what, "; ".join(res)))
    print(lines[-1], flush=True)
(T1 / "difftest" / "MUTCHECK-RESULT.txt").write_bytes(("\n".join(lines) + "\n").encode("ascii", "replace"))
