#!/bin/sh
# run_prep_final.sh PART - every check of the v3 solver on ONE build. It never runs the real 16-instruction problem
# (only the 1% pilots and single stored sets of planted 16-instruction problems touch 9 helpers).
#   PART 1 (about 30 minutes on 6 threads): the pack's 13- and 14-instruction counts, the 15-instruction problem in seven
#          configurations, the exact streaming cross-checks, a sliced run, the planted controls
#   PART 2 (about 30 minutes on 2 to 3 threads): the differential tests against the independent oracle and the extra mutants
D="$(cd "$(dirname "$0")" && pwd)"
E="$D/eden_record_bound_double_lilypad.exe"
F="$D/prep/final"
S="$2"                                   # scratch folder for the bulky differential-test files
mkdir -p "$F"
run() { n="$1"; shift; "$E" "$@" --threads 6 > "$F/$n.out.txt" 2> "$F/$n.err.txt"; echo "$n rc=$?" >> "$F/00-time-part1.txt"; }
if [ "$1" = "1" ]; then
  date +"start %H:%M:%S" > "$F/00-time-part1.txt"
  ( g++ --version | head -1; cd "$D" && sha256sum eden_record_bound_double_lilypad.cpp eden_record_bound_double_lilypad.exe ) > "$F/00-build.txt" 2>&1
  run 01-regression-13 --nh 6 --prune weak --dd 5 --no-bound-filter
  run 02-regression-14 --nh 7 --prune weak --dd 6 --no-bound-filter
  run 03-nh8-strong --prune strong --require-strong
  run 03b-nh8-weak --prune weak
  run 03c-nh8-none --prune none
  run 04-nh8-nonsquare --prune nonsquare --require-strong
  run 05-nh8-nonsquare-two --prune nonsquare --require-strong --two-helper
  run 06-nh8-strong-two --prune strong --require-strong --two-helper
  run 07-nh8-none-two --prune none --two-helper
  sh "$D/prep_crosscheck.sh" > "$F/08-crosscheck.txt" 2>&1
  echo "crosscheck rc=$?" >> "$F/00-time-part1.txt"
  py -3.12 -B "$D/run_slices.py" "$F/09-slices-nh8" 5 -- --prune nonsquare --require-strong --two-helper --threads 6 > "$F/09-slices-nh8.txt" 2>&1
  echo "slices rc=$?" >> "$F/00-time-part1.txt"
  py -3.12 -B "$D/test_run_slices.py" "$S/driver-selftest" > "$F/17-DRIVER-SELFTEST.txt" 2>&1
  echo "driver selftest rc=$?" >> "$F/00-time-part1.txt"
  py -3.12 -B "$D/independent/verify_slices_independent.py" "$F/09-slices-nh8" --expect-nh 8 > "$F/18-INDEPENDENT-VERIFIER-nh8.txt" 2>&1
  echo "independent verifier rc=$?" >> "$F/00-time-part1.txt"
  py -3.12 -B "$D/controls16/run_controls16.py" 6 > "$F/10-controls-run.txt" 2>&1
  py -3.12 -B "$D/controls16/check_controls16.py" > "$F/11-CONTROLS-RESULT.txt" 2>&1
  echo "controls rc=$?" >> "$F/00-time-part1.txt"
  date +"end %H:%M:%S" >> "$F/00-time-part1.txt"
  cat "$F/00-time-part1.txt"
fi
if [ "$1" = "2" ]; then
  T="$D/../task1/difftest/difftest.py"
  export DIFFTEST_V3=1 DIFFTEST_SOLVER="$E" DIFFTEST_OUTROOT="$S/difftest"
  date +"start %H:%M:%S" > "$F/00-time-part2.txt"
  py -3.12 -B "$T" 6000 20261223 AABBCDEEET run1 > "$F/12-DIFFTEST-run1.txt" 2>&1; echo "run1 rc=$?" >> "$F/00-time-part2.txt"
  py -3.12 -B "$T" 8000 4242 EFFFFF run2-tall > "$F/13-DIFFTEST-run2-tall.txt" 2>&1; echo "run2 rc=$?" >> "$F/00-time-part2.txt"
  py -3.12 -B "$T" 6000 31337 QQQGGGSS run3-forms > "$F/14-DIFFTEST-run3-forms.txt" 2>&1; echo "run3 rc=$?" >> "$F/00-time-part2.txt"
  py -3.12 -B "$T" 8000 777 PPPPRRRNN run4-collapse > "$F/15-DIFFTEST-run4-collapse.txt" 2>&1; echo "run4 rc=$?" >> "$F/00-time-part2.txt"
  py -3.12 -B "$T" 2500 5151 V run5-diffquot > "$F/15b-DIFFTEST-run5-diffquot.txt" 2>&1; echo "run5 rc=$?" >> "$F/00-time-part2.txt"
  py -3.12 -B "$D/mutcheck_v3.py" "$S/mutcheck" 2 > "$F/16-MUTCHECK-V3.txt" 2>&1; echo "mutcheck rc=$?" >> "$F/00-time-part2.txt"
  date +"end %H:%M:%S" >> "$F/00-time-part2.txt"
  cat "$F/00-time-part2.txt"
fi
