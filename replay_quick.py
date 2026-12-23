#!/usr/bin/env python3
"""replay_quick.py OUT_DIR [options]      the quick replay ("level B") of the 17 <= L_min <= 23 package.

What it does (one build, then every step below; about 3 to 5 minutes on 8 cores, see the table it prints):
  1. builds the five C++ programs ONCE:  g++ -O3 -std=c++17 -static -pthread   (-static on Windows; on Linux/macOS dynamic linking unless --static,
       because a static std::thread program crashes on glibc older than 2.34; falls back to dynamic if -static does not link)
       v3 solver (task3-double-lilypad), task1 solver (task1), and the three programs of earlier-pack/src
  2. runs the cheap, exact, saved-output checks and compares each result with the output the lab saved:
       V3-01 V3-02            13- and 14-instruction counts (the earlier pack's numbers)         vs task3-double-lilypad/prep/final/01, 02
       V3-05 V3-04 V3-06 V3-07 V3-03   the 15-instruction problem: nonsquare+collapse, nonsquare plain, strong+collapse,
                              no-prune+collapse, strong plain                                      vs prep/final/05, 04, 06, 07, 03
       T1-01 T1-02 T1-03      the reviewed task1 solver: 13, 14 and the real 15-instruction run    vs task1/final/01, 02, 03
       X-*                    cross-checks between runs (same stored sets with and without the collapse, v3 = task1, v3 = earlier pack)
       C-p9_*                 planted 16-instruction control sets (one stored set each): the solver must find the planted program
       S1 S2                  slice driver self-test (20 attack cases) and a 5-slice run of the 15-instruction problem + the
                              independent verifier (these two need the Python package psutil; they are SKIPPED, never PASSed, without it)
       P-*                    earlier-pack: sha256 of its files, the 23-instruction witness, its three programs vs expected/
  3. a step is PASS only if every line of its output equals the saved line after ONLY these time-dependent tokens are masked:
       STATUS ... seconds=<number>   -> seconds=*        (the program's own running time)
       INSTANCE ... threads=<n>      -> threads=*        (thread count of the run)
       stderr: only the 'level N states S' lines are compared (their t=<time> is dropped; 'progress' lines are ignored)
       earlier-pack outputs: a line starting with 'seconds' is dropped (as in its own replay_60bit.py)
       slice-run files: the sha256 of the solver program, 'wall time of the slices', peak memory, '--threads N', progress.log
     every counter, fingerprint and verdict must be equal; an empty output never passes.
Writes only under OUT_DIR (new or empty, refused otherwise). Needs Python 3.8+ (standard library) and g++; psutil only for S1/S2.
Memory: a big run needs 0.7 to 1.2 GiB, a planted control 1.9 GiB (two of them run beside the big runs): about 5 GiB at the peak.
Exit code: 0 every step PASS | 1 some step DIFF or FAIL | 2 usage or preflight problem | 4 no failure, but a step was SKIPPED or only a subset was run (--only, --skip-slices).
OUT_DIR is needed for a run; --list works without it, --teeth uses a temporary folder if none is given. OUT_DIR must be outside the package folder.
Options: --threads N (solver threads of the big runs, default all cores)  --light-jobs K (single-thread side commands - the planted controls
         and the driver self-test - that run beside the big runs, default 2, 0 = one after the other)  --only ID[,ID..] (step ids as printed by --list; a token that ends in a dash selects a family)
         --list (print the plan)  --full15 (also the weak and no-prune plain 15-instruction runs and the weighted cross-check pair)
         --skip-slices  --static (force -static off Windows)  --no-static  --teeth (check the comparison logic on damaged copies of saved files, no solver run)
"""
import argparse
import hashlib
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

def _crash(et, ev, tb):
    """an unexpected exception must never end without a final line"""
    import traceback
    traceback.print_exception(et, ev, tb)
    print("")
    print("NOT ALL PASS: the script itself stopped with %s: %s (the replay is incomplete)" % (et.__name__, ev))


sys.excepthook = _crash
HERE = Path(__file__).resolve().parent
EXE = ".exe"                                    # the lab scripts look for '<name>.exe' on every system; the name is only a name
CXX = os.environ.get("CXX", "g++")
IDLE_LIMIT_S = 1800                             # no single command may run longer than this
CASE = {"early": 1, "mid7": 2, "path1": 2, "path2a": 3, "path2b_beta": 3}   # same table as controls16/check_controls16.py
P9 = ["p9_early", "p9_mid7", "p9_path1", "p9_path2a", "p9_path2b"]
V3_STEPS = [   # id, saved name in task3-double-lilypad/prep/final, solver arguments (no --threads), estimated seconds on 8 cores
    ("V3-01", "01-regression-13", ["--nh", "6", "--prune", "weak", "--dd", "5", "--no-bound-filter"], 1),
    ("V3-02", "02-regression-14", ["--nh", "7", "--prune", "weak", "--dd", "6", "--no-bound-filter"], 13),
    ("V3-05", "05-nh8-nonsquare-two", ["--prune", "nonsquare", "--require-strong", "--two-helper"], 11),
    ("V3-04", "04-nh8-nonsquare", ["--prune", "nonsquare", "--require-strong"], 20),
    ("V3-06", "06-nh8-strong-two", ["--prune", "strong", "--require-strong", "--two-helper"], 15),
    ("V3-07", "07-nh8-none-two", ["--prune", "none", "--two-helper"], 17),
    ("V3-03", "03-nh8-strong", ["--prune", "strong", "--require-strong"], 32),
]
V3_FULL = [("V3-03b", "03b-nh8-weak", ["--prune", "weak"], 71), ("V3-03c", "03c-nh8-none", ["--prune", "none"], 86)]
T1_STEPS = [   # id, saved name in task1/final, solver arguments, estimated seconds
    ("T1-01", "01-regression-13", ["--nh", "6", "--prune", "weak", "--dd", "5", "--no-bound-filter"], 1),
    ("T1-02", "02-regression-14", ["--nh", "7", "--prune", "weak", "--dd", "6", "--no-bound-filter"], 13),
    ("T1-03", "03-REAL-15-strong", ["--require-strong"], 32),
]
PACK = [   # program, stdin file, expected file, estimated seconds
    ("eden_first_hit_all", "src/eden_first_hit_input_60bit.txt", "expected/eden_first_hit_all.60bit.expected.txt", 1),
    ("eden_record_bound", None, "expected/eden_record_bound.expected.txt", 1),
    ("eden_record_bound14_cluster", None, "expected/eden_record_bound14_cluster.expected.txt", 40),
]

# ---------------------------------------------------------------- comparison logic (the part that decides PASS)
RE_SECONDS = re.compile(r" seconds=[-+0-9.eE]+$")
RE_THREADS = re.compile(r" threads=\d+(?= |$)")
RE_LEVEL = re.compile(r"^level (\d+) states (\d+) t=[-+0-9.eE]+s$")


def text_lines(data):
    t = data.decode("utf-8", "replace") if isinstance(data, bytes) else data
    return [ln.rstrip("\r") for ln in t.split("\n")]


def read_bytes(p):
    with open(str(p), "rb") as fh:
        return fh.read()


def read_text(p):
    return read_bytes(p).decode("utf-8", "replace")


def write_text(p, s):
    with open(str(p), "wb") as fh:                  # bytes: no CRLF conversion on Windows
        fh.write(s.encode("utf-8"))


def norm_out(data):
    """solver stdout: blank lines dropped, line ends normalised, ONLY the running time and the thread count masked"""
    out = []
    for ln in text_lines(data):
        if not ln.strip():
            continue
        if ln.startswith("STATUS "):
            ln, n = RE_SECONDS.subn(" seconds=*", ln)
            if n != 1:
                ln += "  <<no seconds= token>>"
        elif ln.startswith("INSTANCE "):
            ln, n = RE_THREADS.subn(" threads=*", ln)
            if n != 1:
                ln += "  <<no threads= token>>"
        out.append(ln)
    return out


def norm_pack(data):
    """earlier-pack programs: the same rule as its replay_60bit.py (a line starting with 'seconds' is dropped)"""
    return [ln for ln in text_lines(data) if ln.strip() and not ln.startswith("seconds")]


def levels_err(data):
    """stderr of a solver: the 'level N states S' pairs; the lines that show a crash or a refusal"""
    lv, bad = [], []
    for ln in text_lines(data):
        m = RE_LEVEL.match(ln)
        if m:
            lv.append((int(m.group(1)), int(m.group(2))))
        elif ln.startswith(("FAIL", "STOP", "bad argument", "terminate", "Assertion")):
            bad.append(ln[:120])
    return lv, bad


def first_diff(got, want, what="output"):
    for i in range(max(len(got), len(want))):
        g = got[i] if i < len(got) else "<no such line>"
        w = want[i] if i < len(want) else "<no such line>"
        if g != w:
            k = next((j for j in range(min(len(g), len(w))) if g[j] != w[j]), min(len(g), len(w)))
            a = max(0, k - 30)
            return "%s line %d, first difference at column %d: got [%s] want [%s]" % (what, i + 1, k + 1, g[a:k + 50], w[a:k + 50])
    return None


def kv(line):
    return {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", line or "")}


def line_of(lines, tag):
    for ln in lines:
        if ln.startswith(tag + " "):
            return ln
    return None


def verdict_of(lines):
    ln = line_of(lines, "RESULT")
    t = ln.split() if ln else []
    return t[2] if len(t) >= 3 else None


def sha256_file(p):
    return hashlib.sha256(read_bytes(p)).hexdigest()


def check_p9(name, meta, two_txt, plain_txt):
    """the teeth check of one planted 16-instruction control (port of the 'one stored set' branch of controls16/check_controls16.py)"""
    case = CASE[meta["expect"]]
    two, plain = norm_out(two_txt), norm_out(plain_txt)
    if not two or not plain:
        return False, "empty output"
    m = re.search(r"full_hits=(\d+) \(early (\d+), case1 (\d+), case2 (\d+), case3 (\d+)\)", "\n".join(two))
    cc = [int(x) for x in m.groups()] if m else None
    th, d2, d1 = kv(line_of(two, "TWOHELPER")), kv(line_of(two, "DEPTHS")), kv(line_of(plain, "DEPTHS"))
    want = sorted(meta["helpers"])
    listed = False
    for ln in two:
        mm = re.match(r"WITNESS case=(\d+) helpers=(\d+) : (.*)", ln)
        if mm and int(mm.group(1)) == case and sorted(int(x) for x in mm.group(3).split()) == want:
            listed = True
    if meta["expect"] in ("early", "mid7"):
        path_ok = th.get("not_collapsed", 0) >= 1
    else:
        key = {"path1": "hits_path1", "path2a": "hits_path2a", "path2b_beta": "hits_path2b_beta"}[meta["expect"]]
        path_ok = th.get(key, 0) >= 1
    same = (d2.get("prelast_states_with_hit") == d1.get("prelast_states_with_hit") and d2.get("terminals_with_hit") == d1.get("terminals_with_hit")
            and d2.get("prelast_states_with_hit", 0) >= 1)
    good = verdict_of(two) == "HIT" and verdict_of(plain) == "HIT" and cc is not None and cc[1 + case] >= 1 and listed and path_ok and same
    return good, "result %s/%s, hits by case %s, planted helper set listed under case %d: %s, planned path counted: %s, sets with a completion collapse vs plain: %s vs %s" % (
        verdict_of(two), verdict_of(plain), cc, case, listed, path_ok, d2.get("prelast_states_with_hit"), d1.get("prelast_states_with_hit"))


# ---------------------------------------------------------------- bookkeeping
RES = []
RES_LOCK = threading.Lock()
RAW = {}                                          # job id -> (return code, wall seconds)


def rec(sid, title, status, secs, detail=""):
    with RES_LOCK:
        RES.append(dict(id=sid, title=title, status=status, seconds=round(secs, 1) if secs is not None else None, detail=detail))
    print("[%s] %-9s %s %s%s" % (status, sid, title, ("(%.1f s) " % secs) if secs is not None else "", detail[:200]), flush=True)


def run_cmd(cmd, out_path, err_path, cwd=None, stdin_path=None, env=None):
    t = time.time()
    fin = open(str(stdin_path), "rb") if stdin_path else subprocess.DEVNULL
    try:
        with open(str(out_path), "wb") as fo, open(str(err_path), "wb") as fe:
            try:
                p = subprocess.Popen([str(c) for c in cmd], stdin=fin, stdout=fo, stderr=fe, cwd=str(cwd) if cwd else None, env=env)
            except OSError as e:
                fe.write(("cannot start: %s\n" % e).encode())
                return -998, time.time() - t
            try:
                rc = p.wait(timeout=IDLE_LIMIT_S)
            except subprocess.TimeoutExpired:
                p.kill()
                try:
                    p.wait(timeout=60)
                except subprocess.TimeoutExpired:
                    pass
                rc = -999
    finally:
        if stdin_path:
            fin.close()
    return rc, time.time() - t


def child_env():
    e = dict(os.environ)
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def have_psutil():
    return importlib.util.find_spec("psutil") is not None


def check_manifest(base, manifest):
    bad, n = [], 0
    for ln in read_text(manifest).split("\n"):
        ln = ln.rstrip("\r")
        if not ln.strip():
            continue
        if "  " not in ln:
            n += 1
            bad.append(ln[:40])                       # a malformed line counts as a mismatch
            continue
        h, rel = ln.split("  ", 1)
        n += 1
        f = base / rel
        if not f.is_file() or sha256_file(f) != h:
            bad.append(rel)
    return n, bad


def id_matches(token, sid):
    """a --only token selects one step id exactly, or a whole family when it ends with a dash (V3-, T1-, C-, P-)"""
    return sid == token or (token.endswith("-") and sid.startswith(token))


# ---------------------------------------------------------------- the plan
def main(argv):
    ap = argparse.ArgumentParser(description="quick replay (level B)", usage="replay_quick.py OUT_DIR [options]")
    ap.add_argument("out_dir", nargs="?")
    ap.add_argument("--pkg", help="package root (the folder with task1/, task3-double-lilypad/, earlier-pack/)")
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--light-jobs", type=int, default=2)
    ap.add_argument("--only", default="")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--full15", action="store_true")
    ap.add_argument("--skip-slices", action="store_true")
    ap.add_argument("--no-static", action="store_true")
    ap.add_argument("--static", action="store_true")
    ap.add_argument("--teeth", action="store_true")
    a = ap.parse_args(argv)
    if sys.version_info < (3, 8):
        print("Python 3.8 or newer is needed")
        return 2
    pkg = Path(a.pkg).resolve() if a.pkg else next((c for c in (HERE, HERE / "pkg") if (c / "task3-double-lilypad").is_dir() and (c / "task1").is_dir() and (c / "earlier-pack").is_dir()), None)
    if pkg is None:
        print("package folders task1/, task3-double-lilypad/, earlier-pack/ not found next to this script (use --pkg)")
        return 2
    if a.out_dir is None:
        if a.teeth:
            out = Path(tempfile.mkdtemp(prefix="replay-quick-teeth-")).resolve()
        elif a.list:
            out = Path(".").resolve()                       # --list never writes
        else:
            print("OUT_DIR is required: a new or empty folder outside the package (only --list and --teeth work without it)")
            return 2
    else:
        out = Path(a.out_dir).resolve()
        if out == pkg or pkg in out.parents:
            print("OUT_DIR must be outside the package folder: %s" % out)
            return 2
        if not a.list and out.exists() and (not out.is_dir() or any(out.iterdir())):
            print("OUT_DIR must be new or empty: %s" % out)
            return 2
    t3, t1, ep = pkg / "task3-double-lilypad", pkg / "task1", pkg / "earlier-pack"
    saved3, saved1 = t3 / "prep" / "final", t1 / "final"
    meta16 = json.loads(read_text(t3 / "controls16" / "planted16_meta.json"))
    cpu = os.cpu_count() or 1
    threads = a.threads if a.threads > 0 else cpu
    jobs = max(0, a.light_jobs)                       # side workers for the single-threaded light commands (each needs about 2 GiB for a planted control)
    sthreads = threads                                # the big runs use all cores one after the other (running them side by side did not help: memory bound)
    v3_steps = V3_STEPS + (V3_FULL if a.full15 else [])
    use_static = (os.name == "nt" or a.static) and not a.no_static
    only = {x.strip() for x in a.only.split(",") if x.strip()}
    if a.only.strip() and not only:
        print("--only needs at least one step id (see --list)")
        return 2

    def wanted(sid):
        return not only or any(id_matches(o, sid) for o in only)

    if a.list:
        for sid, name, args, est in v3_steps:
            print("%-8s ~%3d s  v3 %s   vs prep/final/%s.out.txt" % (sid, est, " ".join(args), name))
        for sid, name, args, est in T1_STEPS:
            print("%-8s ~%3d s  task1 %s   vs task1/final/%s.out.txt" % (sid, est, " ".join(args), name))
        for p in P9:
            print("C-%-6s ~%3d s  two runs of v3 on %s.txt, one stored set (--only-terminal)" % (p, 21, p))
        print("S1       ~ 21 s  test_run_slices.py (20 attack cases)   vs prep/final/17-DRIVER-SELFTEST.txt")
        print("S2       ~ 46 s  run_slices.py 5 slices + verify_slices_independent.py   vs prep/final/09-slices-nh8, 18-INDEPENDENT-VERIFIER-nh8.txt")
        print("P-*      ~ 41 s  earlier-pack: manifest, witness, three programs (the 14-instruction one runs alone for about 40 s)")
        return 0

    if a.teeth:
        out.mkdir(parents=True, exist_ok=True)
        rc_t = run_teeth(pkg, out)
        if a.out_dir is None:
            shutil.rmtree(str(out), ignore_errors=True)     # the temporary folder only held TEETH.txt, which was printed above
        return rc_t

    selectable = [s[0] for s in v3_steps] + [s[0] for s in T1_STEPS] + ["C-" + p for p in P9] + ["S1", "S2", "P-0", "P-1"] + ["P-" + p[0] for p in PACK]
    badtok = [o for o in sorted(only) if not any(id_matches(o, i) for i in selectable)]
    if badtok:
        print("--only %s matches no step. Valid ids: %s (a token that ends in a dash selects a whole family, for example C- or P-; the X-* cross-checks are computed from the V3-xx and T1-xx steps that ran)" % (", ".join(badtok), ", ".join(selectable)))
        return 2

    if shutil.which(CXX) is None:
        print("no C++ compiler '%s' on PATH (set CXX to another one)" % CXX)
        return 2
    need = [t3 / "eden_record_bound_double_lilypad.cpp", t1 / "eden_record_bound15_lilypad.cpp", t3 / "run_slices.py", t3 / "test_run_slices.py",
            t3 / "independent" / "verify_slices_independent.py", t3 / "controls16" / "planted16_meta.json", ep / "replay_60bit.py", ep / "verify_witness.py"]
    miss = [str(p.relative_to(pkg)) for p in need if not p.is_file()]
    if miss:
        print("package files missing: %s" % miss)
        return 2

    out.mkdir(parents=True, exist_ok=True)
    raw = out / "raw"
    work = out / "work"
    raw.mkdir()
    # ---- stage: the scripts look for the program next to themselves, so the needed files are copied under OUT_DIR/work and built there
    w3, w1, wp = work / "task3-double-lilypad", work / "task1", work / "earlier-pack"
    for d in (w3 / "independent", w3 / "controls16", w1, wp / "bin"):
        d.mkdir(parents=True, exist_ok=True)
    for f in ("eden_record_bound_double_lilypad.cpp", "run_slices.py", "test_run_slices.py"):
        shutil.copyfile(str(t3 / f), str(w3 / f))
    shutil.copyfile(str(t3 / "independent" / "verify_slices_independent.py"), str(w3 / "independent" / "verify_slices_independent.py"))
    shutil.copyfile(str(t3 / "controls16" / "planted16_meta.json"), str(w3 / "controls16" / "planted16_meta.json"))
    for p in P9:
        shutil.copyfile(str(t3 / "controls16" / (p + ".txt")), str(w3 / "controls16" / (p + ".txt")))
    shutil.copyfile(str(t1 / "eden_record_bound15_lilypad.cpp"), str(w1 / "eden_record_bound15_lilypad.cpp"))

    # ---- build (once): five programs in parallel
    t0 = time.time()
    builds = [("v3", w3 / "eden_record_bound_double_lilypad.cpp", w3 / ("eden_record_bound_double_lilypad" + EXE), True),
              ("task1", w1 / "eden_record_bound15_lilypad.cpp", w1 / ("eden_record_bound15_lilypad" + EXE), True)]
    for prog, _, _, _ in PACK:
        builds.append((prog, ep / "src" / (prog + ".cpp"), wp / "bin" / (prog + EXE), False))
    linkage = {}

    def build_one(item):
        name, src, exe, pth = item
        for static in ([True] if use_static else []) + [False]:
            cmd = [CXX, "-O3", "-std=c++17"] + (["-static"] if static else []) + (["-pthread"] if pth else []) + ["-o", str(exe), str(src)]
            rc, _ = run_cmd(cmd, raw / ("build-" + name + ("" if static else "-dynamic") + ".out.txt"), raw / ("build-" + name + ("" if static else "-dynamic") + ".err.txt"))
            if rc == 0:
                linkage[name] = "static" if static else "dynamic"
                return rc
        return rc

    with ThreadPoolExecutor(max_workers=len(builds)) as ex:
        rcs = list(ex.map(build_one, builds))
    tb = time.time() - t0
    gxx = subprocess.run([CXX, "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    if any(rcs):
        rec("BUILD", "%s -O3 -std=c++17%s -pthread (5 programs)" % (CXX, " -static" if use_static else ""), "FAIL", tb, "failed: %s (see raw/build-*.err.txt)" % [b[0] for b, r in zip(builds, rcs) if r])
        return finish(out, a, gxx, threads, jobs, sthreads, time.time() - t0)
    dyn = [k for k, v in linkage.items() if v == "dynamic"] if use_static else []      # only a fallback is worth a remark; dynamic is the plain default off Windows
    rec("BUILD", "%s -O3 -std=c++17%s -pthread (5 programs, once)" % (CXX, " -static" if use_static else ""), "PASS", tb,
        "built %s%s; %s" % (", ".join(sorted(linkage)), (" - DYNAMIC link for %s (the programs need the compiler's runtime libraries at run time)" % dyn) if dyn else "", gxx))

    V3 = w3 / ("eden_record_bound_double_lilypad" + EXE)
    T1 = w1 / ("eden_record_bound15_lilypad" + EXE)
    env = child_env()

    # ---- the commands
    jobs_list = []     # (est seconds, id, callable, kind)   kind "heavy": all cores, one after the other; "light": mostly single threaded, runs beside them

    def solver_job(jid, exe, args, th=None):
        def go():
            RAW[jid] = run_cmd([exe] + args + ["--threads", str(th or sthreads)], raw / (jid + ".out.txt"), raw / (jid + ".err.txt"), env=env)
        return go

    for sid, name, args, est in v3_steps:
        if wanted(sid) or wanted("X-"):
            jobs_list.append((est, sid, solver_job(sid, V3, args), "heavy"))
    for sid, name, args, est in T1_STEPS:
        if wanted(sid) or wanted("X-"):
            jobs_list.append((est, sid, solver_job(sid, T1, args), "heavy"))
    if a.full15 and (wanted("X-WEIGHTED") or not only):
        jobs_list.append((14, "XW-a", solver_job("XW-a", V3, ["--prune", "nonsquare", "--require-strong", "--two-helper", "--dd", "6", "--weighted"]), "heavy"))
        jobs_list.append((11, "XW-b", solver_job("XW-b", V3, ["--prune", "nonsquare", "--require-strong", "--two-helper", "--dd", "5"]), "heavy"))
    p9_cmds = {}
    for p in P9:
        if not wanted("C-" + p) and not wanted("C-"):
            continue
        m = meta16[p]
        term = ",".join(map(str, m["stored_level_set"]))
        c = str(CASE[m["expect"]])
        f = w3 / "controls16" / (p + ".txt")
        # exactly the command lines of controls16/run_controls16.py for the 'p9_' sets (--dd 6, one stored set, collapse and plain)
        p9_cmds[p] = {"two": ["--file", f, "--prune", "nonsquare", "--require-strong", "--two-helper", "--dd", "6", "--all", "--list-case", c, "--only-terminal", term],
                      "plain": ["--file", f, "--prune", "nonsquare", "--require-strong", "--dd", "6", "--all", "--list-case", c, "--only-terminal", term]}
        for k in ("two", "plain"):
            jobs_list.append((11, "C-%s.%s" % (p, k), solver_job("C-%s.%s" % (p, k), V3, p9_cmds[p][k], th=2), "light"))   # one stored set: the work is the single-threaded level building
    psutil_ok = have_psutil()                         # only the lab's run_slices.py needs it; this script itself uses the standard library only
    run_slices = psutil_ok and not a.skip_slices
    if run_slices and (wanted("S1") or not only):
        def selftest():
            RAW["S1"] = run_cmd([sys.executable, "-B", w3 / "test_run_slices.py", work / "driver-selftest"], raw / "S1.out.txt", raw / "S1.err.txt", env=env)
        jobs_list.append((21, "S1", selftest, "light"))
    if run_slices and (wanted("S2") or not only):
        def slices():
            sl = work / "slices-nh8"
            RAW["S2"] = run_cmd([sys.executable, "-B", w3 / "run_slices.py", sl, "5", "--", "--prune", "nonsquare", "--require-strong", "--two-helper", "--threads", str(sthreads)],
                                raw / "S2.out.txt", raw / "S2.err.txt", env=env)
            if RAW["S2"][0] == 0:
                t = time.time()
                rc, _ = run_cmd([sys.executable, "-B", w3 / "independent" / "verify_slices_independent.py", sl, "--expect-nh", "8"], raw / "S2v.out.txt", raw / "S2v.err.txt", env=env)
                RAW["S2v"] = (rc, time.time() - t)
        jobs_list.append((46, "S2", slices, "heavy"))

    # the earlier pack's three programs; the 14-instruction one is single threaded and runs beside everything else
    pack_threads = []
    for prog, stdin_f, exp, est in PACK:
        if wanted("P-") or wanted("P-" + prog):
            def go(prog=prog, stdin_f=stdin_f):
                RAW["P-" + prog] = run_cmd([wp / "bin" / (prog + EXE)], raw / ("P-" + prog + ".out.txt"), raw / ("P-" + prog + ".err.txt"), stdin_path=(ep / stdin_f) if stdin_f else None)
            th = threading.Thread(target=go)
            th.start()
            pack_threads.append(th)

    heavy = [j for j in jobs_list if j[3] == "heavy"]
    light = [j for j in jobs_list if j[3] == "light"]
    if jobs == 0:
        heavy, light = heavy + light, []
    t_run = time.time()
    with ThreadPoolExecutor(max_workers=1) as hp, ThreadPoolExecutor(max_workers=max(1, jobs)) as lp:
        futs = [lp.submit(j[2]) for j in light] + [hp.submit(j[2]) for j in heavy]    # the light commands start at once and run beside the big ones
        for f in futs:
            try:
                f.result()
            except Exception as e:                  # a crash inside the script must never look like a pass
                rec("INTERNAL", "a command could not be run by this script", "FAIL", None, repr(e)[:200])
    for th in pack_threads:
        th.join()
    t_run = time.time() - t_run

    # ---- evaluate (fast; nothing runs here)
    def ev_solver(sid, title, jid, saved_dir, name, verdict="EXCLUDED"):
        if jid not in RAW:
            return rec(sid, title, "FAIL", None, "the command did not run")
        rc, wall = RAW[jid]
        so, se = saved_dir / (name + ".out.txt"), saved_dir / (name + ".err.txt")
        if rc != 0:
            return rec(sid, title, "FAIL", wall, "exit code %d (see raw/%s.err.txt)" % (rc, jid))
        if not so.is_file() or not se.is_file():
            return rec(sid, title, "SKIP", wall, "saved output %s is not in the package" % (so if not so.is_file() else se).relative_to(pkg))
        got, want = norm_out(read_bytes(raw / (jid + ".out.txt"))), norm_out(read_bytes(so))
        if not got or not want:
            return rec(sid, title, "FAIL", wall, "empty output")
        d = first_diff(got, want, "stdout")
        if d is None and verdict_of(got) != verdict:
            d = "verdict is %s, expected %s" % (verdict_of(got), verdict)
        lg, bad = levels_err(read_bytes(raw / (jid + ".err.txt")))
        if d is None and bad:
            d = "stderr shows %s" % bad[:2]
        if d is None and se.is_file():
            lw, _ = levels_err(read_bytes(se))
            if lg != lw or not lg:
                d = "stderr 'level N states S' lines differ: got %s want %s" % (lg, lw)
        if d:
            return rec(sid, title, "DIFF", wall, d)
        return rec(sid, title, "PASS", wall, "%d lines equal to %s (%d level lines), threads %d" % (len(got), so.relative_to(pkg).as_posix(), len(lg), sthreads))

    outs = {}
    for sid, name, args, est in v3_steps:
        if (wanted(sid)) and sid in [j[1] for j in jobs_list]:
            ev_solver(sid, "v3 %s" % " ".join(args), sid, saved3, name)
            outs[sid] = norm_out(read_bytes(raw / (sid + ".out.txt")))
    for sid, name, args, est in T1_STEPS:
        if (wanted(sid)) and sid in [j[1] for j in jobs_list]:
            ev_solver(sid, "task1 %s" % " ".join(args), sid, saved1, name)
            outs[sid] = norm_out(read_bytes(raw / (sid + ".out.txt")))

    def have(*ids):
        return all(i in outs for i in ids)

    def cmp_terms(x, y):
        tx, ty = kv(line_of(outs[x], "TERMINALS")), kv(line_of(outs[y], "TERMINALS"))
        cx, cy = kv(line_of(outs[x], "COUNTERS")), kv(line_of(outs[y], "COUNTERS"))
        return tx, ty, cx, cy

    # X-1: the two-helper collapse leaves the stored sets and the candidate list unchanged (fingerprints are order-sensitive hashes of the stored list)
    for plain, two, label in (("V3-04", "V3-05", "nonsquare"), ("V3-03", "V3-06", "strong"), ("V3-03c", "V3-07", "none")):
        if have(plain, two):
            tx, ty, cx, cy = cmp_terms(plain, two)
            fpx = re.search(r"fingerprint=(\d+)", line_of(outs[plain], "TERMINALS") or "")
            fpy = re.search(r"fingerprint=(\d+)", line_of(outs[two], "TERMINALS") or "")
            ths = kv(line_of(outs[two], "TWOHELPER"))
            ok = (fpx and fpy and fpx.group(1) == fpy.group(1) and tx.get("total") == ty.get("total") and cx.get("candidates") == cy.get("candidates") and cx.get("candidates", 0) > 0
                  and ths.get("collapsed", -1) + ths.get("not_collapsed", -1) == ty.get("total") and cx.get("full_early", 1) == cy.get("full_early", 1) == 0)
            rec("X-1-" + label.replace(" ", ""), "same stored sets and candidates with and without the collapse (%s prune)" % label, "PASS" if ok else "DIFF", None,
                "terminals %s, fingerprint %s, candidates %s, collapsed %s + enumerated %s" % (ty.get("total"), fpy.group(1) if fpy else None, cy.get("candidates"), ths.get("collapsed"), ths.get("not_collapsed")))
    # X-2: v3 = reviewed task1 solver on the real 15-instruction run (strong prune): same counters
    if have("V3-03", "T1-03"):
        a3, a1 = outs["V3-03"], outs["T1-03"]
        ok = (line_of(a3, "PHASE2") == line_of(a1, "PHASE2") and line_of(a3, "PHASE2") is not None and (line_of(a3, "LEVELS") or "").startswith(line_of(a1, "LEVELS") or "\0")
              and (line_of(a3, "TERMINALS") or "").startswith(line_of(a1, "TERMINALS").split(" range=")[0] if line_of(a1, "TERMINALS") else "\0") and verdict_of(a3) == verdict_of(a1) == "EXCLUDED")
        rec("X-2", "v3 = reviewed task1 solver on the 15-instruction problem (strong prune): LEVELS, TERMINALS, PHASE2, verdict", "PASS" if ok else "DIFF", None, (line_of(a3, "PHASE2") or "")[:120])
    # X-3: v3 regression = the earlier pack's published numbers (states, leaves, pruned by growth)
    for sid, exp in (("V3-01", "eden_record_bound.expected.txt"), ("V3-02", "eden_record_bound14_cluster.expected.txt")):
        if sid in outs and (ep / "expected" / exp).is_file():
            pk = {ln.split()[0]: ln.split()[1:] for ln in text_lines(read_bytes(ep / "expected" / exp)) if ln.strip()}
            lv = (line_of(outs[sid], "LEVELS") or "")
            st = re.search(r"states:([ \d]+)\|", lv)
            pr = re.search(r"pruned_by_growth: (\d+)", lv)
            tt = kv(line_of(outs[sid], "TERMINALS"))
            ok = (st and st.group(1).split() == pk.get("states") and pr and [pr.group(1)] == pk.get("pruned") and [str(tt.get("total"))] == pk.get("leaves") and pk.get("status") == ["EXCLUDED"])
            rec("X-3-" + sid[-2:], "v3 %s = earlier-pack %s: states, leaves, pruned_by_growth" % (sid, exp.replace(".expected.txt", "")), "PASS" if ok else "DIFF", None,
                "states %s, leaves %s, pruned %s" % (" ".join(pk.get("states", [])), pk.get("leaves"), pk.get("pruned")))
    # X-WEIGHTED (only with --full15): the streaming cross-check pair B, with the lab's own comparer
    if "XW-a" in RAW and "XW-b" in RAW:
        rc, _ = run_cmd([sys.executable, "-B", str(t3 / "compare_weighted.py"), raw / "XW-a.out.txt", raw / "XW-b.out.txt"], raw / "XW.compare.txt", raw / "XW.compare.err.txt", env=env)
        ln = text_lines(read_bytes(raw / "XW.compare.txt"))
        last = [x for x in ln if x.strip()][-1] if any(x.strip() for x in ln) else ""
        rec("X-WEIGHTED", "streaming cross-check: stored level (weighted) = streamed level, every counter", "PASS" if rc == 0 and last.startswith("WEIGHTED CROSS-CHECK: PASS") else "DIFF", None, last)

    # C-p9_*: planted 16-instruction sets
    for p in P9:
        if ("C-" + p + ".two") in RAW and ("C-" + p + ".plain") in RAW:
            ids = ("C-%s.two" % p, "C-%s.plain" % p)
            title = "planted 16-instruction set %s (%s): solver must find the planted program" % (p, meta16[p]["expect"])
            wall = RAW[ids[0]][1] + RAW[ids[1]][1]
            if RAW[ids[0]][0] != 0 or RAW[ids[1]][0] != 0:
                rec("C-" + p, title, "FAIL", wall, "exit codes %s" % [RAW[i][0] for i in ids])
                continue
            saved_dir = t3 / "controls16" / "out"
            d = None
            for i, tag in zip(ids, ("term_two", "term_plain")):
                so = saved_dir / ("%s.%s.out.txt" % (p, tag))
                if so.is_file():
                    d = d or first_diff(norm_out(read_bytes(raw / (i + ".out.txt"))), norm_out(read_bytes(so)), tag)
                else:
                    d = d or "saved output %s missing" % so.name
            good, why = check_p9(p, meta16[p], read_bytes(raw / (ids[0] + ".out.txt")), read_bytes(raw / (ids[1] + ".out.txt")))
            rec("C-" + p, title, "PASS" if good and not d else "DIFF", wall, (d or why) if d or not good else "outputs equal to controls16/out; " + why)

    # S1 / S2
    if (not psutil_ok or a.skip_slices) and (wanted("S1") or wanted("S2") or not only):
        why = "--skip-slices was given - NOT CHECKED" if a.skip_slices else "python package 'psutil' is not installed (run_slices.py imports it): pip install psutil, then run again - NOT CHECKED"
        for sid, title in (("S1", "slice driver self-test (20 attack cases)"), ("S2", "5-slice run of the 15-instruction problem + independent verifier")):
            if not only or wanted(sid):
                rec(sid, title, "SKIP", None, why)
    if "S1" in RAW:
        rc, wall = RAW["S1"]
        so = saved3 / "17-DRIVER-SELFTEST.txt"
        got, want = norm_pack(read_bytes(raw / "S1.out.txt")), (norm_pack(read_bytes(so)) if so.is_file() else [])
        d = first_diff(got, want, "self-test output") if want else "saved 17-DRIVER-SELFTEST.txt missing"
        ok = rc == 0 and d is None and len(got) == 21 and got[-1] == "DRIVER SELF-TEST: PASS" and sum(1 for g in got if g.startswith("PASS ")) == 20
        rec("S1", "slice driver self-test (20 attack cases)", "PASS" if ok else "DIFF", wall, "20 PASS lines equal to prep/final/17-DRIVER-SELFTEST.txt" if ok else (d or "exit code %d" % rc))
    if "S2" in RAW:
        rc, wall = RAW["S2"]
        sl, ref = work / "slices-nh8", saved3 / "09-slices-nh8"
        why = None
        if rc != 0:
            why = "run_slices.py exit code %d" % rc
        else:
            for n in ["plan.out.txt"] + ["slice_%03d.out.txt" % i for i in range(5)]:
                if not (ref / n).is_file():
                    why = "saved %s missing" % n
                    break
                why = why or first_diff(norm_out(read_bytes(sl / n)), norm_out(read_bytes(ref / n)), n)
            if why is None:
                pa, pb = json.loads(read_text(sl / "plan.json")), json.loads(read_text(ref / "plan.json"))

                def noth(args):
                    r, skip = [], False
                    for x in args:
                        if skip:
                            skip = False
                        elif x == "--threads":
                            skip = True
                        else:
                            r.append(x)
                    return r
                for k in ("total", "fingerprint", "nslices", "instance", "levels"):
                    if pa.get(k) != pb.get(k):
                        why = "plan.json %s differs: got %r want %r" % (k, pa.get(k), pb.get(k))
                        break
                if why is None and noth(pa["solver_args"]) != noth(pb["solver_args"]):
                    why = "plan.json solver_args differ"
            if why is None:
                def mask_merged(path):
                    r = []
                    for ln in text_lines(read_bytes(path)):
                        ln = re.sub(r"--threads \d+", "--threads *", ln)
                        ln = re.sub(r"^solver program sha256 [0-9a-f]{64} ", "solver program sha256 * ", ln)
                        ln = re.sub(r"^wall time of the slices: .*$", "wall time of the slices: *", ln)
                        if ln.strip():
                            r.append(ln)
                    return r
                why = first_diff(mask_merged(sl / "MERGED.txt"), mask_merged(ref / "MERGED.txt"), "MERGED.txt")
            if why is None:
                ml = [x for x in text_lines(read_bytes(sl / "MERGED.txt")) if x.strip()] if (sl / "MERGED.txt").is_file() else []
                if not ml or ml[-1] != "MERGED RESULT: EXCLUDED":
                    why = "MERGED.txt does not end with MERGED RESULT: EXCLUDED"
        rec("S2a", "5-slice run, 15 instructions, nonsquare + collapse: plan, 5 slices and MERGED.txt equal the saved run 09-slices-nh8", "PASS" if why is None else "DIFF", wall, why or "plan.out.txt + 5 slice outputs + plan.json fields + MERGED.txt (sha, wall time, threads masked) equal")
        if "S2v" in RAW:
            rcv, wv = RAW["S2v"]
            sv = saved3 / "18-INDEPENDENT-VERIFIER-nh8.txt"
            got = [x for x in text_lines(read_bytes(raw / "S2v.out.txt")) if x.strip()]
            want = [x for x in text_lines(read_bytes(sv)) if x.strip()] if sv.is_file() else []
            d = first_diff(got[1:], want[1:], "verifier output (line 1 = run folder, not compared)") if want else "saved verifier output missing"
            ok = rcv == 0 and d is None and got and got[-1] == "INDEPENDENT VERDICT: EXCLUDED_JUSTIFIED" and sum(1 for x in got if x.startswith("OK ")) >= 200 and not any(x.startswith("FAIL") for x in got)
            rec("S2b", "independent verifier accepts the fresh 5-slice run (every check OK, same lines as the saved verifier output)", "PASS" if ok else "DIFF", wv,
                ("%d OK lines, verdict EXCLUDED_JUSTIFIED" % sum(1 for x in got if x.startswith("OK "))) if ok else (d or "exit code %d" % rcv))
        else:
            rec("S2b", "independent verifier", "SKIP", None, "not run because the slice run did not finish")

    # earlier pack
    if wanted("P-") or wanted("P-0") or wanted("P-1") or any(wanted("P-" + p_[0]) for p_ in PACK):
        n, bad = check_manifest(ep, ep / "MANIFEST.sha256")
        rec("P-0", "earlier-pack: sha256 of %d files vs its MANIFEST.sha256" % n, "PASS" if not bad and n > 0 else "DIFF", None, "mismatches=%s" % bad)
        t = time.time()
        rc, _ = run_cmd([sys.executable, "-I", "-B", ep / "verify_witness.py"], raw / "P-witness.out.txt", raw / "P-witness.err.txt", env=env)
        so = [x for x in text_lines(read_bytes(raw / "P-witness.out.txt")) if x.strip()]
        rec("P-1", "earlier-pack: the 23-instruction witness (verify_witness.py)", "PASS" if rc == 0 and any("VALID" in x for x in so) else "DIFF", time.time() - t, (so[-2] if len(so) > 1 else "")[:160])
        for prog, stdin_f, exp, est in PACK:
            if "P-" + prog not in RAW:
                if wanted("P-") or wanted("P-" + prog):
                    rec("P-" + prog, "earlier-pack: %s" % prog, "FAIL", None, "the program did not run")
                continue
            rc, wall = RAW["P-" + prog]
            if not (ep / exp).is_file():
                rec("P-" + prog, "earlier-pack: %s" % prog, "SKIP", wall, "saved output %s is not in the package" % exp)
                continue
            got, want = norm_pack(read_bytes(raw / ("P-" + prog + ".out.txt"))), norm_pack(read_bytes(ep / exp))
            d = first_diff(got, want, "stdout") if got and want else "empty output"
            rec("P-" + prog, "earlier-pack: %s" % prog, "PASS" if rc == 0 and d is None else "DIFF", wall, ("%d lines equal to %s" % (len(got), exp)) if rc == 0 and d is None else (d or "exit code %d" % rc))

    print("commands: %d, wall time of the run phase %.1f s (big runs one after the other with %d threads; %d side worker(s) for the light ones)" % (len(jobs_list), t_run, sthreads, jobs))
    return finish(out, a, gxx, threads, jobs, sthreads, time.time() - t0, linkage)


def finish(out, a, gxx, threads, jobs, sthreads, total, linkage=None):
    only_tokens = [x.strip() for x in (a.only or "").split(",") if x.strip()]
    for o in only_tokens:                             # a filter that matches nothing must never end in ALL PASS
        if not any(id_matches(o, r["id"]) for r in RES):
            rec("ONLY", "--only %s" % o, "FAIL", None, "matched no step that was evaluated (see --list for the ids; a token that ends in a dash selects a family)")
    order = {"BUILD": 0}
    rows = sorted(RES, key=lambda r: (order.get(r["id"], 1), r["id"]))
    cnt = {}
    for r in rows:
        cnt[r["status"]] = cnt.get(r["status"], 0) + 1
    lines = ["# REPLAY_QUICK_RESULT (level B)", "", "Run folder: `<OUT_DIR>`", "",
             "Toolchain: %s; Python %s; %s; cores %s; solver threads %d, side workers %d" % (gxx, platform.python_version(), platform.system(), os.cpu_count(), sthreads, jobs),
             "Linkage: %s" % (linkage or {}), "Total wall time: %.1f s" % total, "",
             "| id | check | result | seconds | detail |", "|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %s | %s | %s | %s | %s |" % (r["id"], r["title"].replace("|", "/"), r["status"], r["seconds"] if r["seconds"] is not None else "", r["detail"].replace("|", "/")[:300]))
    lines += ["", "Totals: %s" % cnt, "",
              "Masked as time-dependent (and nothing else): STATUS seconds=, INSTANCE threads=, stderr t=/progress lines, earlier-pack 'seconds' lines,",
              "slice-run solver sha256 / wall time / peak memory / --threads. Every counter, fingerprint and verdict is compared exactly."]
    write_text(out / "REPLAY_QUICK_RESULT.md", "\n".join(lines) + "\n")
    write_text(out / "result.json", json.dumps(dict(total_seconds=round(total, 1), results=rows, totals=cnt), indent=1) + "\n")
    bad = cnt.get("DIFF", 0) + cnt.get("FAIL", 0)
    print("TOTAL %.1f s   %s" % (total, cnt))
    if bad:
        print("NOT ALL PASS")
        return 1
    if cnt.get("SKIP", 0):
        print("NO FAILURE, BUT %d STEP(S) WERE SKIPPED (not checked)" % cnt["SKIP"])
        return 4
    if only_tokens or a.skip_slices:
        print("SUBSET ONLY: %d step(s) passed; this is NOT the full replay (--only or --skip-slices was given)" % cnt.get("PASS", 0))
        return 4
    print("ALL PASS")
    return 0


# ---------------------------------------------------------------- does the comparison logic have teeth? (no solver run)
def run_teeth(pkg, out):
    t3, ep = pkg / "task3-double-lilypad", pkg / "earlier-pack"
    saved = t3 / "prep" / "final" / "05-nh8-nonsquare-two.out.txt"
    base = read_text(saved)
    ref = norm_out(base)
    rows = []

    def expect(name, text, same):
        got = norm_out(text)
        eq = bool(got) and got == ref
        ok = (eq == same)
        rows.append((name, ok, "equal" if eq else (first_diff(got, ref) or "empty")[:150]))

    expect("0 the saved file against itself", base, True)
    expect("1 other thread count and other running time (must still be equal)", re.sub(r"seconds=[-+0-9.eE]+", "seconds=999.5", re.sub(r"threads=\d+", "threads=3", base)), True)
    expect("2 CRLF line ends (must still be equal)", base.replace("\n", "\r\n"), True)
    expect("3 one counter changed (candidates=18192 -> 18193)", base.replace("candidates=18192", "candidates=18193", 1), False)
    expect("4 verdict EXCLUDED -> HIT in RESULT", base.replace("RESULT 60bit_multi_target EXCLUDED", "RESULT 60bit_multi_target HIT"), False)
    expect("5 fingerprint last digit changed", base.replace("fingerprint=12901629084766335513", "fingerprint=12901629084766335514"), False)
    expect("6 a line missing (PHASE2)", "\n".join(ln for ln in base.split("\n") if not ln.startswith("PHASE2")), False)
    expect("7 output cut after the third line", "\n".join(base.split("\n")[:3]), False)
    expect("8 empty output", "", False)
    expect("9 an extra line appended", base + "WITNESS case=1 helpers=1 : 7\n", False)
    expect("10 a time token hidden in another line must NOT be masked (counter line edited)", base.replace("expansions=1311", "expansions=1311 seconds=5"), False)
    # stderr comparer
    se = read_text(t3 / "prep" / "final" / "05-nh8-nonsquare-two.err.txt")
    lv, bad = levels_err(se)
    ok_err = (len(lv) == 6 and lv[-1] == (6, 4171716) and not bad
              and levels_err(se.replace("level 6 states 4171716", "level 6 states 4171717"))[0] != lv and levels_err(se + "FAIL x (line 1)\n")[1])
    rows.append(("11 stderr 'level N states S' lines: equal, one number changed, a FAIL line", ok_err, "%d level lines" % len(lv)))
    # planted-control logic
    meta = json.loads(read_text(t3 / "controls16" / "planted16_meta.json"))["p9_path2a"]
    two = read_text(t3 / "controls16" / "out" / "p9_path2a.term_two.out.txt")
    plain = read_text(t3 / "controls16" / "out" / "p9_path2a.term_plain.out.txt")
    g0, _ = check_p9("p9_path2a", meta, two, plain)
    g1, _ = check_p9("p9_path2a", meta, two.replace("RESULT p9_path2a HIT", "RESULT p9_path2a EXCLUDED"), plain)
    g2, _ = check_p9("p9_path2a", meta, re.sub(r"WITNESS case=3[^\n]*\n", "", two), plain)
    g3, _ = check_p9("p9_path2a", meta, two.replace("hits_path2a=2", "hits_path2a=0"), plain)
    g4, _ = check_p9("p9_path2a", meta, two, plain.replace("prelast_states_with_hit=2", "prelast_states_with_hit=1"))
    g5, _ = check_p9("p9_path2a", meta, "", plain)
    rows.append(("12 planted control: saved outputs accepted; HIT->EXCLUDED, planted WITNESS lines removed, path counter 0, collapse/plain mismatch, empty output all refused",
                 g0 and not (g1 or g2 or g3 or g4 or g5), "accepted=%s refused=%s" % (g0, [not g for g in (g1, g2, g3, g4, g5)])))
    # earlier-pack normaliser
    exp = read_text(ep / "expected" / "eden_record_bound.expected.txt")
    rows.append(("13 earlier-pack normaliser: 'seconds' line ignored, a changed counter is not",
                 norm_pack(exp) == norm_pack(exp.replace("seconds 2.04545", "seconds 9.9")) and norm_pack(exp) != norm_pack(exp.replace("pruned 287124", "pruned 287125")), ""))
    ok = all(r[1] for r in rows)
    body = ["%s %s %s" % ("OK  " if r[1] else "FAIL", r[0], r[2]) for r in rows] + ["TEETH CHECK OF THE COMPARISON LOGIC: %s" % ("PASS" if ok else "FAIL")]
    write_text(out / "TEETH.txt", "\n".join(body) + "\n")
    print("\n".join(body))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
