# Why `eden_record_bound15_lilypad` decides "at most NH helpers" exactly (lab note, 2026-12-23, revised after review)

Status: a written argument plus a program. Computer-assisted, NOT machine-checked, one author, attacked by two AI reviewers (no human). Read it as a claim to attack.

## Setting
Real puzzle (as implemented by `earlier-pack/verify_witness.py`): 6 registers, two of them start as 3 and 5; an instruction [op, i, j, k] sets register k to (register i) op (register j) with op in +, -, *, exact division; every value must stay in 1..10^18; the program is correct when all seven targets have been produced.
Relaxed model used here: the same instructions and the same value range, but any number of values may be kept. Every real program is a relaxed program (drop the register numbers), so "no relaxed program with at most 15 instructions" gives L_min >= 16 for the real puzzle.
General form: start values S (all >= 2), limit lim, targets T (distinct, none in S). An instruction computes v = a op b from two available values, 1 <= v <= lim, v not available before. A target instruction is free; any other is a **helper**. Q(NH): is there a program producing all targets with at most NH helpers? For the 60-bit puzzle "at most 15 instructions" is Q(8).

Notation: close(K) = K plus every target that becomes computable in one instruction, repeated until nothing changes. next(K) = all new non-target values one instruction away from K. M(K) = the largest value of K.

## L1. Canonical form
Take any program with helpers h1, ..., hk in program order (k <= NH). Define K0 = close(S), K_i = close(K_{i-1} + h_i). Then (a) h_i is one instruction away from K_{i-1} and not in it, (b) K_k contains all targets.
Proof. By induction every value the program has produced before h_i is in K_{i-1}: earlier helpers by construction; an earlier target was computed from earlier values, which are in the current set, so the closure contains it. Hence the operands of h_i are in K_{i-1}. h_i is new in the program, so it is not a start value and not an earlier helper, and it is not a target: it is not in K_{i-1}. (b) the same way.
Conversely a sequence h1..hk with h_i in next(K_{i-1}) and all targets in K_k IS a program with k helpers (write the helpers in order and each target when the closure adds it).
So Q(NH) is true iff such a sequence with k <= NH exists. The search only chooses helpers; targets come from the closure.

## L2. Levels
The program enumerates, level by level, EVERY h in next(K) (function `next_vec`: all pairs x <= y of K including x = y, the four operations, results in 1..lim, not in K, not a target). After closure a target can never be in next(K) (the closure would have added it), so excluding targets loses nothing. Two sequences that give the same closed set with the same number of helpers have the same continuations, so a set is expanded once per level (levels 0..DD; the full value set is the key, no hash-only shortcut). A set that already holds all targets is a hit.

## L3. The last helper
Let K be closed, one helper h left, not all targets in K. Partition the targets into groups (any partition; it only affects speed). For a group g with NO target in K (a group with a target in K gives no constraint):
* let A = K + (all targets outside g). A contains everything that can be available, apart from h and targets of g, at any later time, so using A is the careful direction;
* **free hit**: if some target of g is computable in one instruction from A, the group gives no constraint;
* otherwise h must be an operand of the first target t of g that the final program produces (first in the order in which the closure adds them). Reason: when t is produced, the available values are in K + {h} + (targets outside g), and no target of g is available yet. If h were not an operand, t would be computable from A: a free hit. Which target of g comes first is not known, so the program takes the union over EVERY target t of g:
  B(g) = { t - x, x - t, t + x, t / x, x / t, t * x : t in g, x in A } + { t/2, sqrt(t) : t in g } (integers in 1..lim only).
  These are exactly the solutions h of t = h + x, x - h, h - x, h * x, x / h, h / x and of t = h + h, h * h. The other two forms with h twice cannot force anything: h - h = 0 is not a value, and h / h = 1 is covered because a target equal to 1 is always a free hit (x / x for any x in K).
The candidates are the intersection of B(g) over all forcing groups; if no group forces, the candidates are all of next(K). Each candidate is then tested exactly: one instruction away from K, and close(K + h) holds all targets. Necessary conditions followed by an exact test: nothing is lost, nothing false is accepted.
**Bound filter** (optional, on by default): any value one instruction away from K is at most max(M^2, 2M); larger candidates are dropped before the test that would reject them anyway.

## L4. Growth prune (only for sets with NO target yet)
Let K be closed with no target, after d helpers, M = M(K) (>= 2 because the starts are). Such a set is pruned unless M^(2^(NH-d)) >= G.
Fact: one instruction gives at most max(a*b, a+b) <= M^2 (M >= 2), so as long as no target is present M after j helpers is at most M_d^(2^(j-d)).
Let j > d be the number of helpers present when the first target t appears (canonical form).
* j <= NH - 1: t <= M_j^2 and t >= Tmin, so M_d^(2^(j-d+1)) >= Tmin, hence M_d^(2^(NH-d)) >= Tmin >= G (G is never above Tmin).
* j = NH (all helpers come before every target): with G = ceil(sqrt(Tmin)) this is again t <= M_NH^2. This is the **weak** threshold, the same as in the pack's 13/14 programs.
* **strong** threshold (the 60-bit run): let Top be a set of targets and Low the other targets (in the program: Top = the first group; for the 60-bit set the two largest targets), and assume, checked at start with MUST: (C1) min(Top) > 2 max(Low); (C2) no target of Low divides a target of Top; (C3) every start value is below Gh = ceil(sqrt(min Top)). Then Gh >= 3, so min(Top) >= 5.
  Claim: if all NH helpers precede every target, some helper is >= Gh. Take the first target t of Top that is produced, t = a op b. No other Top target is available then, and neither operand equals t (t is new).
  - product, a >= b: a >= ceil(sqrt t) >= Gh. Neither operand is a Low target (C2: it would divide t), so a is a start or a helper; by C3 a helper.
  - sum, a >= b: a >= t/2 > max(Low) (C1), so a is not a target; a >= t/2 >= sqrt(t) because t >= 4; by C3 a helper >= Gh.
  - difference t = a - b: a > t > max(Low), and a > t >= Gh so a is not a start: a helper > t.
  - quotient t = a / b, b >= 2 (b = 1 would need a = t): a >= 2t: not a target, not a start: a helper.
  So M_NH >= Gh, hence M_d^(2^(NH-d)) >= Gh. With G = min(Tmin, Gh) both cases hold.
For the 60-bit set: Tmin = 10^9 + 7, Top = {2^58 - 1, 2^58 + 2}, Gh = 2^29, G = 2^29; the thresholds are M >= 153 after 6 helpers and M >= 23171 after 7. C2 is the divisibility check: none of the five lower targets divides 2^58 - 1 or 2^58 + 2 (it holds).
The run `--prune none` uses no growth prune at all, so its verdict does not depend on L4.

## L5. The three "cases" (first target after 6, 7 or 8 helpers)
Terminals are the closed sets after 6 helpers. Case 1: the terminal already holds a target. Case 2: it holds none, but the set after the 7th helper does. Case 3: no target after 7 helpers. The program treats them uniformly (every 7th helper is enumerated, the 8th comes from L3); the case label is only reported. It prunes LESS than the original assignment asked (one threshold G for all target-free sets; no inverse-set shortcut for the 7th helper in case 2), which is the safe direction; its per-case counts are therefore its own.

## Evidence that the program does what this note says (details: `../LAB-REPORT.md`, `final/`, `../notes/REVIEW.md`)
1. Same counts as the earlier pack's own programs (`../earlier-pack/`) for 13 and 14 instructions, from a separate code base of the same method: states per level and pruned counts for both; for 14 instructions also 72 candidates and 9 first hits. For 13 instructions the earlier pack counts 12 first-hit candidates and this program reports 0 under its stricter filter, so that one number is NOT equal.
2. Differential test against an oracle written by another worker who never saw this program: tight yes / tight no instances, every mode, three batches including kinds built for the rare inverse forms, for the min(Tmin, Gh) case and for large value sets.
3. Mutation check: 36 single-line mutants by a reviewer, 27 killed, 5 equivalent, 4 exposed thin tests; after the test was extended all 4 are killed (`difftest/MUTCHECK-RESULT.txt`).
4. Brute force of L1, L3 and L4 by a reviewer who did not read the program: 0 counterexamples (and counterexamples appear as soon as a condition is dropped).
5. Planted 15-instruction programs with 60-bit sized targets, one per case; mutants.
6. The real run in three configurations: strong, weak, no growth prune.

## Not covered
* No second implementation at full size (8 helpers, 60-bit targets): there the checks are the pack-count regressions, the planted controls and the agreement of three configurations that share all code except the prune.
* The pack's first-hit premise (no target with 5 or fewer helpers) is not assumed; the run reports the number of sets with a target at each level.
* 64-bit arithmetic: all values <= 10^18; sums < 2^63; products guarded by `x <= lim / y`.
* Not checked by Lean or any proof assistant; no human has read it.
