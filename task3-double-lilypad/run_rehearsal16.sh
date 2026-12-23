#!/bin/sh
# run_rehearsal16.sh [FOLDER] - full-size dress rehearsal of the 16-instruction run with PLANTED target sets (never the
# real targets). Same program and settings as the real run. About 30 minutes on 6 threads when the machine is free.
#   p9_path2a   a planted set with a known 16-instruction program: the run must answer HIT and print a valid program
#   p9m_path2a  the same set with one target moved: the run must go through every stored set and answer EXCLUDED
# FOLDER is the output folder under prep/ (default "rehearsal").
#   prep/rehearsal     the first rehearsal, 2026-12-23 08:34 to 09:32, made with slice driver version 1
#   prep/rehearsal-v2  the repeat with the hardened driver version 2 (the one the real runs used)
D="$(cd "$(dirname "$0")" && pwd)"
N="${1:-rehearsal}"
O="$D/prep/$N"
mkdir -p "$O"
date +"start %H:%M:%S" > "$O/time.txt"
py -3.12 -B "$D/run_slices.py" "$O/p9_path2a" 6 -- --file "$D/controls16/p9_path2a.txt" --dd 6 --prune nonsquare --require-strong --two-helper --threads 6 > "$O/p9_path2a.txt" 2>&1
echo "planted rc=$?" >> "$O/time.txt"; date +"%H:%M:%S" >> "$O/time.txt"
py -3.12 -B "$D/run_slices.py" "$O/p9m_path2a" 6 -- --file "$D/controls16/p9m_path2a.txt" --dd 6 --prune nonsquare --require-strong --two-helper --threads 6 > "$O/p9m_path2a.txt" 2>&1
echo "mutant rc=$?" >> "$O/time.txt"; date +"end %H:%M:%S" >> "$O/time.txt"
py -3.12 -B "$D/check_rehearsal16.py" "$N" > "$O/REHEARSAL-RESULT.txt" 2>&1
echo "check rc=$?" >> "$O/time.txt"
cat "$O/time.txt" "$O/REHEARSAL-RESULT.txt"
