# The two rules of the Double Lily Pad, proved in Lean 4

## In plain words

The 60-bit puzzle: start with 3 and 5, make one new number per step, and reach seven fixed numbers.
The claim is that this takes at least 17 steps. A search program found that 16 are not enough.

The search is only possible because the program skips almost everything. It skips by two rules,
S1 and S2. If a rule were wrong, the program could have skipped a solution. (Two control runs of
the search had already given the same answer: one without S1, with an older, weaker rule of the same
kind in its place, and one without S2. No run left out both.)
At first both rules had proofs in text only. **Since 2026-12-25 both are proved in Lean, with no
gaps.**

| Rule | What it says | Name in the Lean file |
|---|---|---|
| S1 | If the numbers so far are too small, too few steps are left to reach all seven targets. So that branch can go. | `S1_weak`, `S1_strong`, and `S1_60` for the real targets |
| S2 | With two helper steps left and no target reached yet, only three kinds of moves can still work, so only those are tried. The rule has conditions; where they fail, the program tries everything. | `S2`, `S2_program` |

Lean has also checked the steps that tie the rules to the real puzzle:

| Step | Name |
|---|---|
| the last helper step can be found by a short list, and nothing is lost | `last_helper_exact` |
| every program can be put into the order the search uses | `reach_of_program`, `reach_of_program_closed` |
| the real puzzle with its 6 registers is covered | `prog_of_machine` |
| if the search is right that 9 helper steps are not enough, the answer is at least 17 | `bound_17_from_search` |

## What is still not proved

* **The search itself.** "9 helper steps are not enough" is the result of one C++ program. Lean did
  not check that program and did not repeat its run. So for the C++ program the bound 17 as a whole
  is a computer-assisted claim, not a finished proof. **Since 2026-12-26 there is another search that
  Lean did check and run:** https://github.com/AiProphet13/at_least_17. The C++ program is still not checked.
* **That the program applies the rules correctly**, tries every case on every level and merges equal
  sets without loss. This was checked by reading and by the tests of the search, not in Lean. Lean
  proves the rules one by one; no theorem joins them into "the search was complete".
* **No person has read this.** An AI session wrote the Lean file. Two separate AI readers (the same
  kind of AI) compared the statements with the text. One of them also tried to refute S1 and found
  no error in it; the other one tried to fool `check.py`. They found wrong or too strong sentences
  on both pages of this folder and weak spots in the script, all repaired since, and no wrong
  theorem. S2 was only read, not attacked in the same way.

## Files

| File | What it is |
|---|---|
| `DoubleLilyPad.lean` | the definitions, the theorems and their proofs; it imports nothing |
| `STATEMENTS-VS-TEXT.md` | every theorem beside the text, with every difference |
| `check.py` | one command that checks everything (under a minute) |
| `text_model.py` | the setting in Python, written from the text, for the comparison |
| `CHECK-RESULT.txt` | the result of the last check |
| `lean-toolchain` | the Lean version: 4.36.0-rc1 |

To check it: `python check.py`. You need Python 3.8 or newer and Lean. The Lean installer `elan`
fetches the right version by itself, because it is named in `lean-toolchain`.

## What was checked

* Lean accepts all 22 final theorems. They rest only on Lean's three standard axioms
  (`propext`, `Classical.choice`, `Quot.sound`). No `sorry`, no `native_decide`, no new axiom.
* A planted false statement is refused, and a planted gap is noticed.
* A second kernel (`con-ron`, part of the same Lean toolchain) checked the final theorems and all
  they use: 2,208 declarations accepted. With one number changed it refused them.
* 60 small cases: Lean and Python give the same closures, the same next values and the same
  yes or no.
* 6,000 random small cases that meet all conditions of S2: the three kinds of moves find a solution
  exactly when a plain search finds one (4,098 with, 1,902 without). This is Python against Python,
  with one target per group; it tests the rule as the text states it, not the Lean definitions.
* Two worked examples in the Lean file show that the conditions of S2 can be met, one with a
  solution and one without. Another shows that S1 can fail when a target is a perfect square; none
  of the seven targets is one (`C4_60`).

`check.py` cannot tell whether a statement in the Lean file says what the text says. It only makes
sure that the file is the one that was compared (by its hash). The comparison itself is on the page
`STATEMENTS-VS-TEXT.md`; read it with a sceptical eye.
