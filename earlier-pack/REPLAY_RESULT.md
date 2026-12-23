# REPLAY_RESULT (60-bit record checks)

Run folder: `<OUT_DIR>`

Wall time (s): {'build': 1.2, 'eden_first_hit_all': 0.4, 'eden_record_bound': 0.6, 'eden_record_bound14_cluster': 29.9}

| check | result | detail |
|---|---|---|
| 0 sha256 of 9 files vs MANIFEST.sha256 | PASS | mismatches=0 |
| 1 witness: 23 instructions, 6 registers, all seven targets, first target at step >= 7 | PASS | witness: VALID {"instructions": 23, "registers": 6, "first_target_step": 9, "last_target_step": 23} |
| 2 g++ -O3 -std=c++17 -static (3 programs) | PASS |  |
| 3 eden_first_hit_all: first target cannot appear before instruction 7 (exact), so L >= 13 | PASS | 1 lines equal to expected/eden_first_hit_all.60bit.expected.txt, 0.4 s |
| 3 eden_record_bound: no 13-instruction witness exists (relaxed model) | PASS | 7 lines equal to expected/eden_record_bound.expected.txt, 0.6 s |
| 3 eden_record_bound14_cluster: no 14-instruction witness exists (relaxed model) | PASS | 7 lines equal to expected/eden_record_bound14_cluster.expected.txt, 29.9 s |

Totals: {'PASS': 6}
