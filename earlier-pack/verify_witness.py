#!/usr/bin/env python3
"""verify_witness.py - independent replay of the 23-instruction / 6-register witness of the 60-bit puzzle.

Rules (the puzzle of src/eden_first_hit_input_60bit.txt): registers start as the two starting values (3 and 5);
an instruction [op, i, j, k] with op in + - * / sets register k to register i op register j; division must be exact;
every value must stay in 1 .. limit (10^18); the program is correct when every one of the seven targets has been
produced (or is a starting value). Python 3 standard library only. Exit code 0 = witness valid.

usage: python verify_witness.py [witness.json] [puzzle.txt]
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_puzzle(path):
    t = Path(path).read_text().split()
    pid, lim, ns, nt = t[0], int(t[1]), int(t[2]), int(t[3])
    nums = [int(x) for x in t[4:]]
    assert len(nums) == ns + nt, "puzzle line has the wrong number of values"
    return pid, lim, nums[:ns], nums[ns:]


def replay(starts, targets, limit, regs_n, program):
    """returns (ok, reason, info)"""
    if len(starts) > regs_n:
        return False, "more starting values than registers", {}
    regs = [None] * regs_n
    regs[:len(starts)] = starts
    seen = {v: 0 for v in starts}          # value -> instruction number that produced it (0 = starting value)
    for n, ins in enumerate(program, start=1):
        if not (isinstance(ins, list) and len(ins) == 4):
            return False, "instruction %d is not [op, i, j, k]" % n, {}
        op, i, j, k = ins
        if op not in ("+", "-", "*", "/"):
            return False, "instruction %d: unknown operation %r" % (n, op), {}
        if not all(type(r) is int and 0 <= r < regs_n for r in (i, j, k)):
            return False, "instruction %d: register out of range" % n, {}
        a, b = regs[i], regs[j]
        if a is None or b is None:
            return False, "instruction %d reads an empty register" % n, {}
        if op == "+":
            v = a + b
        elif op == "-":
            v = a - b
        elif op == "*":
            v = a * b
        else:
            if b == 0 or a % b != 0:
                return False, "instruction %d: division is not exact" % n, {}
            v = a // b
        if not 1 <= v <= limit:
            return False, "instruction %d: value %d outside 1..%d" % (n, v, limit), {}
        regs[k] = v
        seen.setdefault(v, n)
    missing = [t for t in targets if t not in seen]
    if missing:
        return False, "targets not produced: %s" % missing, {}
    first_target_step = min(seen[t] for t in targets)
    return True, "ok", {"instructions": len(program), "registers": regs_n, "first_target_step": first_target_step,
                        "last_target_step": max(seen[t] for t in targets)}


def main():
    wit = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "witness" / "elf_record_register_schedule.json"
    puz = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "src" / "eden_first_hit_input_60bit.txt"
    pid, limit, starts, targets = load_puzzle(puz)
    w = json.loads(wit.read_text())
    ok, why, info = replay(starts, targets, limit, w["registers"], w["program"])
    print("puzzle %s: starts %s, %d targets, limit %d" % (pid, starts, len(targets), limit))
    print("witness: %s" % ("VALID " + json.dumps(info) if ok else "INVALID: " + why))
    if ok:
        # consistency with the exact first-hit search (no target can appear before instruction 7)
        print("first target produced at instruction %d (the exact first-hit search says: not before 7): %s"
              % (info["first_target_step"], "consistent" if info["first_target_step"] >= 7 else "CONTRADICTION"))
        ok = info["first_target_step"] >= 7
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
