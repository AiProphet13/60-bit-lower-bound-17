#!/bin/sh
# run_controls.sh - the teeth check of eden_record_bound15_lilypad (about 4 minutes on 8 cores).
# 1) each planted target set, counting ALL hits and listing the witnesses of its planned case
# 2) the three mutants (first hit would stop them: a full run means EXCLUDED)
# 3) the planted sets and the solvable variant alt_case3 again, first hit only (prints a program that check_controls.py replays)
# Same build and the same options as the real run (strong prune required, bound filter on, 8 helpers).
T1="$(cd "$(dirname "$0")/.." && pwd)"
C="$T1/controls"
EXE="$T1/eden_record_bound15_lilypad.exe"
date +"start %H:%M:%S" > "$C/controls.time.txt"
: > "$C/planted_all.out.txt"; : > "$C/planted_all.err.txt"
for k in 1 2 3; do
  "$EXE" --file "$C/plant_case$k.txt" --all --list-case $k --require-strong >> "$C/planted_all.out.txt" 2>> "$C/planted_all.err.txt"
  echo "planted_all case $k rc=$?" >> "$C/controls.time.txt"
done
date +"%H:%M:%S" >> "$C/controls.time.txt"
"$EXE" --file "$C/mutant_instances.txt" --require-strong > "$C/mutants.out.txt" 2> "$C/mutants.err.txt"
echo "mutants rc=$?" >> "$C/controls.time.txt"; date +"%H:%M:%S" >> "$C/controls.time.txt"
"$EXE" --file "$C/planted_instances.txt" --require-strong > "$C/planted_first.out.txt" 2> "$C/planted_first.err.txt"
echo "planted_first rc=$?" >> "$C/controls.time.txt"
"$EXE" --file "$C/alt_instances.txt" --require-strong >> "$C/planted_first.out.txt" 2>> "$C/planted_first.err.txt"
echo "alt rc=$?" >> "$C/controls.time.txt"; date +"end %H:%M:%S" >> "$C/controls.time.txt"
