# run_slices.py OUTDIR NSLICES [--pilot F] [--max-hours H] -- SOLVER_ARGS...
# Runs the solver over all terminal sets in NSLICES consecutive slices (resumable: a finished slice is never re-run),
# measures wall time and peak memory of every slice, and merges the slices into one verdict.
#
# "MERGED RESULT: EXCLUDED" is written only if ALL of this holds (driver version 2, hardened after an independent attack
# on version 1, see REVIEW-V3.md section 5):
#   * the folder was planned by this call or an earlier one with exactly these solver arguments and this slice count
#   * the solver program is byte-identical (sha256) to the one that planned the run and made every slice
#   * every slice 0..n-1 is present, its solver exit code was 0, and its output file is byte-identical to what was
#     written when the slice ran (sha256 recorded in slice_NNN.meta.json)
#   * every slice output holds exactly one INSTANCE, LEVELS, TERMINALS, COUNTERS and RESULT line; the INSTANCE line
#     (apart from the thread count) and the LEVELS line equal those of the plan run
#   * the ranges are the contiguous partition of 0..N; every slice says of=N, processed = its range length, full_hits=0
#     and the plan's fingerprint, in the RESULT line and in the TERMINALS line
#   * the four full-hit counters are 0 in every slice
# Exit codes: 0 = EXCLUDED, 10 = HIT (a program was found: see the slice named in MERGED.txt), 1 = stopped or not
# finished (no verdict), 2 = usage. An older MERGED.txt is moved to MERGED.previous.txt at the start of every call.
# Options that make a run partial (--pilot, --only-terminal, --range) are refused after "--".
# With --pilot F the driver runs ONE sampled run (every F-th terminal set) and prints measured time, peak memory and the
# projected time of the full run. A pilot never gives a verdict.
# A slice that runs longer than --max-hours (default 6) or uses more than 10 GiB is stopped; run the same command again.
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import psutil

HERE = Path(__file__).resolve().parent
EXE = HERE / "eden_record_bound_double_lilypad.exe"
MAX_S = 6 * 3600.0
MAX_GIB = 10.0          # the solver is stopped if it ever uses more memory than this
FORBIDDEN = ("--pilot", "--only-terminal", "--range")
EXIT_HIT = 10


class Stop(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Stop(msg)


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def wbytes(path, s):
    Path(path).write_bytes(s.encode("utf-8"))


def run_measured(args, out_path, err_path):
    t0 = time.time()
    peak = [0]
    with open(out_path, "wb") as o, open(err_path, "wb") as e:
        p = subprocess.Popen([str(EXE)] + args, stdout=o, stderr=e)
        ps = psutil.Process(p.pid)

        def watch():
            while p.poll() is None:
                try:
                    peak[0] = max(peak[0], ps.memory_info().rss)
                    if peak[0] > MAX_GIB * 2 ** 30:          # memory watchdog: stop the solver, never let it fill the machine
                        p.kill()
                except psutil.Error:
                    pass
                time.sleep(0.25)
        th = threading.Thread(target=watch, daemon=True)
        th.start()
        try:
            rc = p.wait(timeout=MAX_S)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(timeout=60)
            rc = -999
        th.join(timeout=2)
    return rc, time.time() - t0, peak[0] / 2 ** 30


def kv(line):
    return {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", line or "")}


def one(text, tag):
    """the line of this kind if there is EXACTLY one, else None"""
    found = [ln for ln in text.splitlines() if ln.startswith(tag + " ")]
    return found[0] if len(found) == 1 else None


def norm_instance(ln):
    return re.sub(r" threads=\d+", "", ln)


def run(argv):
    global MAX_S
    if "--" not in argv or argv.index("--") < 2:
        print("usage: run_slices.py OUTDIR NSLICES [--pilot F] [--max-hours H] -- SOLVER_ARGS...")
        return 2
    sep = argv.index("--")
    head, sargs = argv[:sep], argv[sep + 1:]
    out = Path(head[0]).resolve()
    nsl = int(head[1])
    pilot = int(head[head.index("--pilot") + 1]) if "--pilot" in head else 0
    if "--max-hours" in head:
        MAX_S = float(head[head.index("--max-hours") + 1]) * 3600.0
    need(nsl >= 1, "NSLICES must be at least 1")
    need(not [x for x in sargs if x in FORBIDDEN], "the solver arguments may not contain --pilot, --only-terminal or --range")
    need(EXE.exists(), "solver program not found next to this script")
    out.mkdir(parents=True, exist_ok=True)
    exe_sha = sha_bytes(EXE.read_bytes())

    if pilot:
        rc, wall, peak = run_measured(sargs + ["--pilot", str(pilot)], out / "pilot.out.txt", out / "pilot.err.txt")
        txt = (out / "pilot.out.txt").read_text()
        err = (out / "pilot.err.txt").read_text()
        lv = [float(x) for x in re.findall(r"^level \d+ states \d+ t=([0-9.e+-]+)s", err, re.M)]
        t_levels = lv[-1] if lv else 0.0
        term = kv(one(txt, "TERMINALS"))
        ntot, nproc = term.get("total", 0), term.get("processed", 0)
        per = (wall - t_levels) / max(1, nproc)
        full = t_levels + per * ntot
        rep = dict(rc=rc, pilot_every=pilot, wall_s=round(wall, 1), level_building_s=round(t_levels, 1), terminals_total=ntot, terminals_sampled=nproc,
                   seconds_per_terminal=per, projected_full_run_s=round(full, 0), projected_full_run_min=round(full / 60, 1),
                   projected_with_slices_min=round((full + (nsl - 1) * t_levels) / 60, 1), peak_ram_gib=round(peak, 2),
                   status=(one(txt, "STATUS") or "").strip(), solver_args=sargs, exe_sha256=exe_sha)
        wbytes(out / "PILOT.json", json.dumps(rep, indent=1))
        for k, v in rep.items():
            print("%-28s %s" % (k, v))
        return 0 if rc == 0 else 1

    merged = out / "MERGED.txt"
    if merged.exists():                      # an older verdict never stays in place while this call works or after it fails
        os.replace(merged, out / "MERGED.previous.txt")

    # the plan: the terminal list (count, fingerprint) and the exact settings; an empty range builds the levels only
    plan = out / "plan.json"
    if not plan.exists():
        need(not list(out.glob("slice_*")), "this folder holds slice files but no plan.json: use a new folder")
        rc, wall, peak = run_measured(sargs + ["--range", "0", "0"], out / "plan.out.txt", out / "plan.err.txt")
        txt = (out / "plan.out.txt").read_text()
        r = one(txt, "RESULT")
        if rc == 0 and r and len(r.split()) >= 3 and r.split()[2] == "HIT":
            wbytes(merged, "MERGE: the plan run itself found a program\nMERGED RESULT: HIT (see plan.out.txt for the witness program)\n")
            print("MERGED RESULT: HIT (see plan.out.txt for the witness program)")
            return EXIT_HIT
        t = kv(one(txt, "TERMINALS"))
        need(rc == 0 and t.get("total", 0) > 0 and one(txt, "INSTANCE") and one(txt, "LEVELS"), "the plan run failed (exit code %d): the terminal list could not be read" % rc)
        wbytes(plan, json.dumps(dict(total=t["total"], fingerprint=t["fingerprint"], nslices=nsl, solver_args=sargs, exe_sha256=exe_sha,
                                     instance=norm_instance(one(txt, "INSTANCE")), levels=one(txt, "LEVELS"), level_building_s=round(wall, 1)), indent=1))
    P = json.loads(plan.read_text())
    need(P.get("solver_args") == sargs and P.get("nslices") == nsl, "this output folder belongs to a different run (other solver arguments or slice count): use a new folder")
    need(P.get("exe_sha256") == exe_sha, "the solver program is not the one this run was planned with: use a new folder")
    need(isinstance(P.get("total"), int) and P["total"] > 0 and P.get("instance") and P.get("levels"), "plan.json is incomplete: use a new folder")
    N = P["total"]
    bounds = [(i * N // nsl, (i + 1) * N // nsl) for i in range(nsl)]

    def slice_state(i):
        f, mf = out / ("slice_%03d.out.txt" % i), out / ("slice_%03d.meta.json" % i)
        if not f.exists() or not mf.exists():
            return None
        try:
            meta = json.loads(mf.read_text())
        except ValueError:
            return None
        raw = f.read_bytes()
        if meta.get("rc") != 0 or meta.get("exe_sha256") != exe_sha or meta.get("out_sha256") != sha_bytes(raw):
            return None
        txt = raw.decode("utf-8", "replace")
        r, inst, lv, term, cnt = one(txt, "RESULT"), one(txt, "INSTANCE"), one(txt, "LEVELS"), one(txt, "TERMINALS"), one(txt, "COUNTERS")
        if not (r and inst and lv and term and cnt):          # also refuses an output that holds several puzzles
            return None
        if norm_instance(inst) != P["instance"] or lv != P["levels"]:
            return None
        tok = r.split()
        if len(tok) < 3:
            return None
        if tok[2] == "HIT":
            return "HIT"
        lo, hi = bounds[i]
        t = kv(term)
        m = re.search(r"PARTIAL_NO_CLAIM range=(\d+)-(\d+) of=(\d+) processed=(\d+) full_hits=(\d+) fingerprint=(\d+)$", r)
        if m and tuple(int(x) for x in m.groups()) == (lo, hi, N, hi - lo, 0, P["fingerprint"]) and (t.get("total"), t.get("processed"), t.get("fingerprint")) == (N, hi - lo, P["fingerprint"]):
            return "DONE"
        if nsl == 1 and len(tok) == 3 and tok[2] == "EXCLUDED" and (t.get("total"), t.get("processed"), t.get("fingerprint")) == (N, N, P["fingerprint"]):
            return "DONE"
        return None

    for i, (lo, hi) in enumerate(bounds):
        st = slice_state(i)
        if st == "DONE":
            continue
        if st == "HIT":
            break
        tmp_o, tmp_e = out / ("tmp_slice_%03d.out.txt" % i), out / ("slice_%03d.err.txt" % i)
        args = sargs + ["--range", str(lo), str(hi)]
        rc, wall, peak = run_measured(args, tmp_o, tmp_e)
        if rc != 0:
            os.replace(tmp_o, out / ("failed_slice_%03d.out.txt" % i))
            print("slice %d of %d: the solver ended with exit code %d (output kept as failed_slice_%03d.out.txt). Stopping without a verdict; run the same command again to resume." % (i + 1, nsl, rc, i))
            return 1
        raw = tmp_o.read_bytes()
        os.replace(tmp_o, out / ("slice_%03d.out.txt" % i))
        wbytes(out / ("slice_%03d.meta.json" % i), json.dumps(dict(rc=rc, wall_s=round(wall, 1), peak_gib=round(peak, 2), exe_sha256=exe_sha, out_sha256=sha_bytes(raw), solver_args=args)))
        st = slice_state(i)
        msg = "%s slice %d of %d (terminals %d..%d): rc %d, %.0f s, peak %.2f GiB, %s" % (time.strftime("%H:%M:%S"), i + 1, nsl, lo, hi, rc, wall, peak, st)
        print(msg, flush=True)
        with open(out / "progress.log", "ab") as log:
            log.write((msg + "\n").encode("utf-8"))
        if st is None:
            print("slice %d of %d did not give a clean result. Stopping without a verdict; run the same command again to resume." % (i + 1, nsl))
            return 1
        if st == "HIT":
            break

    # merge
    states = [slice_state(i) for i in range(nsl)]
    lines = ["MERGE of %d slices, solver args: %s" % (nsl, " ".join(sargs))]
    if "HIT" in states:
        i = states.index("HIT")
        lines.append("MERGED RESULT: HIT (see slice_%03d.out.txt for the witness program)" % i)
        wbytes(merged, "\n".join(lines) + "\n")
        print("\n".join(lines))
        return EXIT_HIT
    need(all(s == "DONE" for s in states), "not every slice is finished (%d of %d)" % (sum(1 for s in states if s == "DONE"), nsl))
    tot, wall, peak = {}, 0.0, 0.0
    for i in range(nsl):
        txt = (out / ("slice_%03d.out.txt" % i)).read_text()
        for k, v in kv(one(txt, "COUNTERS")).items():
            tot[k] = tot.get(k, 0) + v
        tot["terminals"] = tot.get("terminals", 0) + kv(one(txt, "TERMINALS"))["processed"]
        m = json.loads((out / ("slice_%03d.meta.json" % i)).read_text())
        wall += m.get("wall_s", 0.0)
        peak = max(peak, m.get("peak_gib", 0.0))
    need(tot["terminals"] == N, "the slices processed %d terminal sets, the plan has %d" % (tot["terminals"], N))
    need(all(k in tot and tot[k] == 0 for k in ("full_early", "full_case1", "full_case2", "full_case3")), "a slice reports a full hit")
    lines += [P["instance"], P["levels"], "TOTALS " + " ".join("%s=%d" % (k, tot[k]) for k in sorted(tot)),
              "terminal sets: %d of %d processed, in %d slices without gap or overlap, fingerprint %d in every slice" % (tot["terminals"], N, nsl, P["fingerprint"]),
              "solver program sha256 %s (the same for the plan and every slice)" % exe_sha,
              "wall time of the slices: %.0f s (%.1f min); largest peak memory: %.2f GiB" % (wall, wall / 60, peak),
              "MERGED RESULT: EXCLUDED"]
    tmp = out / "MERGED.tmp"
    wbytes(tmp, "\n".join(lines) + "\n")
    os.replace(tmp, merged)
    print("\n".join(lines))
    return 0


def main():
    try:
        return run(sys.argv[1:])
    except Stop as e:
        print("STOPPED WITHOUT A VERDICT: %s" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
