# Every statement beside the text

A proof in Lean is only worth as much as its statement: a proven sentence that says less than the
rule would be useless. So this page puts each final theorem of `DoubleLilyPad.lean` beside the
text it stands for, condition by condition, and lists every difference.

Text used: `task3-double-lilypad/LEMMAS-V3.md` (S1, S2) and `task1/PROOF-SKETCH.md` (setting, L1,
L3) of this repository.

**Who compared:** the AI session that wrote the Lean file, and after it two separate AI readers (the
same kind of AI). One compared the setting, S1, L1 and the step from the real puzzle, and tried to
refute them, among other things with a Python model of its own (381,423 random small cases for S1, no
violation). It found one wrong sentence on this page, about sets that are not closed; it is
corrected below. The other one read all final statements beside the text and found none that says
less than the text. S2 and L3 were read, not attacked in the same way. No person has compared
anything.

## The setting

| Text | Lean | Difference |
|---|---|---|
| an instruction computes `v = a op b`, op in +, -, *, exact division, `1 <= v <= lim` | `One lim K v`, with `Op.res` for the four operations | none; a difference has to be positive, a division exact |
| "`v` not available before" | not in `One`; it is a condition of `Next` (`¬ K h`) and of `Prog` (`¬ A v`) | none |
| `close(K)`: add every target computable in one instruction, until nothing changes | `Close lim T K`, the least set with that property | none |
| `next(K)`: all new non-target values one instruction from `K` | `Next lim T K h` | none |
| `M(K)`, the largest value | `IsMax K M` | none |
| canonical form: `h_i` in `next(K_{i-1})`, `K_i = close(K_{i-1} + h_i)` | `Reach lim T r K`: all targets are in `K`, or one helper from `next`, then the closure, then at most `r - 1` more | it says "at most r"; and see the next line |
| "all targets can still be produced with at most `r` further helpers", said of a **closed** `K` | `Reach lim T r K`; `reach_of_program_closed` proves that every such program is covered | none for a closed `K`. For a set that is not closed `Reach` is stricter, because no target may be taken before the first helper. The text uses it for closed sets only |
| start values >= 2, targets distinct and no start values, finite sets | not required in the general theorems | Lean says more: the rules hold without these conditions |

## S1, the non-square growth bound (`S1_weak`, `S1_strong`)

| Text | Lean |
|---|---|
| (C4) no target is a perfect square | `C4 : ∀ t, T t → ∀ a, t ≠ a * a` |
| `Tmin` the smallest target, `c0 = ceil(cbrt(Tmin))` | `IsMin T Tmin`, `IsCbrtCeil Tmin c0` (the smallest `c` with `Tmin ≤ c^3`) |
| `K` holds no target | `hno` |
| `K` closed | not a hypothesis, but read the theorem for closed sets only: for other sets `Reach` does not mean "can be produced with at most `r` further helpers" (see above) |
| `M = M(K) >= 2`, `r >= 1` | `IsMax K M`, `2 ≤ M`, `1 ≤ r` |
| all targets can be produced with at most `r` further helpers | `Reach lim T r K` |
| **S1-weak:** `M^(2^(r-1)) >= c0` | `c0 ≤ M ^ 2 ^ (r - 1)` |
| `Top` a set of targets, `Low = T \ Top` | `hTop : ∀ t, Top t → T t`; Low is written "`T l` and not `Top l`" |
| (C1) `min(Top) > 2 max(Low)` | `∀ u l, Top u → T l → ¬ Top l → 2 * l < u` (the same, said for every pair) |
| (C2) no Low target divides a Top target | `∀ u l, ... → ¬ l ∣ u` |
| **S1-strong:** `M^(2^(r-1)) >= min(ceil(cbrt(min Top)), c0^2)` | `min cTop (c0 ^ 2) ≤ M ^ 2 ^ (r - 1)` with `IsCbrtCeil minTop cTop` |

For the 60-bit targets: `S1_60` proves the number 660562, and `thresholds_60` proves the four
limits of the text (660562, 813, 29 and 6 with 1, 2, 3 and 4 helpers left). `C4_60` and `C12_60`
prove C4, C1 and C2 for the seven targets.

Why "closed" matters: take `K = {2, 3}`, targets 6 and 38, `Top = {38}`, one helper left. The program
6 = 2 * 3, 36 = 6 * 6, 38 = 36 + 2 needs one helper only, but `K` is not closed (6 is one
instruction away), and the bound of S1-strong would be 4, more than `M = 3`. After closing, `K`
holds the target 6 and the rule does not speak about it. The search uses closed sets only.

## S2, the two-helper collapse (`S2`, `S2_program`)

| Text | Lean |
|---|---|
| `K` closed with no target | `hno`; "closed" is not written, because it follows from "forcing" |
| `M = M(K)` | `IsMax K M`; `2 ≤ M` is written as a condition (in the text it follows from start values >= 2) |
| targets partitioned into `n >= 3` non-empty groups | `grp t` is the group number of `t`; `3 ≤ n`, every number is below `n`, every group has a target |
| every group `g` is forcing: no target of `g` is one instruction from `A_g = K + (T \ g)` | `Forcing lim T K grp i` for every `i < n`, with `Avail` for `A_g` |
| inverse set `B_g(b)`: `t - x`, `x - t`, `t + x`, `t / x`, `x / t`, `t * x`, `t / 2`, `sqrt(t)`; whole numbers, `1 <= h <= b`, not in `K`, no target | `Inv`, with the eight forms written as equations (`h + x = t`, `h * h = t`, ...) |
| `b1 = min(lim, max(M^2, 2M))`, `b2 = min(lim, max(b1^2, 2 b1))` | `stepBound lim M`, `stepBound lim (stepBound lim M)` |
| a completion with `h1`, `h2`, or with one helper | `Completion`; `completion_iff_reach` shows that it is `Reach` with `r = 2` |
| "the exact last-helper search on X succeeds" | `Last lim T X`: some last helper completes the program (see L3 below) |
| Path 1, Path 2a, Path 2b with (alpha) and (beta) | `Path1`, `Path2a`, `Path2b`, `Beta`, word by word |
| **Claim:** a completion exists if and only if one of the paths finds one | `S2` |

`S2_only_if` is the direction an EXCLUDED verdict needs, `S2_if` the other one.

**One difference inside Path 2b.** The text writes the paths, and says in its remarks that the
program skips (beta) when `h2` is one instruction from `K`, and that it asks for an `h2` that is
not already present. Both versions are proved: `S2` for Path 2b as written, `S2_program` for Path 2b
as the program runs it. Path 2a is stated as in the text, for any pair `a > b`; the program's table
of pairs holds only numbers from 1 to the limit, and Lean does not say so. That the definitions
match the C++ code was checked by reading only.

## L3, the last helper (`last_helper_exact`)

Text: with one helper left, only numbers that lie in the inverse set of every forcing group without
a target in `K` have to be tried, and each is then tested. Lean: a completing last helper exists if
and only if one exists among these numbers. Two conditions are written in Lean that the text does not
spell out: groups are non-empty, as in S2, and the set holds at least one positive number, which is
always so here.

## L1, the canonical form (`reach_of_program`), and the real puzzle (`prog_of_machine`)

* `Prog` is the text's program: any number of values may be kept, each instruction gives a new
  value, target instructions and helpers are counted apart.
* `reach_of_program`: a program that makes all targets with at most `r` helpers is covered by
  `Reach` from `close(S)`. `reach_of_program_closed` says the same for a program that starts from a
  closed set `K`. Only this direction is proved; the text also states the other one, which a lower
  bound does not need.
* `Machine` is the real puzzle with 6 registers as `earlier-pack/verify_witness.py` replays it:
  registers 0 and 1 hold 3 and 5, four are empty, reading an empty register is not allowed.
* `bound_17_from_search`: **if** no canonical sequence with at most 9 helpers reaches the seven
  targets, **then** every program of the real puzzle has at least 17 instructions.

## The other final theorems

| Theorem | What it says |
|---|---|
| `target_count` | different targets that are no start values need one target instruction each (the 7 in 7 + 9 = 16) |
| `mem_closeL`, `mem_nextL`, `reachB_iff` | the runnable versions of `Close`, `Next` and `Reach` compute exactly these notions; `check.py` compares them with Python |
| `S2_example_yes`, `S2_example_no` | two small cases that meet all conditions of S2, one with a completion and one without: the conditions are not empty |
| `S1_example_sharp` | a small case where the bound of S1 is reached exactly |
| `S1_needs_C4` | a small case where S1 fails because a target is a perfect square: condition C4 is needed |

## What is NOT in the Lean file

* The word "if" in the last line. That no such sequence exists is what the C++ search program
  reports after its run. Lean did not check that program and did not repeat its search.
  (Since 2026-12-26 another search, proved and run in Lean, closes this "if": https://github.com/AiProphet13/at_least_17.) The proof of
  `bound_17_from_search` uses neither S1 nor S2; they are what the program relies on when it searches.
* L2 of the text (every helper of every level is tried, equal sets are merged without loss).
* L4 of the text, the older growth bound. The `main` run of the search does not use it.
* L5 of the text (how the search labels its cases).
* The upper bound 23.
