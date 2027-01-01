"""Make search_fast.cpp from search_bloom.cpp: the forcing check and the inverse sets of the S2 collapse reuse work done once for the
PARENT set (depth NH-3), because every child is the parent plus one new helper h (a collapsed child has no hit, so its closure added
nothing).

Why it is exact:
  forcing   direct(A_g(child), t) is true exactly when a pair WITHOUT h gives t (the parent's A_g: checked once per parent) or a pair
            WITH h gives t (direct_using on the parent's A_g, plus h + h, h * h and h / h).
  inverse   the inverse set over A_g(child) = A_g(parent) + {h} is the parent's forms (computed once, kept up to the limit, without the
            parent's values and targets) cut at the child's bound b2, minus h itself (h is in the child), plus the six forms that use h
            as the value x. The result is sorted and unique, as before.
The shortcut is used only when the parent data are fresh (set by expand at depth NH-3 just before the child is processed, and cleared
at the first use); anywhere else the original code runs. Checked by equal counters on samples and the full run."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
src = (HERE / "search_bloom.cpp").read_bytes().decode("utf-8")
if hashlib.sha256(src.encode("utf-8")).hexdigest() != "9e60a4a45c5084b32a7a97f85074d7a443ec0ec023ddffb94d41411e6b764664":
    sys.exit("search_bloom.cpp is not the verified filter version")
EDITS = [
    ("U1, U2, I1, done; uint64_t bl[64]; };",
     "U1, U2, I1, done; uint64_t bl[64];\n"
     "           bool par_ok = false; U par_h = 0; bool par_free[MAXG]; std::vector<U> par_A[MAXG], par_B[MAXG]; };"),
    # parent preparation and the helpers, placed before expand
    ("static void process(const St& K, int depth, bool term_hits, bool mid_hits, Counters& c, WS& w);\n\n// one helper chosen by full enumeration",
     "static void process(const St& K, int depth, bool term_hits, bool mid_hits, Counters& c, WS& w);\n\n"
     "// parent data for the children's S2 collapse: A_g of the parent, a free hit among its own pairs, and its inverse forms (up to lim)\n"
     "static void parent_prep(const St& K, WS& w) {\n"
     "    for (int g = 0; g < I.ng; g++) {\n"
     "        const unsigned mask = I.GM[g];\n"
     "        std::vector<U>& A = w.par_A[g];\n"
     "        A.assign(K.v, K.v + K.n);\n"
     "        for (int j = 0; j < I.nt; j++) if (!((mask >> j) & 1)) A.push_back(I.T[j]);\n"
     "        std::sort(A.begin(), A.end());\n"
     "        bool fr = false;\n"
     "        for (int j = 0; j < I.nt && !fr; j++) if ((mask >> j) & 1) fr = direct(A.data(), (int)A.size(), I.T[j]);\n"
     "        w.par_free[g] = fr;\n"
     "        std::vector<U>& B = w.par_B[g];\n"
     "        B.clear();\n"
     "        for (int j = 0; j < I.nt; j++) if ((mask >> j) & 1) inv_forms(I.T[j], A.data(), (int)A.size(), I.lim, K, B);\n"
     "        sort_unique(B);\n"
     "    }\n"
     "}\n"
     "// t from a pair that uses the new helper h: h op y with y in a (a does not hold h), or h + h, h * h, h / h\n"
     "static inline bool direct_with_new(const U* a, int n, U h, U t) {\n"
     "    if (direct_using(a, n, h, t)) return true;\n"
     "    if (!(t & 1) && t / 2 == h) return true;\n"
     "    if (h <= I.lim / h && h * h == t) return true;\n"
     "    return t == 1;\n"
     "}\n"
     "// the six inverse forms of target t that use one value x\n"
     "static inline void inv_forms_x(U t, U x, U bound, const St& K, std::vector<U>& out) {\n"
     "    auto add = [&](U h) { if (h >= 1 && h <= bound && tindex(h) < 0 && !hasv(K.v, K.n, h)) out.push_back(h); };\n"
     "    if (t > x) add(t - x);\n"
     "    if (x > t) add(x - t);\n"
     "    if (x <= I.lim - t) add(t + x);\n"
     "    if (t % x == 0) add(t / x);\n"
     "    if (x % t == 0) add(x / t);\n"
     "    if (x <= I.lim / t) add(t * x);\n"
     "}\n\n// one helper chosen by full enumeration"),
    # expand: prepare the parent at depth NH-3 and hand the new helper to the child
    ("    std::vector<U>& nx = w.nxs[depth];\n    next_vec(K, nx);\n",
     "    std::vector<U>& nx = w.nxs[depth];\n    next_vec(K, nx);\n"
     "    const bool par = OPT_TWO && depth == I.NH - 3 && K.hits == 0 && I.ng >= 3;\n"
     "    if (par) parent_prep(K, w);\n"),
    ("        process(K1, depth + 1, term_hits, mid_hits || (K1.hits != 0), c, w);\n        if (stop_now()) return;\n",
     "        w.par_ok = par && K1.hits == 0; w.par_h = h;\n"
     "        process(K1, depth + 1, term_hits, mid_hits || (K1.hits != 0), c, w);\n"
     "        w.par_ok = false;\n"
     "        if (stop_now()) return;\n"),
    # two_helper: forcing from the parent
    ("    bool collapse = K.hits == 0 && I.ng >= 3;\n    if (collapse)\n        for (int g = 0; g < I.ng && collapse; g++) {\n",
     "    const bool use_par = w.par_ok && depth == I.NH - 2 && K.hits == 0;   // the parent data are fresh: K = parent + {par_h}\n"
     "    w.par_ok = false;\n"
     "    bool collapse = K.hits == 0 && I.ng >= 3;\n"
     "    if (collapse && use_par) {\n"
     "        for (int g = 0; g < I.ng && collapse; g++) {\n"
     "            if (w.par_free[g]) { collapse = false; break; }\n"
     "            const std::vector<U>& A = w.par_A[g];\n"
     "            const unsigned mask = I.GM[g];\n"
     "            for (int j = 0; j < I.nt; j++) if (((mask >> j) & 1) && direct_with_new(A.data(), (int)A.size(), w.par_h, I.T[j])) { collapse = false; break; }\n"
     "        }\n"
     "    } else if (collapse)\n        for (int g = 0; g < I.ng && collapse; g++) {\n"),
    # two_helper: inverse sets from the parent
    ("    for (int g = 0; g < I.ng; g++) {\n        std::vector<U>& B = w.Bg[g];\n        B.clear();\n"
     "        for (int j = 0; j < I.nt; j++) if ((I.GM[g] >> j) & 1) inv_forms(I.T[j], w.Ag[g].data(), (int)w.Ag[g].size(), b2, K, B);\n"
     "        sort_unique(B);\n    }\n",
     "    for (int g = 0; g < I.ng; g++) {\n        std::vector<U>& B = w.Bg[g];\n"
     "        if (use_par) {                                              // the parent's forms cut at b2, minus par_h, plus the forms with x = par_h\n"
     "            const std::vector<U>& P = w.par_B[g];\n"
     "            B.assign(P.begin(), std::upper_bound(P.begin(), P.end(), b2));\n"
     "            auto it = std::lower_bound(B.begin(), B.end(), w.par_h);\n"
     "            if (it != B.end() && *it == w.par_h) B.erase(it);\n"
     "            const size_t old = B.size();\n"
     "            for (int j = 0; j < I.nt; j++) if ((I.GM[g] >> j) & 1) inv_forms_x(I.T[j], w.par_h, b2, K, B);\n"
     "            if (B.size() > old) {\n"
     "                std::sort(B.begin() + old, B.end());\n"
     "                std::inplace_merge(B.begin(), B.begin() + old, B.end());\n"
     "                B.erase(std::unique(B.begin(), B.end()), B.end());\n"
     "            }\n"
     "            continue;\n"
     "        }\n"
     "        B.clear();\n"
     "        for (int j = 0; j < I.nt; j++) if ((I.GM[g] >> j) & 1) inv_forms(I.T[j], w.Ag[g].data(), (int)w.Ag[g].size(), b2, K, B);\n"
     "        sort_unique(B);\n    }\n"),
]
for old, new in EDITS:
    if src.count(old) != 1:
        sys.exit("found %d times: %r" % (src.count(old), old[:90]))
    src = src.replace(old, new)
(HERE / "search_fast.cpp").write_bytes(src.encode("utf-8"))
print("search_fast.cpp written: %d edits, sha256 %s" % (len(EDITS), hashlib.sha256(src.encode("utf-8")).hexdigest()))
