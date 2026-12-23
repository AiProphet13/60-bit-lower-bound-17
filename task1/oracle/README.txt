oracle_small - simple exact decision oracle for SMALL instances (relaxed model)
===========================================================================
Independent of every other program in this package (none was read).

PROBLEM
  Given start values, a limit lim, a helper budget NH and distinct targets (none a
  start value): does a program exist that produces ALL targets with at most NH
  helper instructions?  Instruction: v = a op b, a and b available (a may equal b),
  op in + - * exact-division, 1 <= v <= lim, v not already available.
  v a target -> free.  Otherwise a helper (counts against NH).  Any number of
  values may be kept.

BUILD
  g++ -O3 -std=c++17 -static -o oracle_small.exe oracle_small.cpp

RUN
  oracle_small.exe <instances-file | -> [seconds-per-instance, default 20]
  (no argument or "-" reads stdin)

INPUT, one instance per line (blank lines and lines starting with # are skipped)
  <id> <lim> <NH> <ns> <nt> <start_1 .. start_ns> <target_1 .. target_nt>

OUTPUT, one line per instance, same order
  <id> HIT        a program exists
  <id> EXCLUDED   the complete search found none
  <id> TIMEOUT    budget exceeded, no verdict (never a guess)
  <id> ERROR      malformed line (duplicate target, target equal to a start,
                  value outside 1..lim, wrong token count); reason on stderr

METHOD
  Plain depth-first search over states (sorted set of values, helpers used).
  Every a, b (ordered pairs) and every op is tried from every state.
  Only prunings: memo table (smallest helpers-used seen per value set) and the
  helper budget.  No closure, no inverse-operand tricks, no clustering, no growth
  bounds, no symmetry or ordering tricks.

OTHER FILES
  naive_tiny.py      second, independent checker in Python: no memo, plain
                     recursion over instruction sequences of length <= NH + nt.
                     py -3.12 -B naive_tiny.py instances.txt
  gen_selfcheck.py   py -3.12 -B gen_selfcheck.py          -> 400 tiny instances
                     (seed 20261223; lim 20..60, NH 0..2, 1..3 targets, 200 built
                     from a random short program, 200 random), runs both, writes
                     selfcheck_instances.txt and selfcheck_log.txt
                     py -3.12 -B gen_selfcheck.py --bench  -> speed run, bench_log.txt
  selfcheck_log.txt  result of the self-check
  bench_*.txt        200 random instances lim 200, NH 3, 4 targets, starts 3 5,
                     with the verdicts of both programs
  edge_instances.txt, timeout_instances.txt   small manual checks

MEASURED 2026-12-23 (the author's machine)
  self-check: 400 of 400 agree (277 HIT, 123 EXCLUDED), no disagreement ever seen,
              so no bug had to be fixed.
  bench:      200 instances lim 200 NH 3 nt 4: 0.38 s total (44 HIT, 156 EXCLUDED);
              naive_tiny.py gives the identical 200 verdicts.
  lim 400, NH 4, 5 targets (one EXCLUDED instance): well under 1 second.
  TIMEOUT path: lim 10^6, NH 6 instance returned TIMEOUT at a 2 s budget.

LIMITS
  - Small instances only. Cost grows fast with NH and with lim; the memo table is
    held in RAM with no cap (use the time budget as the guard).
  - Checked against the second program only on lim <= 60 / NH <= 2 (400 cases)
    and lim 200 / NH 3 / 4 targets / starts 3 5 (200 cases). Larger sizes rest
    on the same code path, not on a second check.
  - Both checkers were written by the same author in one session; they share the
    reading of the rules stated above (in particular: "v not already available",
    targets are free, a start value can never be a target).
  - lim up to 10^18 is accepted (64-bit, overflow-safe), ns, nt, NH <= 64.
  - The time check runs every 1024 search nodes, so a TIMEOUT can come slightly
    after the budget.
  - A HIT prints no witness program.
