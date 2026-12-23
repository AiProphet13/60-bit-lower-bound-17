# Task 2 (upper bound hunt) - RESULT

Lab result, 2026-12-23. Best instruction count found: **23** (nothing with 22 or fewer was found).
This does NOT show that 23 is optimal: the searches below are local (around the known helper set) or restricted.

## Build and runs

    g++ -O3 -std=c++17 -static -pthread hunt_22.cpp -o hunt_22.exe
    hunt_22.exe 5 3 10 40          -> run_smoke.log      (43 s, short budgets, universe had 1..1024)
    hunt_22.exe 320 25 70 60       -> run_full.log       (322.08 s, rc=0)
    hunt_22.exe 0 0 0 0 210        -> run_size5_long.log (81.04 s, rc=0; extra mode added after the full run)

run_full.log was made by the source as it was before the small "argc > 5" extra mode was added; nothing else changed.
8 threads. Total search wall time about 7.5 minutes.

## The two known programs

Both known 23-instruction programs (the 6-register witness and the atlas "60bit_multi_target" entry) have the
SAME 16 helper values: 8, 64, 128, 2^14, 2^28, 2^29, 2^58, 1, 7, 25, 39, 125, 1000, 10^6, 10^9, 10^12.
Only the instruction order differs, so subset results hold for both; contiguous windows were taken in both orders.

## Control (teeth)

With the same number of new helpers allowed as removed (k = |W|) the engine must re-find a program:
11 of 11 controls found (unrestricted and restricted mode), e.g. W={125,1000,10^6} -> X={40,1000,10^6}.
Startup MUST: the 16 helpers really close to all 7 targets from {3,5}.
No positive control for a real "saving" exists (none is known), so a bug that hides only true savings would not be caught.

## PART W - exact local optimizer (restricted closure + inverse-operand trick for the last helper)

| removed size | subsets tried | exhaustive | new helpers allowed | successes | seconds |
|---|---|---|---|---|---|
| 1 | 16 (all) | yes, unrestricted | 0 | 0 | 0.00 |
| 2 | 120 (all) | yes, unrestricted | 1 | 0 | 0.00 |
| 3 | 560 (all) | yes, unrestricted | 2 | 0 | 0.30 |
| 4 | 20 contiguous windows (both orders) | yes, unrestricted | 3 | 0 | 3.06 |
| 4 | the other 1800 (so all 1820) | yes, unrestricted | 3 | 0 | 73.01 |
| 5 | 20 contiguous windows | exhaustive ONLY inside the candidate universe | 4 | 0 | 79.57 |
| 6 | 20 contiguous windows | RESTRICTED and time-boxed: 1 finished, 19 timed out at 25 s | 5 | 0 | 70.00 |
| 7 | 19 contiguous windows | RESTRICTED and time-boxed: 0 finished, 19 timed out | 6 | 0 | 70.00 |

What the size 1..4 rows mean together (as computed by this one program): there is no relaxed-model program with
22 or fewer instructions whose helper set contains at most 3 values that are not among the 16 known helpers.

Candidate universe for the restricted rows (5529 values): 1..128; all 2^a*5^b*3^c (c<=2) up to 10^18;
all divisors of the seven targets; and anchor +- offset for anchors = targets, 2^20..2^59, 10^0..10^18,
2*10^9, 5*10^8, 5*10^11 and offsets {1..10,12,14,15,16,24,25,32,34,37,39,40,44,49,64}.
In restricted mode every NEW helper must be in this universe (and one instruction away).

## PART B - structured global search (HEURISTIC)

Not a free skeleton search. It replaces whole structural groups of the known program by fewer values of the
universe above: 11 groups (whole power-of-two chain, chain+1, 8+chain, whole decimal chain, decimal chain+39,
small numbers, offsets+anchors, tops of both chains, everything below 1000). Per group 25 s, phase 50 s.
Result: 3 groups finished with no saving, 8 timed out, 0 successes. Best total reached: 23.
A search for a different 15-helper skeleton from scratch (backbones depth 1..6 x chains) was NOT built.

## Not covered

- 5-subsets that are not contiguous windows; any 5-window with new helpers outside the universe.
- Size 6 and 7 windows and 8 of 11 Part B groups: timed out, so no conclusion at all for them.
- Programs with 4 or more helpers outside the known 16 (except inside the restricted universe runs).
- No 6-register allocator was written or run, because no 22-or-fewer program was found.
- The engine was not reviewed or re-implemented independently; only the k=|W| controls check it.
