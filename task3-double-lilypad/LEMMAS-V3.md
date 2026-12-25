# Two further lemmas for the helper search (2026-12-23, lab; text proofs by the builder, attacked by brute force on small instances: see the last section; since 2026-12-25 both lemmas are also proved in Lean 4: `../lean-s1-s2/`)

They come from another AI's proposal; the statements and proofs below were re-derived by the AI session that wrote the solver. Same setting and notation as `../task1/PROOF-SKETCH.md`: start values S (all >= 2), limit lim, distinct targets T (none in S); an instruction computes a NEW value v = a op b (op in +, -, *, exact division, 1 <= v <= lim) from available values; target instructions are free, others are helpers; close(K) adds every target computable in one instruction until nothing changes; next(K) = all new non-target values one instruction from K; M(K) = largest value. Canonical form: helpers h1, h2, ... with h_i in next(K_{i-1}), K_i = close(K_{i-1} + h_i).

## S1. Non-square growth bound
Assume (C4) no target is a perfect square. Let c0 = ceil(cbrt(Tmin)).
Let K be closed with NO target, M = M(K) >= 2, and suppose all targets can still be produced with at most r >= 1 further helpers.
* **S1-weak** (needs only C4): M^(2^(r-1)) >= c0.
* **S1-strong**: let Top be a set of targets and Low = T \ Top, with (C1) min(Top) > 2 max(Low) and (C2) no Low target divides a Top target. Then M^(2^(r-1)) >= G_ns := min( ceil(cbrt(min Top)), c0^2 ).

Proof. While no target is present, write M_i for the largest value after i more helpers: M_0 = M, M_i <= M_{i-1}^2 (one instruction gives at most max(ab, a+b) <= M^2 for M >= 2), so M_i <= M^(2^i). Key fact: after i helpers only ONE value (the i-th helper) can exceed M_{i-1}. Let j (1 <= j <= r) be the number of further helpers present when the first target t appears (a completion that uses only k < r helpers has j <= k <= r-1 and falls under the case j <= r-1 below). t is computed from two available values:
- product of two different values: at most M_j * M_{j-1} <= M_{j-1}^3;
- product of a value with itself: a perfect square, excluded by C4;
- sum: at most 2 M_j <= 2 M_{j-1}^2 <= M_{j-1}^3 (M_{j-1} >= 2); difference and quotient: below their larger operand, so t < M_j <= M_{j-1}^2 <= M_{j-1}^3.
So M_{j-1}^3 >= t >= Tmin, i.e. M^(2^(j-1)) >= M_{j-1} >= c0. If j <= r-1 then M^(2^(r-1)) = (M^(2^(j-1)))^(2^(r-j)) >= c0^2. If j = r this gives S1-weak. For S1-strong with j = r (all helpers before every target): take the first Top target t produced. No other Top target is available. A product needs two different operands (C4), neither is a Low target (C2), so both are non-target values: t <= M_r * M_{r-1} <= M_{r-1}^3. A sum has its larger operand >= t/2 > max(Low) (C1), so that operand is a non-target value <= M_r <= M_{r-1}^2, giving M_{r-1}^2 >= t/2, which is stronger than M_{r-1}^3 >= t for t >= 8. Difference and quotient need an operand larger than t; it is larger than max(Low) (C1) and no other Top target is present yet, so it is a non-target value: t < M_r <= M_{r-1}^2 <= M_{r-1}^3. Hence M^(2^(r-1)) >= M_{r-1} >= ceil(cbrt(min Top)). QED.
C3 (starts below the bound) is not needed here. The program applies the bound only to sets that hold no target.
For the 60-bit set: c0 = 1001, ceil(cbrt(2^58 - 1)) = 660562, G_ns = 660562; thresholds M >= 660562 with one helper left, 813 with two, 29 with three, 6 with four.

## S2. Two-helper collapse
Let K be closed with NO target and exactly two helpers left. Let the targets be partitioned into n >= 3 NON-EMPTY groups (the program refuses an empty group at start), and assume EVERY group g is forcing: no target of g is computable in one instruction from A_g = K + (T \ g).
For a group g and a bound b define the inverse set
  B_g(b) = { t - x, x - t, t + x, t / x, x / t, t * x : t in g, x in A_g } + { t/2, sqrt(t) : t in g }, keeping integers h with 1 <= h <= b, h not in K, h not a target.
Let M = M(K), b1 = min(lim, max(M^2, 2M)), b2 = min(lim, max(b1^2, 2 b1)).
Claim: a completion (h1 in next(K), then h2 in next(close(K + h1)), all targets in the final closure; or a completion with one helper) exists if and only if one of these finds one:
* **Path 1.** Some h1 in the union over g of B_g(b1), one instruction from K, such that close(K + h1) holds all targets or the exact last-helper search (L3 of `../task1/PROOF-SKETCH.md`) on close(K + h1) succeeds.
* **Path 2a.** Some pair {a, b}, a > b, with two DIFFERENT operations of a and b (a+b, a-b, a*b, a/b) giving two targets in two DIFFERENT groups; one of a, b is taken as h1 (it must be one instruction from K, new, not a target) and the exact last-helper search on close(K + h1) succeeds.
* **Path 2b.** Some h2 in the union over pairs i < j of B_{g_i}(b2) intersect B_{g_j}(b2), and either (alpha) h2 is one instruction from K and the exact last-helper search on close(K + h2) succeeds, or (beta) some h1 with h2 = h1 op x, x op h1 (x in K) or h1 op h1, h1 <= b1, h1 one instruction from K, new, not a target, such that close(close(K + h1) + h2) holds all targets.

Proof of "only if" (the direction that matters for an EXCLUDED verdict). Take a completion h1, h2 (canonical). For each group g look at the first target t_g of g that is produced. Its operands lie in K + {h1, h2} + (T \ g), and at least one is h1 or h2 (g is forcing). So g has one of three types: (1) operands h1 and something of A_g or h1 twice: h1 in B_g; (2) operands h2 and something of A_g or h2 twice: h2 in B_g; (12) operands h1 and h2.
- If some group has type (1): h1 is in B_g(b1) (h1 <= b1 because it is one instruction from K): Path 1 tries it, and the last-helper search is exact.
- Otherwise close(K + h1) has no target (a target appearing right after h1 would make its group type (1)), so h2 <= b2, and every group has type (2) or (12). With at least three groups two share a type. Two of type (12): the two first targets are two different results of the same pair {h1, h2}, i.e. two different operations: Path 2a. Two of type (2): h2 lies in both inverse sets with bound b2: Path 2b; if h2 is one instruction from K the order (h2, h1) is a completion too (h1 stays one instruction away), which (alpha) finds; if not, h2 is computed from h1 and a value of K + {h1}, which (beta) enumerates.
"If" holds because every path ends in an exact test. QED.
If the hypothesis fails (a target in K, fewer than three groups, or some group not forcing) the program does not use the collapse: it enumerates every h1 in next(K) as before.

Remarks from the reviews (2026-12-23), none of which changes a verdict:
- (alpha) never does work of its own: an h2 that is one instruction from K and lies in an inverse set is at most b1, so Path 1 has already tried it as first helper. The branch only skips (beta) for such an h2, which is sound because Path 1 decided that order exactly.
- In (beta) the test "h2 is one instruction from close(K + h1)" is always true by the way h1 is chosen; the test "h2 is not already present" is needed.
- "K holds no target" is implied by "every group is forcing" (a target in K is one instruction from K); the program checks both.
- In count-all mode (beta) can count a completion that Path 1 already counted. The number of SETS with a completion is not affected, and that is the number compared between the collapse and plain enumeration.

## What was done to attack S1 and S2
- Brute force on small instances by two independent workers (one per lemma): S1 22,383 checks, S2 23,487 cases, 0 violations; every deliberately wrong variant (square target allowed, C1 or C2 dropped, square root instead of cube root, no c0^2 term; a path dropped, b1 instead of b2, an empty group) produced violations, except dropping (alpha), which is redundant.
- Code review and mutation test of the program by two more workers plus the builder: no fatal or serious defect; 52 mutants (44 killed, 8 equivalent), see `REVIEW-V3.md`.
