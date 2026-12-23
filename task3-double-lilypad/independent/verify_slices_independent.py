#!/usr/bin/env python3
"""Independent verifier of a sliced run folder (written without run_slices.py / make_result_report.py code).

usage: py -3.12 -B verify_slices_independent.py RUN_FOLDER [--expect-nh N] [--expect-targets t1,t2,...]
                                               [--exe-sha256 HEX] [--exe-path PATH]
Reads only the raw files (plan.json, plan.out.txt, slice_NNN.out.txt / .err.txt / .meta.json, optionally MERGED.txt
for comparison). Prints one line per check, a SUMS line, and a last line
  INDEPENDENT VERDICT: EXCLUDED_JUSTIFIED            (exit 0)
  INDEPENDENT VERDICT: NOT_JUSTIFIED (<reasons>)     (exit 1)
"""
import sys, os, re, json, hashlib, argparse

DEFAULT_EXE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "eden_record_bound_double_lilypad.exe")
KNOWN = ("INSTANCE", "LEVELS", "TERMINALS", "PHASE2", "DEPTHS", "TWOHELPER", "COUNTERS", "STATUS", "RESULT")
REQUIRED_ONCE = ("INSTANCE", "LEVELS", "TERMINALS", "PHASE2", "DEPTHS", "COUNTERS", "STATUS", "RESULT")
FULL_KEYS = ("full_early", "full_case1", "full_case2", "full_case3")
BAD_ARGS = ("--pilot", "--only-terminal", "--range", "--list-case", "--file", "--max-terminals")
U64 = re.compile(r"^(0|[1-9][0-9]*)$")

fails = []


def check(name, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + name + ((" : " + detail) if detail else ""))
    if not ok:
        fails.append(name)
    return ok


def read_text(path):
    with open(path, "rb") as f:
        raw = f.read()
    return raw.decode("utf-8", errors="strict")


def kv_pairs(text):
    """all key=value tokens (value without spaces); returns list (duplicates kept)"""
    return re.findall(r"(?<![\w])([A-Za-z_][A-Za-z0-9_]*)=(\S+)", text)


def kv_unique(text, what, slice_name):
    out = {}
    for k, v in kv_pairs(text):
        if k in out:
            check("%s %s no duplicate key" % (slice_name, what), False, "key %s twice" % k)
        out[k] = v
    return out


def as_int(s):
    if s is None or not U64.match(s):
        return None
    return int(s)


def norm_instance(line):
    line2, n = re.subn(r" threads=\d+(?= |$)", "", line)
    return line2, n


def parse_slice(path, name):
    """returns dict or None; registers failures"""
    try:
        text = read_text(path)
    except Exception as e:
        check(name + " readable", False, repr(e))
        return None
    lines = [l.rstrip("\r") for l in text.split("\n")]
    lines = [l for l in lines if l.strip() != ""]
    d = {"lines": lines}
    seen = {}
    bad = []
    for l in lines:
        tag = l.split(" ", 1)[0]
        if tag not in KNOWN:
            bad.append(l[:60])
        else:
            seen.setdefault(tag, []).append(l)
    ok = check(name + " only known line kinds (no WITNESS/PROGRAM/other)", not bad, "; ".join(bad[:3]))
    for tag in REQUIRED_ONCE:
        if not check("%s exactly one %s line" % (name, tag), len(seen.get(tag, [])) == 1,
                     "found %d" % len(seen.get(tag, []))):
            ok = False
    if len(seen.get("TWOHELPER", [])) > 1:
        ok = check(name + " at most one TWOHELPER line", False)
    if not ok:
        return None
    if not check(name + " RESULT is the last line", lines[-1].startswith("RESULT ")):
        return None
    for tag in KNOWN:
        if tag in seen:
            d[tag] = seen[tag][0]
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_folder")
    ap.add_argument("--expect-nh", type=int)
    ap.add_argument("--expect-targets")
    ap.add_argument("--exe-sha256")
    ap.add_argument("--exe-path", default=DEFAULT_EXE)
    a = ap.parse_args()
    R = os.path.abspath(a.run_folder)
    print("RUN FOLDER " + R)

    # ---------- plan.json
    N = n = FP = None
    try:
        plan = json.loads(read_text(os.path.join(R, "plan.json")))
        N, n, FP = plan.get("total"), plan.get("nslices"), plan.get("fingerprint")
        good = all(type(x) is int for x in (N, n, FP))
        check("plan.json readable with integer total/nslices/fingerprint", good, "total=%r nslices=%r fingerprint=%r" % (N, n, FP))
        if good:
            check("plan.json total > 0", N > 0)
            check("plan.json nslices >= 1", n >= 1)
            check("plan.json nslices <= total", n <= N)
        sa = plan.get("solver_args")
        check("plan.json solver_args is a list of strings", isinstance(sa, list) and all(isinstance(x, str) for x in sa))
        if isinstance(sa, list):
            badargs = [x for x in sa if x in BAD_ARGS]
            check("plan.json solver_args has no partial-processing option", not badargs, " ".join(badargs))
        if not good or N <= 0 or n < 1:
            N = None
    except Exception as e:
        check("plan.json readable", False, repr(e))
    if N is None:
        print("INDEPENDENT VERDICT: NOT_JUSTIFIED (%s)" % "; ".join(fails))
        return 1

    # ---------- which slice files exist
    present = set()
    strange = []
    for fn in os.listdir(R):
        m = re.match(r"^slice_(.*)\.(out\.txt|err\.txt|meta\.json)$", fn)
        if fn.startswith("slice_"):
            if not m or not re.match(r"^\d{3,}$", m.group(1)):
                strange.append(fn)
            else:
                present.add((int(m.group(1)), m.group(2), fn))
    check("no unexpected slice_* file names", not strange, " ".join(strange[:5]))
    idx = sorted({p[0] for p in present})
    check("slice indices are exactly 0..%d" % (n - 1), idx == list(range(n)), "found %s" % idx[:20])
    for i in range(n):
        for ext in ("out.txt", "err.txt", "meta.json"):
            fn = "slice_%03d.%s" % (i, ext)
            check("%s present" % fn, os.path.isfile(os.path.join(R, fn)))

    # ---------- plan.out.txt (reference for INSTANCE / LEVELS)
    ref_inst = ref_levels = None
    p = parse_slice(os.path.join(R, "plan.out.txt"), "plan.out.txt") if os.path.isfile(os.path.join(R, "plan.out.txt")) else None
    check("plan.out.txt present and well formed", p is not None)
    if p:
        t = kv_unique(p["TERMINALS"], "TERMINALS", "plan.out.txt")
        check("plan.out.txt TERMINALS total/fingerprint equal plan.json",
              as_int(t.get("total")) == N and as_int(t.get("fingerprint")) == FP,
              "total=%s fingerprint=%s" % (t.get("total"), t.get("fingerprint")))
        ref_inst, k = norm_instance(p["INSTANCE"])
        ref_levels = p["LEVELS"]

    # ---------- every slice
    sums = {}
    sum_processed = 0
    key_order = None
    covered_to = 0
    for i in range(n):
        nm = "slice_%03d" % i
        A, B = (i * N) // n, ((i + 1) * N) // n
        s = parse_slice(os.path.join(R, nm + ".out.txt"), nm) if os.path.isfile(os.path.join(R, nm + ".out.txt")) else None
        if s is None:
            check(nm + " output usable", False)
            continue
        # RESULT
        res = s["RESULT"]
        m = re.match(r"^RESULT (\S+) PARTIAL_NO_CLAIM range=(\d+)-(\d+) of=(\d+) processed=(\d+) full_hits=(\d+) fingerprint=(\d+)$", res)
        m_ex = re.match(r"^RESULT (\S+) EXCLUDED$", res)
        t = kv_unique(s["TERMINALS"], "TERMINALS", nm)
        tr = re.match(r"^(\d+)-(\d+)$", t.get("range", ""))
        t_total, t_proc, t_fp = as_int(t.get("total")), as_int(t.get("processed")), as_int(t.get("fingerprint"))
        rid = None
        if m:
            rid = m.group(1)
            rA, rB, rof, rproc, rfh, rfp = (int(m.group(j)) for j in range(2, 8))
            check(nm + " RESULT is PARTIAL_NO_CLAIM", True)
            check(nm + " RESULT full_hits=0", rfh == 0, "full_hits=%d" % rfh)
            check(nm + " RESULT range is %d-%d" % (A, B), (rA, rB) == (A, B), "range=%d-%d" % (rA, rB))
            check(nm + " RESULT of=N", rof == N, "of=%d N=%d" % (rof, N))
            check(nm + " RESULT processed = B-A = %d" % (B - A), rproc == B - A and rproc == rB - rA, "processed=%d" % rproc)
            check(nm + " RESULT fingerprint equals plan.json", rfp == FP, "fingerprint=%d" % rfp)
            check(nm + " TERMINALS agrees with RESULT (total, processed, range, fingerprint)",
                  tr is not None and t_total == rof and t_proc == rproc and (int(tr.group(1)), int(tr.group(2))) == (rA, rB) and t_fp == rfp,
                  "TERMINALS total=%s processed=%s range=%s fingerprint=%s" % (t.get("total"), t.get("processed"), t.get("range"), t.get("fingerprint")))
        elif m_ex and n == 1:
            rid = m_ex.group(1)
            check(nm + " RESULT is EXCLUDED (single slice covering everything)", True)
        else:
            check(nm + " RESULT is PARTIAL_NO_CLAIM (or EXCLUDED for a single complete slice)", False, res[:120])
        # TERMINALS against the plan regardless of RESULT
        check(nm + " TERMINALS total=N, processed=B-A, range=A-B, fingerprint=plan",
              tr is not None and t_total == N and t_proc == B - A and (int(tr.group(1)), int(tr.group(2))) == (A, B) and t_fp == FP,
              "total=%s processed=%s range=%s fingerprint=%s" % (t.get("total"), t.get("processed"), t.get("range"), t.get("fingerprint")))
        if t_proc is not None:
            sum_processed += t_proc
        if tr is not None and int(tr.group(1)) == covered_to and int(tr.group(2)) >= covered_to:
            covered_to = int(tr.group(2))
        # STATUS
        st = re.match(r"^STATUS (\S+) (\S+)( |$)", s["STATUS"])
        want = "PARTIAL_NO_CLAIM" if m else "EXCLUDED"
        check(nm + " STATUS is " + want, bool(st) and st.group(2) == want and st.group(1) == rid, s["STATUS"][:80])
        # INSTANCE / LEVELS
        inst, k = norm_instance(s["INSTANCE"])
        check(nm + " INSTANCE has exactly one threads= field", k == 1)
        check(nm + " INSTANCE identical to plan.out.txt (apart from threads=)", ref_inst is not None and inst == ref_inst,
              "" if inst == ref_inst else inst[:200])
        check(nm + " LEVELS identical to plan.out.txt", ref_levels is not None and s["LEVELS"] == ref_levels)
        im = re.match(r"^INSTANCE (\S+) ", s["INSTANCE"])
        check(nm + " instance id the same in INSTANCE/STATUS/RESULT", bool(im) and im.group(1) == rid)
        lv = re.match(r"^LEVELS states: ([\d ]+) \|", s["LEVELS"])
        check(nm + " LEVELS last 'states' number equals N", bool(lv) and int(lv.group(1).split()[-1]) == N)
        ik = kv_unique(re.sub(r"\[[^\]]*\]", "[]", s["INSTANCE"]), "INSTANCE", nm)
        nh = re.search(r" NH=(\d+) ", s["INSTANCE"])
        if a.expect_nh is not None:
            check(nm + " INSTANCE NH=%d as expected" % a.expect_nh, bool(nh) and int(nh.group(1)) == a.expect_nh)
        if a.expect_targets is not None:
            tm = re.search(r" targets=\[([\d ]*)\] ", s["INSTANCE"])
            try:
                want_t = [int(x) for x in a.expect_targets.replace(" ", "").split(",") if x != ""]
            except ValueError:
                want_t = None
            check(nm + " INSTANCE targets as expected", bool(tm) and want_t is not None and [int(x) for x in tm.group(1).split()] == want_t,
                  tm.group(1) if tm else "no targets field")
        th = ik.get("two_helper")
        check(nm + " TWOHELPER line present exactly when two_helper=1", ("TWOHELPER" in s) == (th == "1"))
        # PHASE2
        ph = re.sub(r"\(.*\)\s*$", "", s["PHASE2"])
        pk = kv_unique(ph, "PHASE2", nm)
        check(nm + " PHASE2 full_hits=0", pk.get("full_hits") == "0", "full_hits=%s" % pk.get("full_hits"))
        pm = re.search(r"\(early (\d+), case1 (\d+), case2 (\d+), case3 (\d+)\)\s*$", s["PHASE2"])
        check(nm + " PHASE2 (early, case1, case2, case3) all 0", bool(pm) and all(int(x) == 0 for x in pm.groups()))
        # COUNTERS
        ck = kv_unique(s["COUNTERS"], "COUNTERS", nm)
        cints = {k2: as_int(v) for k2, v in ck.items()}
        check(nm + " COUNTERS all values are integers", all(v is not None for v in cints.values()) and len(cints) > 0)
        check(nm + " COUNTERS four full_* counters are 0", all(cints.get(k2) == 0 for k2 in FULL_KEYS),
              " ".join("%s=%s" % (k2, ck.get(k2)) for k2 in FULL_KEYS))
        hitk = [k2 for k2 in cints if k2.startswith("hits_path")]
        check(nm + " COUNTERS hits_path* are 0", all(cints[k2] == 0 for k2 in hitk), " ".join("%s=%s" % (k2, ck[k2]) for k2 in hitk if cints[k2]))
        # cross-consistency of COUNTERS with PHASE2 / DEPTHS / TWOHELPER (same key -> same value)
        mism = []
        for tag in ("PHASE2", "DEPTHS", "TWOHELPER"):
            if tag in s:
                src = ph if tag == "PHASE2" else s[tag]
                for k2, v in kv_pairs(src):
                    if k2 in ck and ck[k2] != v:
                        mism.append("%s.%s=%s vs COUNTERS %s" % (tag, k2, v, ck[k2]))
        check(nm + " COUNTERS agree with PHASE2/DEPTHS/TWOHELPER on shared keys", not mism, "; ".join(mism[:3]))
        keys = list(ck.keys())
        if key_order is None:
            key_order = keys
        check(nm + " COUNTERS has the same keys as slice_000", keys == key_order)
        for k2, v in cints.items():
            if v is not None:
                sums[k2] = sums.get(k2, 0) + v
        if th == "1" and "collapsed" in cints and "not_collapsed" in cints and t_proc is not None:
            print("INFO %s collapsed+not_collapsed=%s processed=%s%s" % (nm, (cints["collapsed"] or 0) + (cints["not_collapsed"] or 0), t_proc,
                  "" if (cints["collapsed"] or 0) + (cints["not_collapsed"] or 0) == t_proc else "  (DIFFERENT)"))
        # err file
        ep = os.path.join(R, nm + ".err.txt")
        if os.path.isfile(ep):
            try:
                el = read_text(ep).replace("\r", "").split("\n")
                badl = [l for l in el if l.lstrip().startswith("FAIL") or l.lstrip().startswith("STOP")]
                check(nm + ".err.txt has no FAIL/STOP line", not badl, "; ".join(x[:80] for x in badl[:2]))
            except Exception as e:
                check(nm + ".err.txt readable", False, repr(e))
        # meta
        mp = os.path.join(R, nm + ".meta.json")
        if os.path.isfile(mp):
            try:
                meta = json.loads(read_text(mp))
                check(nm + ".meta.json rc is 0", type(meta.get("rc")) is int and meta["rc"] == 0, "rc=%r" % meta.get("rc"))
            except Exception as e:
                check(nm + ".meta.json readable", False, repr(e))

    check("ranges chain from 0 to N without gap or overlap", covered_to == N, "chain reached %d of %d" % (covered_to, N))
    check("summed processed equals N", sum_processed == N, "sum=%d N=%d" % (sum_processed, N))
    pe = os.path.join(R, "plan.err.txt")
    if os.path.isfile(pe):
        el = read_text(pe).replace("\r", "").split("\n")
        badl = [l for l in el if l.lstrip().startswith("FAIL") or l.lstrip().startswith("STOP")]
        check("plan.err.txt has no FAIL/STOP line", not badl)

    # ---------- MERGED.txt (comparison only: it is the file the claim is quoted from)
    mp = os.path.join(R, "MERGED.txt")
    if os.path.isfile(mp):
        ml = [l for l in read_text(mp).replace("\r", "").split("\n") if l.strip()]
        check("MERGED.txt last line is 'MERGED RESULT: EXCLUDED'", bool(ml) and ml[-1] == "MERGED RESULT: EXCLUDED", ml[-1][:80] if ml else "empty")
        tl = [l for l in ml if l.startswith("TOTALS ")]
        if len(tl) == 1:
            tk = dict(kv_pairs(tl[0]))
            diff = [k2 for k2 in tk if k2 != "terminals" and str(sums.get(k2)) != tk[k2]]
            diff += [k2 for k2 in sums if k2 not in tk]
            if "terminals" in tk and tk["terminals"] != str(sum_processed):
                diff.append("terminals")
            check("MERGED.txt TOTALS equal my own sums", not diff, " ".join(diff[:6]))
        else:
            check("MERGED.txt has exactly one TOTALS line", False)
    else:
        print("INFO no MERGED.txt in the folder (nothing claims EXCLUDED here)")

    # ---------- exe hash
    if a.exe_sha256 is not None:
        try:
            h = hashlib.sha256()
            with open(a.exe_path, "rb") as f:
                for blk in iter(lambda: f.read(1 << 20), b""):
                    h.update(blk)
            got = h.hexdigest()
            check("solver exe sha256 equals --exe-sha256", got == a.exe_sha256.strip().lower(), "exe is " + got)
        except Exception as e:
            check("solver exe readable", False, repr(e))

    print("SUMS " + " ".join("%s=%d" % (k2, sums[k2]) for k2 in (key_order or sorted(sums)) if k2 in sums))
    print("SUM_PROCESSED %d of N=%d in %d slices, fingerprint %d" % (sum_processed, N, n, FP))
    if fails:
        uniq = []
        for f in fails:
            if f not in uniq:
                uniq.append(f)
        more = "" if len(uniq) <= 6 else " (+%d more)" % (len(uniq) - 6)
        print("INDEPENDENT VERDICT: NOT_JUSTIFIED (%s%s)" % ("; ".join(uniq[:6]), more))
        return 1
    print("INDEPENDENT VERDICT: EXCLUDED_JUSTIFIED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
