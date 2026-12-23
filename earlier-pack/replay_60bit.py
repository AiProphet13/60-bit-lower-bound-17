#!/usr/bin/env python3
"""replay_60bit.py OUT_DIR

Re-runs the 60-bit record checks from the sources in this folder and compares with the expected results:
  0  sha256 of src/, expected/, witness/ and verify_witness.py against MANIFEST.sha256
  1  the 23-instruction witness (verify_witness.py)
  2  build the three C++ programs:  g++ -O3 -std=c++17 -static -o OUT_DIR/bin/X src/X.cpp
  3  run them and compare the output lines (the 'seconds' line and line endings are ignored)
Needs Python 3.8+ and g++ with static linking. Writes only under OUT_DIR (new or empty). Exit code 0 = every check PASS.
"""
import hashlib
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXE = ".exe" if os.name == "nt" else ""
PROGRAMS = [
    # (program, stdin file or None, expected file, what it shows, time limit s)
    ("eden_first_hit_all", "src/eden_first_hit_input_60bit.txt", "expected/eden_first_hit_all.60bit.expected.txt",
     "first target cannot appear before instruction 7 (exact), so L >= 13", 600),
    ("eden_record_bound", None, "expected/eden_record_bound.expected.txt",
     "no 13-instruction witness exists (relaxed model)", 600),
    ("eden_record_bound14_cluster", None, "expected/eden_record_bound14_cluster.expected.txt",
     "no 14-instruction witness exists (relaxed model)", 1800),
]
rows = []


def rec(check, status, detail=""):
    rows.append((check, status, detail))
    print("[%s] %s %s" % (status, check, detail), flush=True)


def norm(text):
    return [ln.rstrip("\r") for ln in text.splitlines() if ln.strip() and not ln.startswith("seconds")]


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    out = Path(sys.argv[1]).resolve()
    if out.exists() and any(out.iterdir()):
        print("OUT_DIR must be new or empty")
        return 2
    (out / "bin").mkdir(parents=True, exist_ok=True)
    times = {}

    # 0 manifest
    bad = 0
    n = 0
    for ln in (HERE / "MANIFEST.sha256").read_text().splitlines():
        if not ln.strip():
            continue
        h, rel = ln.split("  ", 1)
        n += 1
        f = HERE / rel
        if not f.exists() or hashlib.sha256(f.read_bytes()).hexdigest() != h:
            bad += 1
            print("MANIFEST MISMATCH", rel)
    rec("0 sha256 of %d files vs MANIFEST.sha256" % n, "PASS" if bad == 0 else "DIFF", "mismatches=%d" % bad)

    # 1 witness
    r = subprocess.run([sys.executable, "-I", "-B", str(HERE / "verify_witness.py")], capture_output=True, text=True)
    rec("1 witness: 23 instructions, 6 registers, all seven targets, first target at step >= 7", "PASS" if r.returncode == 0 else "DIFF",
        r.stdout.strip().splitlines()[-2][:140] if r.returncode == 0 else r.stdout.strip()[-200:])

    # 2 build
    t = time.time()
    procs = []
    for prog, _, _, _, _ in PROGRAMS:
        cmd = ["g++", "-O3", "-std=c++17", "-static", "-o", str(out / "bin" / (prog + EXE)), str(HERE / "src" / (prog + ".cpp"))]
        procs.append((prog, subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)))
    failed = []
    for prog, p in procs:
        try:
            o, _ = p.communicate(timeout=600)
        except subprocess.TimeoutExpired:
            p.kill()
            o, _ = p.communicate()
            o = (o or "") + "\nBUILD TIMEOUT\n"
            failed.append(prog)
        with open(str(out / (prog + ".build.txt")), "w", newline="\n") as fh:
            fh.write(o or "")
        if p.returncode != 0 and prog not in failed:
            failed.append(prog)
    times["build"] = round(time.time() - t, 1)
    rec("2 g++ -O3 -std=c++17 -static (3 programs)", "PASS" if not failed else "DIFF", "failed=%s" % failed if failed else "")
    if failed:
        return finish(out, times)

    # 3 run + compare (the three programs at the same time)
    running = []
    for prog, stdin_f, _, _, limit in PROGRAMS:
        fin = open(HERE / stdin_f, "rb") if stdin_f else subprocess.DEVNULL
        fout = open(out / (prog + ".out.txt"), "wb")
        ferr = open(out / (prog + ".err.txt"), "wb")
        running.append((prog, time.time(), limit, subprocess.Popen([str(out / "bin" / (prog + EXE))], stdin=fin, stdout=fout, stderr=ferr)))
    for prog, t0, limit, p in running:
        try:
            p.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            p.kill()
        times[prog] = round(time.time() - t0, 1)
    for prog, _, exp, what, _ in PROGRAMS:
        got = norm((out / (prog + ".out.txt")).read_text(errors="replace"))
        want = norm((HERE / exp).read_text(errors="replace"))
        rec("3 %s: %s" % (prog, what), "PASS" if got == want and got else "DIFF",
            "%d lines equal to %s, %.1f s" % (len(got), exp, times[prog]) if got == want and got else "got %s" % got[:6])
    return finish(out, times)


def finish(out, times):
    ok = all(s == "PASS" for _, s, _ in rows)
    lines = ["# REPLAY_RESULT (60-bit record checks)", "", "Run folder: `<OUT_DIR>`", "",
             "Wall time (s): %s" % times, "", "| check | result | detail |", "|---|---|---|"]
    for c, s, d in rows:
        lines.append("| %s | %s | %s |" % (c.replace("|", "/"), s, str(d).replace("|", "/")))
    lines += ["", "Totals: %s" % {k: sum(1 for _, s, _ in rows if s == k) for k in sorted({s for _, s, _ in rows})}]
    with open(str(out / "REPLAY_RESULT.md"), "w", newline="\n", encoding="utf8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("ALL PASS" if ok else "NOT ALL PASS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
