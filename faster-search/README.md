# Faster search, same answers

The search program in [`../task3-double-lilypad/`](../task3-double-lilypad/) (the 16-instruction exclusion,
`eden_record_bound_double_lilypad.cpp`, sha256 `f3db9b70...`) spends almost all of its time in one place: the two-helper collapse,
rule S2. Two exact changes make it about **4.5 times faster**. The full run gives the same verdict, **EXCLUDED**, the same fingerprint,
and **all 30 recorded counters equal**.

This is a speed-up, not new mathematics. The search is still computer-assisted and not machine-checked. The lower bounds are proved in
Lean separately ([at_least_19](https://github.com/AiProphet13/at_least_19)), and the upper bound is
[at_most_22](https://github.com/AiProphet13/at_most_22): the shortest program has 19 to 22 instructions.

## Where the time went

Cycle counters on a 1 % sample of the real run show that about 98 % of the work after level building is the S2 collapse. Inside it,
three parts were heavy:
* **Path 2b candidates.** The full run makes 7.02 billion of them, and only 1,549 reach a real try. Each candidate was tested with
  the one-instruction check `direct(K, h)`, up to about 36 binary searches, which almost always fails.
* **The inverse sets.**
* **The forcing check.**

## Change 1: an exact filter

For every collapsed set, a 4,096-bit filter receives every value one instruction from the set: x + y, y - x, x * y and exact y / x,
for every pair x <= y, with two bits per value and no sorting. A helper whose two bits are not both set is certainly not one
instruction from the set, so it is skipped at once. Only when both bits are set does the program run its original exact check. This
is `make_bloom.py`, which makes `search_bloom.cpp`.

## Change 2: the forcing check and the inverse sets shared with the parent

Every child set in the collapse is its parent plus one new helper h. A collapsed child has no hit, so its closure added nothing. A
parent has about 48 children, so its part is computed once:
* **Forcing:** a target is one instruction from the child's values exactly when a pair without h gives it (checked once per parent)
  or a pair with h gives it (h with a parent value, or h + h, h * h, h / h).
* **Inverse sets:** the child's inverse set is the parent's forms (computed once, up to the limit) cut at the child's bound, minus
  h itself, plus the six forms that use h. The result is sorted and unique, exactly as before.

The shortcut runs only when the parent data are fresh; everywhere else, the original code runs. This is `make_fast.py`, which makes
`search_fast.cpp` from `search_bloom.cpp`.

Both changes keep the same first helpers, in the same order, so the same pairs are tried in the same order and every counter stays
the same. That is why the counters can be compared one by one.

## Results (6 threads, one laptop)

| Run, search time after level building | Original | Change 1 | Changes 1 + 2 |
|---|---|---|---|
| 1 % sample spread evenly | 12.1 s and 11.3 s | 6.0 s and 6.2 s | 3.45 s |
| the heaviest 1 % block (the last one) | 51.2 s | 12.5 s | 7.5 s |
| **the full 16-instruction run** | about 19-20 min, projected from its own samples | 8.2 min | **4.35 min** |

* In every sample, every output line except the clock is identical to the original's.
* The full runs give EXCLUDED, fingerprint 10170580825471857338, the same levels line, and **30 of 30 counters equal** to the recorded
  run in `../task3-double-lilypad/real16/main/MERGED.txt`. Those counters include 417,552,381 collapses, 7,022,080,537 Path 2b
  candidates and 530,446 last-helper calls.

**A 17-instruction run (10 helpers), estimated from samples.** The original program is 5.9 times slower than changes 1 + 2 on the
same 0.1 % sample, and every counter line is identical. Changes 1 + 2 take 325.5 s of search on a 1 % sample, so a full run would take
about 7-9 hours (the original about 40-53 hours). Only the search grows with the sample: level building (about 11 s) is done once.
The run was not made, because Lean already excludes 17 instructions.

## Check it yourself

```
python make_bloom.py        # -> search_bloom.cpp, sha256 9e60a4a45c5084b3...; checks the original's sha256 first
python make_fast.py         # -> search_fast.cpp,  sha256 18b9bd13896f7e93...; checks search_bloom.cpp's sha256 first
g++ -O2 -std=c++17 -pthread -o search_fast search_fast.cpp
./search_fast --nh 9 --dd 6 --require-strong --threads 6 --prune nonsquare --two-helper > my_run.out.txt
python compare_full.py my_run.out.txt
```

The full run takes about 4.5 minutes on 6 threads and less than 2 GiB of memory. `compare_full.py` checks the verdict, the
fingerprint, the levels line and all 30 counters against the recorded run. The scripts are short; read them to see every edit made to
the original.

## Files

| File | What it is |
|---|---|
| `make_bloom.py` -> `search_bloom.cpp` | change 1 (seven small edits of the original) |
| `make_fast.py` -> `search_fast.cpp` | change 2, on top of change 1 (six edits) |
| `compare_full.py` | compares a full run with the recorded run, counter by counter |
| `runs/` | every run's output: `full_fast` and `full_bloom` (the full runs), `pilot100` and `rep_*` (1 % samples), `last_*` (the heaviest block), `nh10_*` (10-helper samples); `.out.txt` is the result, `.err.txt` the progress |
| `SHA256SUMS.txt` | the fingerprints of every file here |

## Who did what

Direction: AiProphet13. The suggestion to cut the work inside the paths came from GPT's review of a related experiment. Claude
(Anthropic) measured the real program, wrote both changes and made the checks. No person has read the changes line by line yet. Their
exactness arguments are written here and in the scripts, and were checked by equal counters on samples and on two full runs.
