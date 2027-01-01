"""Make search_bloom.cpp from ../task3-double-lilypad/eden_record_bound_double_lilypad.cpp: in the S2 collapse, a 4096-bit filter of every value one instruction from K
(two bits per value, built once per collapsed set, no sorting) answers "is h one instruction from K?" with a sure NO for almost
every first helper; only when both bits are set does the program run its original exact check direct(K, h).

Why it is exact: the filter receives x + y, y - x, x * y and exact y / x for every pair x <= y of K (x = y included), which are all
the ways direct(K, h) can be true for a value h in 1..lim. So a clear bit means direct(K, h) is false; a set bit leads to the
original check. The beta loop keeps only first helpers whose original checks pass, in the same sorted order, so the same pairs are
tried in the same order and every counter stays the same. Checked by running both programs on the same slices."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
src = (HERE.parent / "task3-double-lilypad" / "eden_record_bound_double_lilypad.cpp").read_bytes().decode("utf-8")
if hashlib.sha256(src.encode("utf-8")).hexdigest() != "f3db9b7085f5580b7609c143a78786444eed82e757bd17d95dbe8396bded0738":
    sys.exit("the original search program is not the reviewed one (sha256 differs)")
EDITS = [
    ("struct WS { std::vector<U> H, B, A, C, nx2, nxs[MAXD], Ag[MAXG], Bg[MAXG], U1, U2, I1, done; };",
     "struct WS { std::vector<U> H, B, A, C, nx2, nxs[MAXD], Ag[MAXG], Bg[MAXG], U1, U2, I1, done; uint64_t bl[64]; };"),
    ("static void try_first(const St& K, U h, bool term_hits, bool mid_hits, Counters& c, WS& w) {",
     "// a 4096-bit filter of next(K): two bits per value; a clear bit is a sure 'not one instruction from K'\n"
     "static inline unsigned bh1(U h) { return (unsigned)((h * 0x9E3779B97F4A7C15ULL) >> 52); }\n"
     "static inline unsigned bh2(U h) { return (unsigned)(((h ^ (h >> 29)) * 0xBF58476D1CE4E5B9ULL) >> 52); }\n"
     "static inline void bloom_build(const St& K, uint64_t* bl) {\n"
     "    std::memset(bl, 0, 64 * sizeof(uint64_t));\n"
     "    auto put = [&](U x) { const unsigned a = bh1(x), b = bh2(x); bl[a >> 6] |= 1ULL << (a & 63); bl[b >> 6] |= 1ULL << (b & 63); };\n"
     "    for (int i = 0; i < K.n; i++) for (int j = i; j < K.n; j++) {\n"
     "        const U x = K.v[i], y = K.v[j];\n"
     "        if (x <= I.lim - y) put(x + y);\n"
     "        if (y > x) put(y - x);\n"
     "        if (x <= I.lim / y) put(x * y);\n"
     "        if (y % x == 0) put(y / x);\n"
     "    }\n"
     "}\n"
     "static inline bool bloom_may(const uint64_t* bl, U h) {\n"
     "    const unsigned a = bh1(h), b = bh2(h);\n"
     "    return ((bl[a >> 6] >> (a & 63)) & 1) && ((bl[b >> 6] >> (b & 63)) & 1);\n"
     "}\n"
     "static inline bool one_from_K(const St& K, const uint64_t* bl, U h) { return bloom_may(bl, h) && direct(K.v, K.n, h); }\n"
     "// inv_forms over A = K, keeping only h that pass the original checks AND are one instruction from K\n"
     "static inline void inv_forms_next(U t, const St& K, U bound, const uint64_t* bl, std::vector<U>& out) {\n"
     "    auto add = [&](U h) { if (h >= 1 && h <= bound && bloom_may(bl, h) && tindex(h) < 0 && !hasv(K.v, K.n, h) && direct(K.v, K.n, h)) out.push_back(h); };\n"
     "    if (!(t & 1)) add(t / 2);                                    // t = h + h\n"
     "    { U q = isqrt_floor(t); if (q * q == t) add(q); }            // t = h * h\n"
     "    for (int i = 0; i < K.n; i++) {\n"
     "        U x = K.v[i];\n"
     "        if (t > x) add(t - x);                                   // t = h + x\n"
     "        if (x > t) add(x - t);                                   // t = x - h\n"
     "        if (x <= I.lim - t) add(t + x);                          // t = h - x\n"
     "        if (t % x == 0) add(t / x);                              // t = h * x\n"
     "        if (x % t == 0) add(x / t);                              // t = x / h\n"
     "        if (x <= I.lim / t) add(t * x);                          // t = h / x\n"
     "    }\n"
     "}\n"
     "static void try_first(const St& K, U h, bool term_hits, bool mid_hits, Counters& c, WS& w) {"),
    ("    const U M = K.v[K.n - 1], b1 = step_bound(M), b2 = step_bound(b1);\n",
     "    const U M = K.v[K.n - 1], b1 = step_bound(M), b2 = step_bound(b1);\n"
     "    bloom_build(K, w.bl);                                       // shared: one filter of next(K) for every path of this set\n"),
    ("    for (U h1 : w.U1) {\n        if (!direct(K.v, K.n, h1)) continue;\n",
     "    for (U h1 : w.U1) {\n        if (!one_from_K(K, w.bl, h1)) continue;\n"),
    ("        if (std::binary_search(w.done.begin(), w.done.end(), h1)) continue;\n        if (!direct(K.v, K.n, h1)) continue;\n",
     "        if (std::binary_search(w.done.begin(), w.done.end(), h1)) continue;\n        if (!one_from_K(K, w.bl, h1)) continue;\n"),
    ("        if (h2 <= b1 && direct(K.v, K.n, h2)) {                // (alpha) h2 is one instruction from K: use it first\n",
     "        if (h2 <= b1 && one_from_K(K, w.bl, h2)) {             // (alpha) h2 is one instruction from K: use it first\n"),
    ("        inv_forms(h2, K.v, K.n, b1, K, w.I1);\n        sort_unique(w.I1);\n        for (U h1 : w.I1) {\n            if (h1 == h2 || !direct(K.v, K.n, h1)) continue;\n",
     "        inv_forms_next(h2, K, b1, w.bl, w.I1);                 // the same forms, kept only when h1 is one instruction from K\n        sort_unique(w.I1);\n"
     "        for (U h1 : w.I1) {\n            if (h1 == h2) continue;\n"),
]
for old, new in EDITS:
    if src.count(old) != 1:
        sys.exit("found %d times: %r" % (src.count(old), old[:90]))
    src = src.replace(old, new)
(HERE / "search_bloom.cpp").write_bytes(src.encode("utf-8"))
print("search_bloom.cpp written: %d edits, sha256 %s" % (len(EDITS), hashlib.sha256(src.encode("utf-8")).hexdigest()))
