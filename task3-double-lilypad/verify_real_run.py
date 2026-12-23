# verify_real_run.py NAME [NAME ...]   (NAME = main, confirm1, confirm2)
# After a real run has finished: (1) the other worker's independent verifier decides from the raw slice files whether
# the merged EXCLUDED is justified (expected: 9 helpers, the seven real targets, the validated solver build), its output
# is stored next to the run as INDEPENDENT-VERIFIER.txt (the folder path is replaced by a placeholder); (2) the result
# report RESULT-16.md is rebuilt by make_result_report.py, which repeats the builder's own checks. Reads only; starts no solver.
import hashlib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGETS = "1000000007,1000000012,2000000014,1000000000039,1000000000044,288230376151711743,288230376151711746"
exe_sha = hashlib.sha256((HERE / "eden_record_bound_double_lilypad.exe").read_bytes()).hexdigest()
build = (HERE / "prep" / "final" / "00-build.txt").read_text(errors="replace")
ok_all = exe_sha in build
print("solver program sha256 %s: %s" % (exe_sha, "the build of the preparation gates" if ok_all else "NOT the build of the preparation gates"))
for name in sys.argv[1:]:
    d = HERE / "real16" / name
    p = subprocess.run([sys.executable, "-B", str(HERE / "independent" / "verify_slices_independent.py"), str(d), "--expect-nh", "9",
                        "--expect-targets", TARGETS, "--exe-sha256", exe_sha], capture_output=True, text=True, timeout=1800)
    txt = p.stdout + (("\nSTDERR:\n" + p.stderr) if p.stderr.strip() else "")
    for root in (str(HERE), str(HERE).replace("\\", "/")):
        txt = txt.replace(root, "<task3-double-lilypad>")
    (d / "INDEPENDENT-VERIFIER.txt").write_bytes(txt.encode("utf-8"))
    last = (p.stdout.strip().splitlines() or ["(no output)"])[-1]
    good = p.returncode == 0 and last == "INDEPENDENT VERDICT: EXCLUDED_JUSTIFIED"
    ok_all &= good
    print("%-9s independent verifier: exit code %d, %d checks OK, %d failed; %s" % (name, p.returncode, p.stdout.count("\nOK   ") + p.stdout.startswith("OK   "), p.stdout.count("\nFAIL "), last))
r = subprocess.run([sys.executable, "-B", str(HERE / "make_result_report.py")], capture_output=True, text=True, timeout=1800)
print(r.stdout[-1400:])
print("builder's own re-check (make_result_report.py): exit code %d" % r.returncode)
ok_all &= r.returncode == 0
print("VERIFY REAL RUN: %s" % ("PASS" if ok_all else "FAIL"))
sys.exit(0 if ok_all else 1)
