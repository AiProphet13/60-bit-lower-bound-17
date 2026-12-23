import sys, os, re, shutil, subprocess, json

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1]            # example run folder (read-only)
ALT = sys.argv[2]            # fresh nh6 run folder (other settings) in scratch
V = os.path.join(HERE, "verify_slices_independent.py")
T = os.path.join(HERE, "teeth")
if os.path.isdir(T):
    shutil.rmtree(T)
os.makedirs(T)


def rd(p):
    with open(p, "rb") as f:
        return f.read().decode("utf-8")


def wr(p, s):
    with open(p, "wb") as f:
        f.write(s.encode("utf-8"))


def sub(folder, fn, pat, rep, count=1):
    p = os.path.join(folder, fn)
    s = rd(p)
    s2, k = re.subn(pat, rep, s, count=count, flags=re.M)
    assert k >= 1, (fn, pat)
    assert s2 != s, (fn, pat)
    wr(p, s2)


def d_remove(f): os.remove(os.path.join(f, "slice_002.out.txt"))
def d_remove_all3(f):
    for e in ("out.txt", "err.txt", "meta.json"): os.remove(os.path.join(f, "slice_004." + e))
def d_swap(f):
    a, b = os.path.join(f, "slice_001.out.txt"), os.path.join(f, "slice_003.out.txt")
    x, y = rd(a), rd(b); wr(a, y); wr(b, x)
def d_proc(f): sub(f, "slice_001.out.txt", r"^(RESULT .* processed=)834343", r"\g<1>834342")
def d_fh(f): sub(f, "slice_002.out.txt", r"^(RESULT .* )full_hits=0", r"\1full_hits=1")
def d_fp(f): sub(f, "slice_003.out.txt", r"fingerprint=12901629084766335513", "fingerprint=12901629084766335514", count=0)
def d_fp_result_only(f): sub(f, "slice_003.out.txt", r"^(RESULT .*)fingerprint=12901629084766335513", r"\1fingerprint=12901629084766335514")
def d_settings_other_run(f): shutil.copyfile(os.path.join(ALT, "slice_001.out.txt"), os.path.join(f, "slice_001.out.txt"))
def d_inst_bf(f): sub(f, "slice_002.out.txt", r"bound_filter=1", "bound_filter=0")
def d_inst_prune(f): sub(f, "slice_002.out.txt", r"prune=nonsquare", "prune=strong")
def d_levels(f): sub(f, "slice_004.out.txt", r"^(LEVELS states: 1 8 70 845 14097 )297358", r"\g<1>297357")
def d_range_gap(f): sub(f, "slice_002.out.txt", r"range=1668686-2503029", "range=1668687-2503029", count=0)
def d_range_overlap(f): sub(f, "slice_002.out.txt", r"range=1668686-2503029", "range=1668685-2503029", count=0)
def d_of(f): sub(f, "slice_000.out.txt", r"^(RESULT .* )of=4171716", r"\1of=4171715")
def d_plan_total(f): sub(f, "plan.json", r'"total": 4171716', '"total": 4171717')
def d_plan_nslices(f): sub(f, "plan.json", r'"nslices": 5', '"nslices": 4')
def d_hit(f):
    sub(f, "slice_003.out.txt", r"^RESULT (\S+) PARTIAL_NO_CLAIM .*$", r"RESULT \1 HIT helpers=8")
def d_hit_status(f):
    sub(f, "slice_003.out.txt", r"^STATUS (\S+) PARTIAL_NO_CLAIM", r"STATUS \1 HIT")
def d_trunc(f):
    p = os.path.join(f, "slice_004.out.txt"); s = rd(p); i = s.index("RESULT "); wr(p, s[:i])
def d_trunc_mid(f):
    p = os.path.join(f, "slice_004.out.txt"); s = rd(p); i = s.index("COUNTERS "); wr(p, s[:i + 40])
def d_term(f): sub(f, "slice_001.out.txt", r"^(TERMINALS total=4171716 processed=)834343", r"\g<1>834000")
def d_meta(f): sub(f, "slice_002.meta.json", r'"rc": 0', '"rc": 1')
def d_fail(f):
    p = os.path.join(f, "slice_003.err.txt"); wr(p, rd(p) + "FAIL ok (line 123)\r\n")
def d_stop(f):
    p = os.path.join(f, "slice_000.err.txt"); wr(p, rd(p) + "STOP: level 6 holds more than 40000000 sets (--max-states).\r\n")
def d_witness(f): sub(f, "slice_001.out.txt", r"^(STATUS )", r"WITNESS case=2 helpers=8 : 1 2 3\r\n\1")
def d_phase2(f): sub(f, "slice_001.out.txt", r"^(PHASE2 .* )full_hits=0 \(early 0, case1 0", r"\1full_hits=1 (early 0, case1 1")
def d_counter(f): sub(f, "slice_001.out.txt", r"^(COUNTERS .* )full_case2=0", r"\1full_case2=1")
def d_pilot(f): sub(f, "plan.json", r'"--two-helper"', '"--two-helper", "--pilot", "50"')
def d_nh(f): sub(f, "slice_00[0-4].out.txt".replace("[0-4]", "0"), r" NH=8 ", " NH=7 ")
def d_dup(f): shutil.copyfile(os.path.join(f, "slice_001.out.txt"), os.path.join(f, "slice_002.out.txt"))
def d_extra(f): shutil.copyfile(os.path.join(f, "slice_004.out.txt"), os.path.join(f, "slice_005.out.txt"))
def d_merged(f): sub(f, "MERGED.txt", r"^MERGED RESULT: EXCLUDED", "MERGED RESULT: INCOMPLETE 1 slice missing")
def d_counter_sum(f): sub(f, "slice_000.out.txt", r"^(COUNTERS .* candidates=)576", r"\g<1>577")

CASES = [
    ("00 untouched copy", None),
    ("01 slice out file removed", d_remove),
    ("02 last slice removed (all 3 files)", d_remove_all3),
    ("03 two slices swapped", d_swap),
    ("04 processed -1 in one RESULT", d_proc),
    ("05 full_hits=1 in one RESULT", d_fh),
    ("06 other fingerprint in one slice (TERMINALS+RESULT)", d_fp),
    ("07 other fingerprint in RESULT only", d_fp_result_only),
    ("08 slice from a run with other settings (nh6 run)", d_settings_other_run),
    ("09 INSTANCE bound_filter=0 in one slice", d_inst_bf),
    ("10 INSTANCE prune=strong in one slice", d_inst_prune),
    ("11 LEVELS number changed in one slice", d_levels),
    ("12 range start +1 (gap)", d_range_gap),
    ("13 range start -1 (overlap)", d_range_overlap),
    ("14 of= changed in one RESULT", d_of),
    ("15 plan.json total changed", d_plan_total),
    ("16 plan.json nslices 5 -> 4", d_plan_nslices),
    ("17 RESULT ... HIT slice", d_hit),
    ("18 STATUS HIT, RESULT untouched", d_hit_status),
    ("19 truncated slice (no RESULT line)", d_trunc),
    ("20 truncated slice (mid COUNTERS)", d_trunc_mid),
    ("21 TERMINALS disagrees with RESULT", d_term),
    ("22 meta.json rc 1", d_meta),
    ("23 FAIL line in err file", d_fail),
    ("24 STOP line in err file", d_stop),
    ("25 WITNESS line inserted", d_witness),
    ("26 PHASE2 full_hits=1", d_phase2),
    ("27 COUNTERS full_case2=1", d_counter),
    ("28 plan.json solver_args with --pilot", d_pilot),
    ("29 slice_002 is a copy of slice_001", d_dup),
    ("30 extra slice_005.out.txt", d_extra),
    ("31 MERGED.txt says INCOMPLETE", d_merged),
    ("32 one counter +1 (MERGED TOTALS no longer match)", d_counter_sum),
]
rows = []
allok = True
for name, fn in CASES:
    f = os.path.join(T, name.split(" ")[0])
    shutil.copytree(SRC, f)
    if fn:
        fn(f)
    r = subprocess.run([sys.executable, "-B", V, f], capture_output=True, text=True)
    last = r.stdout.strip().split("\n")[-1]
    verdict = "EXCLUDED_JUSTIFIED" if last == "INDEPENDENT VERDICT: EXCLUDED_JUSTIFIED" else ("NOT_JUSTIFIED" if last.startswith("INDEPENDENT VERDICT: NOT_JUSTIFIED") else "??? " + last + r.stderr[-300:])
    want = "EXCLUDED_JUSTIFIED" if fn is None else "NOT_JUSTIFIED"
    good = verdict == want and r.returncode == (0 if fn is None else 1)
    allok &= good
    nfail = sum(1 for l in r.stdout.split("\n") if l.startswith("FAIL "))
    first = next((l for l in r.stdout.split("\n") if l.startswith("FAIL ")), "")
    print("%s | %s | rc=%d | fails=%d | %s | %s" % (name, verdict, r.returncode, nfail, "as expected" if good else "WRONG", first[:110]))
print("TEETH ALL AS EXPECTED" if allok else "TEETH PROBLEM")
