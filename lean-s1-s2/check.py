"""One command that checks everything in this folder:  python check.py

1. the Lean file is byte for byte the one whose statements were compared with the text, and it holds
   no text string and none of the listed words that could hide a gap (sorry, axiom, macro_rules, ...);
2. Lean accepts every theorem, and the final theorems rest only on Lean's three standard axioms;
3. two controls: a planted false statement must be refused, and a planted gap (sorry) must show up;
4. a second kernel (con-ron, in the bin folder of the same Lean toolchain) checks the final theorems
   and everything they use, and refuses them when one number is changed; skipped if it is not there;
5. on 60 small cases the Lean versions of close, next and "reachable with at most r helpers" give
   the same answers as the Python version in text_model.py, which was written from the text;
6. on 6,000 random small cases that meet all conditions of S2, the paths of S2 find a completion
   exactly when plain search finds one (Python against Python, one target per group: a test of the
   rule in the text, not of the Lean definitions of the paths).

What it cannot check: that the statements in the Lean file say what the text says. That is a matter
of reading; STATEMENTS-VS-TEXT.md is the help for it. The hash only makes sure that a changed
statement does not go unnoticed.

Needs Python 3.8 or newer and Lean 4 (toolchain in the file lean-toolchain).  The program looks for
Lean in the option --lean, in the PATH and in the folder .elan of the home folder.  It writes nothing
into this folder unless you give --save (then the result goes to CHECK-RESULT.txt).
"""
import argparse
import hashlib
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import text_model as text  # noqa: E402

LEAN_FILE = HERE / "DoubleLilyPad.lean"
LEAN_SHA256 = "7574cf5641f528eaf25cd7ba66da35c04df5a7cd742be39fe8e741b55ccc475d"
STANDARD = {"propext", "Classical.choice", "Quot.sound"}
FINAL = ["S1_weak", "S1_strong", "S2_only_if", "S2_if", "S2", "S2_program", "completion_iff_reach",
         "last_helper_exact", "reach_of_program", "reach_of_program_closed", "target_count",
         "prog_of_machine", "bound_17_from_search", "S1_60", "thresholds_60", "mem_closeL",
         "mem_nextL", "reachB_iff", "S2_example_yes", "S2_example_no", "S1_example_sharp",
         "S1_needs_C4"]
FORBIDDEN = ["sorry", "admit", "axiom", "native_decide", "unsafe", "implemented_by", "extern",
             "csimp", "opaque", "macro", "elab", "syntax", "set_option", "import", "partial",
             "run_cmd", "initialize", "reduceBool", "ofReduceBool", "debug", "macro_rules",
             "elab_rules", "notation", "infix", "infixl", "infixr", "prefix", "postfix", "guard_msgs",
             "attribute", "run_tac", "run_meta", "builtin_initialize"]
FORBIDDEN_MARKS = ["#eval", "#exit", "#print", "#check", "#reduce", '"']      # commands and text strings
S2_CASES = 6000
NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def find_lean(given):
    names = [given] if given else []
    names += [shutil.which("lean"), str(Path.home() / ".elan" / "bin" / "lean.exe"),
              str(Path.home() / ".elan" / "bin" / "lean")]
    for n in names:
        if n and Path(n).is_file():
            return n
    sys.exit("FAIL: Lean was not found (use --lean PATH)")


def strip_comments(s):
    out, i, depth = [], 0, 0
    while i < len(s):
        if s.startswith("/-", i):
            depth += 1
            i += 2
        elif depth and s.startswith("-/", i):
            depth -= 1
            i += 2
        elif depth:
            i += 1
        elif s.startswith("--", i):
            j = s.find("\n", i)
            i = len(s) if j < 0 else j
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def run(args, env=None, out=None):
    """run a program without a window, from this folder (so that lean-toolchain picks the version)"""
    p = subprocess.run([str(a) for a in args], cwd=HERE, stdin=subprocess.DEVNULL, stdout=out or subprocess.PIPE,
                       stderr=subprocess.PIPE if out else subprocess.STDOUT, timeout=600, env=env,
                       creationflags=NO_WINDOW)
    return p.returncode, ((p.stderr if out else p.stdout) or b"").decode("utf-8", "replace")


def run_lean(lean, source, folder, name):
    f = Path(folder) / name
    f.write_bytes(source.encode("utf-8"))
    return run([lean, f])


def second_kernel(lean, folder):
    """None if the tools are not there, else (exit code, output, exit code with one number changed, output)"""
    rc, prefix = run([lean, "--print-prefix"])
    bin_dir = str(Path(prefix.strip()) / "bin") if rc == 0 else ""
    export, kernel = shutil.which("leanexport", path=bin_dir), shutil.which("con-ron", path=bin_dir)
    if not export or not kernel:
        return None
    folder = Path(folder) / "second"
    folder.mkdir()
    shutil.copyfile(LEAN_FILE, folder / "DoubleLilyPad.lean")
    rc, out = run([lean, "-R", folder, "-o", folder / "DoubleLilyPad.olean", folder / "DoubleLilyPad.lean"])
    if rc:
        return rc, out, 0, ""
    good, bad = folder / "good.ndjson", folder / "bad.ndjson"
    with open(good, "wb") as f:
        rc, err = run([export, "DoubleLilyPad", "--"] + ["DoubleLilyPad." + n for n in FINAL],
                      env=dict(os.environ, LEAN_PATH=str(folder)), out=f)
    if rc:
        return rc, err, 0, ""
    data = good.read_bytes()
    if data.count(b'"660562"') != 1:
        return 99, "the number 660562 does not stand exactly once in the export", 0, ""
    bad.write_bytes(data.replace(b'"660562"', b'"660563"'))
    return run([kernel, good]) + run([kernel, bad])


def axioms_of(output):
    out = {}
    for m in re.finditer(r"'DoubleLilyPad\.(\w+)' (does not depend on any axioms|depends on axioms: \[(.*?)\])",
                         output, re.S):
        out[m.group(1)] = set(re.findall(r"[\w.]+", m.group(3) or ""))
    return out


def small_cases(n):
    rng = random.Random(20261224)
    cases = []
    while len(cases) < n:
        lim = rng.choice([12, 30, 64, 100, 250])
        K = sorted(rng.sample(range(1, 13), rng.randint(1, 4)))
        near = sorted(text.one_step(lim, K) | text.one_step(lim, set(K) | text.one_step(lim, K)))
        pool = [v for v in near if v not in K] or [lim]
        T = sorted(set(rng.choice(pool) if rng.random() < 0.8 else rng.randint(1, lim)
                       for _ in range(rng.randint(1, 4))) - set(K))
        if T:
            cases.append((lim, T, K, len(cases) % 3))
    return cases


def s2_cases(count):
    """random cases with all conditions of S2: paths of the text against plain search"""
    rng = random.Random(1217)
    n, yes, bad = 0, 0, []
    while n < count:
        lim = rng.choice([60, 100, 200])
        K = sorted(rng.sample(range(2, 12), rng.choice([2, 2, 3])))
        h1 = rng.choice(sorted(text.nxt(lim, [], K)))
        h2 = rng.choice(sorted(text.nxt(lim, [], K + [h1])))
        pool = sorted(text.one_step(lim, K + [h1, h2]) - set(K) - {h1, h2})
        if len(pool) < 3:
            continue
        T = sorted(rng.sample(pool, 3))
        if rng.random() < 0.5:                           # move one target, so that many cases fail
            T = sorted(set(T[:2]) | {rng.randint(2, lim)})
        if len(T) < 3 or set(T) & set(K):
            continue
        groups = [[t] for t in T]
        if not all(text.forcing(lim, T, K, g) for g in groups):
            continue
        n += 1
        want = text.reach(lim, T, 2, K)
        yes += want
        if want != any(text.paths(lim, T, K, groups)):
            bad.append((lim, T, K))
    return n, yes, bad


def main():
    ap = argparse.ArgumentParser(description="Checks the Lean proofs of this folder.")
    ap.add_argument("--lean", default="", help="path of the lean program")
    ap.add_argument("--save", action="store_true", help="also write the result to CHECK-RESULT.txt")
    opt = ap.parse_args()
    lean = find_lean(opt.lean)
    lines, ok = [], True

    def say(good, words):
        nonlocal ok
        ok = ok and good
        lines.append(("PASS  " if good else "FAIL  ") + words)
        print(lines[-1], flush=True)

    raw = LEAN_FILE.read_bytes()
    src = raw.decode("utf-8")
    sha = hashlib.sha256(raw).hexdigest()
    say(sha == LEAN_SHA256, "DoubleLilyPad.lean is the file whose statements were compared with the text (sha256 %s...)" % sha[:16])
    code = strip_comments(src)
    hits = [w for w in FORBIDDEN if re.search(r"(?<!\w)" + w + r"(?!\w)", code)] + [m for m in FORBIDDEN_MARKS if m in code]
    say(not hits, "no text string and none of the listed words that could hide a gap in the Lean file" + (": FOUND " + ", ".join(hits) if hits else ""))

    cases = small_cases(60)
    ev = ["", "namespace DoubleLilyPad",
          "def showCase (i lim : Nat) (T K : List Nat) (r : Nat) : IO Unit :=",
          "  IO.println s!\"CASE {i} | {closeL lim T K} | {nextL lim T K} | {reachB lim T r K}\""]
    ev += ["#eval showCase %d %d %s %s %d" % (i, lim, T, K, r) for i, (lim, T, K, r) in enumerate(cases)]
    ax = ["#print axioms " + n for n in FINAL]
    end = ["end DoubleLilyPad", ""]
    good = src + "\n".join(ev + ax + end)
    false1 = src + "\n".join(["", "namespace DoubleLilyPad",
                              "theorem planted_false (M : Nat) (h : 2 ≤ M) : M * M ≤ 2 * M := by omega"] + end)
    false2 = src + "\n".join(["", "namespace DoubleLilyPad",
                              "theorem planted_gap : (2 : Nat) + 2 = 5 := by sorry", "#print axioms planted_gap"] + end)
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(3) as pool:
        jobs = [pool.submit(run_lean, lean, s, tmp, n) for s, n in
                [(good, "all.lean"), (false1, "false1.lean"), (false2, "false2.lean")]]
        kernel = pool.submit(second_kernel, lean, tmp)
        s2 = s2_cases(S2_CASES)
        (rc, out), (rc1, out1), (rc2, out2) = [j.result() for j in jobs]
        kernel = kernel.result()

    say(rc == 0 and "error" not in out and "warning" not in out, "Lean accepts the whole file (exit code %d, no error, no warning)" % rc)
    if rc:
        print(out[:3000])
    axs = axioms_of(out)
    missing = [n for n in FINAL if n not in axs]
    extra = {n: sorted(a - STANDARD) for n, a in axs.items() if a - STANDARD}
    say(not missing and not extra, "%d final theorems, all of them rest on nothing beyond %s%s" % (
        len(axs), ", ".join(sorted(STANDARD)), "" if not (missing or extra) else ": PROBLEM %s %s" % (missing, extra)))
    for n in FINAL:
        lines.append("        %-22s %s" % (n, ", ".join(sorted(axs.get(n, {"?"}))) or "no axioms"))
    first = next((ln for ln in out1.splitlines() if "error" in ln), "")
    say(rc1 != 0 and out1.count("error") == 1 and "omega" in first, "control: a planted false statement is refused (exit code %d)" % rc1)
    a2 = axioms_of(out2).get("planted_gap", set())
    say("sorryAx" in a2 and bool(a2 - STANDARD), "control: a planted gap shows up in the list of axioms (%s)" % ", ".join(sorted(a2)))

    if kernel is None:
        lines.append("SKIP  second kernel: leanexport and con-ron are not beside this Lean")
        print(lines[-1], flush=True)
    else:
        k0, t0, k1, t1 = kernel
        m = re.search(r"accepted (\d+) declarations", t0)
        say(k0 == 0 and bool(m), "second kernel (con-ron): the final theorems and all they use are accepted (%s declarations)" % (
            m.group(1) if m else "PROBLEM " + t0[-300:]))
        say(k1 != 0 and "rejected" in t1 and "cTop_60" in t1, "control: with 660562 changed to 660563 the second kernel refuses (exit code %d)" % k1)

    got = {}
    for m in re.finditer(r"CASE (\d+) \| \[(.*?)\] \| \[(.*?)\] \| (true|false)", out, re.S):
        nums = [set(map(int, re.findall(r"\d+", m.group(k)))) for k in (2, 3)]
        got[int(m.group(1))] = (nums[0], nums[1], m.group(4) == "true")
    differ = []
    reached = 0
    for i, (lim, T, K, r) in enumerate(cases):
        want = (set(text.close(lim, T, K)), text.nxt(lim, T, K), text.reach(lim, T, r, K))
        reached += want[2]
        if got.get(i) != want:
            differ.append(i)
    say(len(got) == len(cases) and not differ,
        "%d small cases: close, next and reachable are the same in Lean and in Python (%d reachable, %d not)%s" % (
            len(cases), reached, len(cases) - reached, "" if not differ else ": DIFFERENT %s" % differ))
    n, yes, bad = s2
    say(n == S2_CASES and 0 < yes < n and not bad,
        "%d random cases with all conditions of S2: the paths and plain search agree (%d with a completion, %d without)%s" % (
            n, yes, n - yes, "" if not bad else ": DIFFERENT %s" % bad[:3]))

    lines.append("RESULT: " + ("PASS" if ok else "FAIL") + (" (second kernel skipped)" if ok and kernel is None else ""))
    print(lines[-1])
    if opt.save:
        (HERE / "CHECK-RESULT.txt").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
