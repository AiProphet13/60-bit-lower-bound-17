#!/bin/sh
# run_all_final.sh - everything for Task 1 on ONE build, in this order (about 11 minutes on 8 cores):
#   build, hashes; regressions against the pack's 13- and 14-instruction logs; the real 15-instruction run (strong prune);
#   the same real run with the weak (pack-style) prune; planted controls + mutants; three differential batches against the
#   independent oracle; the real run with NO growth prune at all.
# The outputs of the first complete run (source before the three review guards were added) are kept in
# final-run1-before-review-guards/.
T1="$(cd "$(dirname "$0")" && pwd)"
F="$T1/final"
EXE="$T1/eden_record_bound15_lilypad.exe"
if [ -d "$F" ] && [ ! -d "$T1/final-run1-before-review-guards" ]; then mv "$F" "$T1/final-run1-before-review-guards"; fi
mkdir -p "$F"
{
date +"start %Y-%m-%d %H:%M:%S"
g++ -O3 -std=c++17 -static -pthread -o "$EXE" "$T1/eden_record_bound15_lilypad.cpp" 2> "$F/build.err.txt"; echo "build rc=$?"
( cd "$T1" && sha256sum eden_record_bound15_lilypad.cpp eden_record_bound15_lilypad.exe )
g++ --version | head -1
} > "$F/00-build.txt" 2>&1
"$EXE" --nh 6 --prune weak --dd 5 --no-bound-filter > "$F/01-regression-13.out.txt" 2> "$F/01-regression-13.err.txt"
"$EXE" --nh 7 --prune weak --dd 6 --no-bound-filter > "$F/02-regression-14.out.txt" 2> "$F/02-regression-14.err.txt"
"$EXE" --require-strong > "$F/03-REAL-15-strong.out.txt" 2> "$F/03-REAL-15-strong.err.txt"; echo "rc=$?" >> "$F/03-REAL-15-strong.err.txt"
"$EXE" --prune weak > "$F/04-REAL-15-weak.out.txt" 2> "$F/04-REAL-15-weak.err.txt"; echo "rc=$?" >> "$F/04-REAL-15-weak.err.txt"
py -3.12 -B "$T1/controls/make_planted.py" > "$F/05-make-planted.txt" 2>&1
sh "$T1/controls/run_controls.sh"
py -3.12 -B "$T1/controls/check_controls.py" "$T1/controls/planted_all.out.txt" "$T1/controls/mutants.out.txt" "$T1/controls/planted_first.out.txt" > "$F/06-CONTROLS-RESULT.txt" 2>&1
py -3.12 -B "$T1/difftest/difftest.py" 6000 20261223 AABBCDEEET run1 > "$F/07-DIFFTEST-run1.txt" 2>&1
py -3.12 -B "$T1/difftest/difftest.py" 8000 4242 EFFFFF run2-tall > "$F/08-DIFFTEST-run2-tall.txt" 2>&1
py -3.12 -B "$T1/difftest/difftest.py" 6000 31337 QQQGGGSS run3-forms > "$F/10-DIFFTEST-run3-forms.txt" 2>&1
"$EXE" --prune none > "$F/09-REAL-15-noprune.out.txt" 2> "$F/09-REAL-15-noprune.err.txt"; echo "rc=$?" >> "$F/09-REAL-15-noprune.err.txt"
date +"end %Y-%m-%d %H:%M:%S" >> "$F/00-build.txt"
echo ALL-DONE > "$F/99-done.txt"
