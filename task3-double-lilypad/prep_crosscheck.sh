#!/bin/sh
# prep_crosscheck.sh - exact cross-checks of the streaming code and of the two-helper collapse on the 15-instruction
# problem (8 helpers). Nothing here touches the 16-instruction problem. About 8 minutes on 6 threads.
#   For every pair: run A stores and deduplicates one level more and prints every counter weighted by the number of ways
#   each stored set is reached; run B stores one level less and expands that level inside the workers. compare_weighted.py
#   then demands that every counter is identical.
D="$(cd "$(dirname "$0")" && pwd)"
E="$D/eden_record_bound_double_lilypad.exe"
O="$D/prep/crosscheck"
mkdir -p "$O"
R="$O/RESULT.txt"
: > "$R"
run() { name="$1"; shift; "$E" "$@" --threads 6 > "$O/$name.out.txt" 2> "$O/$name.err.txt"; echo "$name rc=$? $(grep '^STATUS' "$O/$name.out.txt")" >> "$R"; }
pair() { tag="$1"; a="$2"; b="$3"; py -3.12 -B "$D/compare_weighted.py" "$O/$a.out.txt" "$O/$b.out.txt" > "$O/$tag-compare.txt" 2>&1; echo "$tag compare rc=$? $(tail -1 "$O/$tag-compare.txt")" >> "$R"; }
date +"start %H:%M:%S" >> "$R"
run a1_strong_dd6_weighted --prune strong --require-strong --dd 6 --weighted
run a2_strong_dd5          --prune strong --require-strong --dd 5
pair A a1_strong_dd6_weighted a2_strong_dd5
run b1_ns_two_dd6_weighted --prune nonsquare --require-strong --two-helper --dd 6 --weighted
run b2_ns_two_dd5          --prune nonsquare --require-strong --two-helper --dd 5
pair B b1_ns_two_dd6_weighted b2_ns_two_dd5
run c1_ns_two_dd5_weighted --prune nonsquare --require-strong --two-helper --dd 5 --weighted
run c2_ns_two_dd4          --prune nonsquare --require-strong --two-helper --dd 4
pair C c1_ns_two_dd5_weighted c2_ns_two_dd4
run d1_ns_dd6_weighted     --prune nonsquare --require-strong --dd 6 --weighted
run d2_ns_dd5              --prune nonsquare --require-strong --dd 5
pair D d1_ns_dd6_weighted d2_ns_dd5
run e1_none_two_dd6_weighted --prune none --two-helper --dd 6 --weighted
run e2_none_two_dd5          --prune none --two-helper --dd 5
pair E e1_none_two_dd6_weighted e2_none_two_dd5
date +"end %H:%M:%S" >> "$R"
cat "$R"
