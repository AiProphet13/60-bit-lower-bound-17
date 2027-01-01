// eden_record_bound_double_lilypad.cpp  (v3, 2026-12-23, lab, computer-assisted; NOT a machine-checked proof)
//
// Exact decision, in the unlimited-register ("relaxed") model, of:
//     is there a program that produces ALL targets with at most NH helper instructions?
// Same search as ../task1/eden_record_bound15_lilypad.cpp (the reviewed v2; arguments L1-L5 in ../task1/PROOF-SKETCH.md),
// plus (arguments in LEMMAS-V3.md):
//   S1  --prune nonsquare : when no target is a perfect square, a target-free set with r >= 1 helpers left needs
//                           M^(2^(r-1)) >= G_ns  (G_ns = ceil(cbrt(Tmin)), or min(ceil(cbrt(min Top)), ceil(cbrt(Tmin))^2)
//                           when no lower target divides a top target and min(Top) > 2 max(Low)).
//   S2  --two-helper      : with exactly two helpers left, no target present and at least three groups that are all forcing,
//                           the last TWO helpers are found by three exact paths instead of enumerating the first of them.
//                           If the hypothesis fails the program enumerates as before.
//   streaming             : levels 0..DD are stored and deduplicated; every deeper level is expanded inside the worker
//                           threads and never stored (DD may be NH-1, NH-2, NH-3, NH-4). Default DD: NH-2 up to NH = 8,
//                           and 6 for NH = 9 and 10, so that level 7 is never stored by default.
//   --max-states N        : memory guard (default 40,000,000): if a stored level would hold more sets the program stops
//                           with exit code 3 and no verdict.
//   --range A B           : process only terminal sets A..B-1 (resumable slices; the verdict of a slice is PARTIAL_NO_CLAIM)
//   --weighted            : also print every counter weighted by the number of ways each terminal set is reached
//                           (must equal the plain counters of a run with DD one smaller: an exact cross-check)
//
// Build:  g++ -O3 -std=c++17 -static -pthread -o eden_record_bound_double_lilypad.exe eden_record_bound_double_lilypad.cpp
// Usage:  ...exe [--file INSTANCES] [--nh N] [--threads N] [--prune nonsquare|strong|weak|none] [--two-helper] [--dd D]
//                [--no-bound-filter] [--all] [--list-case K] [--pilot F] [--range A B] [--only-terminal v1,v2,..]
//                [--weighted] [--check-close] [--require-strong] [--max-states N] [--quiet]
//   instance line:  <id> <lim> <NH> <ns> <nt> <starts...> <targets...> [G <ng> <size_1> .. <size_ng>]
//   (group sizes count targets from the LARGEST down; default 2,2,3 for seven targets, otherwise one group)
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <iterator>
#include <mutex>
#include <sstream>
#include <string>
#include <thread>
#include <unordered_map>
#include <vector>

using U = uint64_t;
typedef unsigned __int128 U128;
#define MUST(x) do { if (!(x)) { std::cerr << "FAIL " #x << " (line " << __LINE__ << ")" << std::endl; std::abort(); } } while (0)

static const int MAXV = 20, MAXT = 12, MAXS = 4, MAXG = 6, MAXD = 16;

struct Inst {
    std::string id;
    U lim = 0;
    int NH = 0, ns = 0, nt = 0, ng = 0;
    U S[MAXS];
    U T[MAXT];
    unsigned GM[MAXG];
    unsigned FULL = 0;
    U G = 0;             // weak / strong threshold:  M^(2^r) >= G
    bool strong_ok = false;
    U Gns = 0;           // non-square threshold:     M^(2^(r-1)) >= Gns
    bool ns_ok = false, ns_strong = false;
};
static Inst I;
static std::vector<std::pair<U, U>> PAIRS;     // S2 path 2a: pairs a > b with two different operations giving targets of two different groups

// options
static int OPT_THREADS = 0, OPT_DD = -1, OPT_PILOT = 0, OPT_LISTCASE = -1;
static int OPT_PRUNE = 2;               // 3 nonsquare, 2 strong, 1 weak, 0 none
static bool OPT_BOUND = true, OPT_ALL = false, OPT_CHECKCLOSE = false, OPT_REQSTRONG = false, OPT_QUIET = false, OPT_TWO = false, OPT_WEIGHTED = false;
static long long OPT_RA = -1, OPT_RB = -1;
static long long OPT_MAXSTATES = 40000000;      // memory guard: a stored level may not hold more sets than this (the program stops, it never guesses)
static std::vector<U> OPT_ONLY;

struct St { int n; unsigned hits; U v[MAXV]; };

static inline bool hasv(const U* a, int n, U x) {
    int lo = 0, hi = n;
    while (lo < hi) { int mid = (lo + hi) >> 1; if (a[mid] < x) lo = mid + 1; else hi = mid; }
    return lo < n && a[lo] == x;
}
static inline int tindex(U x) {
    int lo = 0, hi = I.nt;
    while (lo < hi) { int mid = (lo + hi) >> 1; if (I.T[mid] < x) lo = mid + 1; else hi = mid; }
    return (lo < I.nt && I.T[lo] == x) ? lo : -1;
}
// is t computable by ONE instruction from the sorted set a[0..n)?   (1 <= t <= lim)
static inline bool direct(const U* a, int n, U t) {
    const U limdiv = I.lim / t, limsub = I.lim - t;
    for (int i = 0; i < n; i++) {
        U x = a[i];
        if (t > x && hasv(a, n, t - x)) return true;           // t = x + (t - x)
        if (x <= limsub && hasv(a, n, t + x)) return true;     // t = (t + x) - x
        if (t % x == 0 && hasv(a, n, t / x)) return true;      // t = x * (t / x)
        if (x <= limdiv && hasv(a, n, t * x)) return true;     // t = (t * x) / x
    }
    return false;
}
// is t computable by ONE instruction from a[0..n) with h (a member of a) as one of the two operands?
static inline bool direct_using(const U* a, int n, U h, U t) {
    if (t > h && hasv(a, n, t - h)) return true;                // t = h + y
    if (h <= I.lim - t && hasv(a, n, t + h)) return true;       // t = y - h
    if (h > t && hasv(a, n, h - t)) return true;                // t = h - y
    if (t % h == 0 && hasv(a, n, t / h)) return true;           // t = h * y
    if (h % t == 0 && hasv(a, n, h / t)) return true;           // t = h / y
    if (h <= I.lim / t && hasv(a, n, t * h)) return true;       // t = y / h
    return false;
}
static inline void ins(St& K, U x) {
    MUST(K.n < MAXV);
    int p = K.n;
    while (p > 0 && K.v[p - 1] > x) { K.v[p] = K.v[p - 1]; --p; }
    MUST(p == 0 || K.v[p - 1] != x);
    K.v[p] = x; K.n++;
}
// add every target that is computable, until nothing changes
static inline void close_all(St& K) {
    bool ch = true;
    while (ch && K.hits != I.FULL) {
        ch = false;
        for (int j = 0; j < I.nt; j++)
            if (!((K.hits >> j) & 1) && direct(K.v, K.n, I.T[j])) { ins(K, I.T[j]); K.hits |= 1u << j; ch = true; }
    }
}
// same result as close_all when K was closed before h was inserted: a new hit must first use h
static inline void close_after_add(St& K, U h) {
    if (K.hits == I.FULL) return;
    unsigned add = 0;
    for (int j = 0; j < I.nt; j++)
        if (!((K.hits >> j) & 1) && direct_using(K.v, K.n, h, I.T[j])) add |= 1u << j;
    if (!add) return;
    for (int j = 0; j < I.nt; j++) if ((add >> j) & 1) { ins(K, I.T[j]); K.hits |= 1u << j; }
    close_all(K);
}
// every NEW non-target value one instruction away from K (sorted, unique)
static inline void next_vec(const St& K, std::vector<U>& out) {
    out.clear();
    auto add = [&](U x) { if (x >= 1 && x <= I.lim && tindex(x) < 0 && !hasv(K.v, K.n, x)) out.push_back(x); };
    for (int i = 0; i < K.n; i++) for (int j = i; j < K.n; j++) {
        U x = K.v[i], y = K.v[j];
        add(x + y);
        add(y - x);
        if (x <= I.lim / y) add(x * y);
        if (y % x == 0) add(y / x);
    }
    std::sort(out.begin(), out.end());
    out.erase(std::unique(out.begin(), out.end()), out.end());
}
static inline U isqrt_floor(U t) {
    U q = (U)std::sqrt((long double)t);
    while (q * q > t) q--;
    while ((q + 1) * (q + 1) <= t) q++;
    return q;
}
static inline U isqrt_ceil(U t) { U q = isqrt_floor(t); return q * q == t ? q : q + 1; }
static inline U icbrt_ceil(U t) {          // t <= 2e18, so the root is at most 1259922 and its cube fits
    U q = (U)std::cbrt((long double)t);
    while (q * q * q > t) q--;
    while ((q + 1) * (q + 1) * (q + 1) <= t) q++;
    return q * q * q == t ? q : q + 1;
}
static U128 isqrt128(U128 n) {
    if (n == 0) return 0;
    U128 q = (U128)std::sqrt((long double)n);
    while (q * q > n) q--;
    while ((q + 1) * (q + 1) <= n) q++;
    return q;
}
// the largest value one instruction can make from a set whose largest value is M
static inline U step_bound(U M) { return (M > 4294967295ULL) ? I.lim : std::min(I.lim, std::max(M * M, 2 * M)); }

// may a target-free set with largest value M, after d helpers, still lead to a solution?
static inline bool growth_ok(U M, int d) {
    if (OPT_PRUNE == 0) return true;
    const int r = I.NH - d;
    MUST(r >= 0);
    U G; int e;
    if (OPT_PRUNE == 3 && I.ns_ok) { if (r == 0) return true; G = I.Gns; e = r - 1; }   // S1:  M^(2^(r-1)) >= Gns
    else { G = I.G; e = r; }                                                           // L4:  M^(2^r) >= G
    U m = M;
    for (int i = 0; i < e; i++) {
        if (m >= G) return true;
        if (m > 4294967295ULL) return true;      // m*m >= 2^64 > lim >= G
        m = m * m;
    }
    return m >= G;
}

// ---- counters (one flat array so that they can be subtracted and weighted) ----
enum { TERM, LASTC, DEAD, UNF, CAND, DIROK, PART, CLOSECHK, K1A, K1B, K1C, FULL0, FULL1, FULL2, FULL3, THC, THF, P1TRY, P2ATRY,
       P2BCAND, P2BALPHA, P2BBETA, HITP1, HITP2A, HITP2BA, HITP2BB, PRELASTHIT, TERMHIT, NF };
static const char* CNAME[NF] = {"terminals", "last_helper_calls", "dead_by_groups", "unforced", "candidates", "one_step_ok", "partial_hits", "close_checks",
    "k1_case1", "k1_case2", "k1_case3", "full_early", "full_case1", "full_case2", "full_case3", "collapsed", "not_collapsed", "path1_tried", "path2a_tried",
    "path2b_candidates", "path2b_alpha_tried", "path2b_beta_tried", "hits_path1", "hits_path2a", "hits_path2b_alpha", "hits_path2b_beta", "prelast_states_with_hit", "terminals_with_hit"};
struct Counters {
    U f[NF + 2 * MAXD];
    Counters() { std::memset(f, 0, sizeof f); }
    U& gen(int d) { return f[NF + d]; }
    U& skip(int d) { return f[NF + MAXD + d]; }
    U fullsum() const { return f[FULL0] + f[FULL1] + f[FULL2] + f[FULL3]; }
    void add(const Counters& o) { for (int i = 0; i < NF + 2 * MAXD; i++) f[i] += o.f[i]; }
    void addmul(const Counters& a, const Counters& b, U m) { for (int i = 0; i < NF + 2 * MAXD; i++) f[i] += m * (a.f[i] - b.f[i]); }   // += m * (a - b)
};
struct WS { std::vector<U> H, B, A, C, nx2, nxs[MAXD], Ag[MAXG], Bg[MAXG], U1, U2, I1, done; uint64_t bl[64];
           bool par_ok = false; U par_h = 0; bool par_free[MAXG]; std::vector<U> par_A[MAXG], par_B[MAXG]; };

static std::mutex g_mu;
static std::atomic<bool> g_found(false);
struct Wit { St L; int ptype; };
static std::vector<Wit> g_wits;
static const size_t WIT_CAP = 200;
static inline bool stop_now() { return !OPT_ALL && g_found.load(std::memory_order_relaxed); }

static void record_hit(const St& L, int ptype, Counters& c) {
    c.f[FULL0 + ptype]++;
    std::lock_guard<std::mutex> lk(g_mu);
    if (g_wits.size() < WIT_CAP && (OPT_LISTCASE < 0 || ptype == OPT_LISTCASE)) g_wits.push_back({L, ptype});
    g_found.store(true);
}
// insert h into a CLOSED set and close again (optionally cross-checking the shortcut against the plain closure)
static inline void closure_step(St& K1, U h, Counters& c) {
    if (OPT_CHECKCLOSE) {
        St K2 = K1; close_all(K2); close_after_add(K1, h);
        MUST(K1.n == K2.n && K1.hits == K2.hits && std::memcmp(K1.v, K2.v, 8 * K1.n) == 0);
        c.f[CLOSECHK]++;
    } else close_after_add(K1, h);
}

// LAST helper for the closed set K (exact; L3).  ptype = path label for the report.   [unchanged from the reviewed v2]
static void last_helper(const St& K, int ptype, Counters& c, WS& w) {
    c.f[LASTC]++;
    const U M = K.v[K.n - 1];
    U bound = I.lim;
    if (OPT_BOUND && M <= 4294967295ULL) bound = std::min(I.lim, std::max(M * M, 2 * M));
    bool init = false;
    w.H.clear();
    for (int g = 0; g < I.ng; g++) {
        const unsigned mask = I.GM[g];
        if (K.hits & mask) continue;                       // this group already has a hit: no constraint from it
        // A = K plus every not-yet-hit target outside the group (given for free)
        w.A.assign(K.v, K.v + K.n);
        for (int j = 0; j < I.nt; j++) if (!((mask >> j) & 1) && !((K.hits >> j) & 1)) w.A.push_back(I.T[j]);
        std::sort(w.A.begin(), w.A.end());
        const int an = (int)w.A.size();
        bool freehit = false;
        for (int j = 0; j < I.nt && !freehit; j++) if ((mask >> j) & 1) freehit = direct(w.A.data(), an, I.T[j]);
        if (freehit) continue;
        // inverse-operand set: every h with  t = h op x,  x op h  or  h op h  for a target t of the group, x in A
        w.B.clear();
        auto add = [&](U h) { if (h >= 1 && h <= bound && tindex(h) < 0 && !hasv(K.v, K.n, h)) w.B.push_back(h); };
        for (int j = 0; j < I.nt; j++) if ((mask >> j) & 1) {
            const U t = I.T[j];
            if (!(t & 1)) add(t / 2);                                        // t = h + h
            { U q = isqrt_floor(t); if (q * q == t) add(q); }                // t = h * h
            for (int i = 0; i < an; i++) {
                U x = w.A[i];
                if (t > x) add(t - x);                                       // t = h + x
                if (x > t) add(x - t);                                       // t = x - h
                if (x <= I.lim - t) add(t + x);                              // t = h - x
                if (t % x == 0) add(t / x);                                  // t = h * x
                if (x % t == 0) add(x / t);                                  // t = x / h
                if (x <= I.lim / t) add(t * x);                              // t = h / x
            }
        }
        std::sort(w.B.begin(), w.B.end());
        w.B.erase(std::unique(w.B.begin(), w.B.end()), w.B.end());
        if (!init) { w.H = w.B; init = true; }
        else {
            w.C.clear();
            std::set_intersection(w.H.begin(), w.H.end(), w.B.begin(), w.B.end(), std::back_inserter(w.C));
            w.H.swap(w.C);
        }
        if (w.H.empty()) { c.f[DEAD]++; return; }
    }
    if (!init) { c.f[UNF]++; next_vec(K, w.nx2); w.H = w.nx2; }
    c.f[CAND] += w.H.size();
    for (U h : w.H) {
        if (!direct(K.v, K.n, h)) continue;
        c.f[DIROK]++;
        St L = K; ins(L, h); close_all(L);
        if (L.hits != K.hits) c.f[PART]++;
        if (L.hits == I.FULL) { record_hit(L, ptype, c); if (!OPT_ALL) return; }
    }
}

// every h in [1, bound], not in K, not a target, with  t = h op x,  x op h (x in A)  or  h op h
static inline void inv_forms(U t, const U* A, int an, U bound, const St& K, std::vector<U>& out) {
    auto add = [&](U h) { if (h >= 1 && h <= bound && tindex(h) < 0 && !hasv(K.v, K.n, h)) out.push_back(h); };
    if (!(t & 1)) add(t / 2);                                    // t = h + h
    { U q = isqrt_floor(t); if (q * q == t) add(q); }            // t = h * h
    for (int i = 0; i < an; i++) {
        U x = A[i];
        if (t > x) add(t - x);                                   // t = h + x
        if (x > t) add(x - t);                                   // t = x - h
        if (x <= I.lim - t) add(t + x);                          // t = h - x
        if (t % x == 0) add(t / x);                              // t = h * x
        if (x % t == 0) add(x / t);                              // t = x / h
        if (x <= I.lim / t) add(t * x);                          // t = h / x
    }
}
static inline void sort_unique(std::vector<U>& v) { std::sort(v.begin(), v.end()); v.erase(std::unique(v.begin(), v.end()), v.end()); }

static void process(const St& K, int depth, bool term_hits, bool mid_hits, Counters& c, WS& w);

// parent data for the children's S2 collapse: A_g of the parent, a free hit among its own pairs, and its inverse forms (up to lim)
static void parent_prep(const St& K, WS& w) {
    for (int g = 0; g < I.ng; g++) {
        const unsigned mask = I.GM[g];
        std::vector<U>& A = w.par_A[g];
        A.assign(K.v, K.v + K.n);
        for (int j = 0; j < I.nt; j++) if (!((mask >> j) & 1)) A.push_back(I.T[j]);
        std::sort(A.begin(), A.end());
        bool fr = false;
        for (int j = 0; j < I.nt && !fr; j++) if ((mask >> j) & 1) fr = direct(A.data(), (int)A.size(), I.T[j]);
        w.par_free[g] = fr;
        std::vector<U>& B = w.par_B[g];
        B.clear();
        for (int j = 0; j < I.nt; j++) if ((mask >> j) & 1) inv_forms(I.T[j], A.data(), (int)A.size(), I.lim, K, B);
        sort_unique(B);
    }
}
// t from a pair that uses the new helper h: h op y with y in a (a does not hold h), or h + h, h * h, h / h
static inline bool direct_with_new(const U* a, int n, U h, U t) {
    if (direct_using(a, n, h, t)) return true;
    if (!(t & 1) && t / 2 == h) return true;
    if (h <= I.lim / h && h * h == t) return true;
    return t == 1;
}
// the six inverse forms of target t that use one value x
static inline void inv_forms_x(U t, U x, U bound, const St& K, std::vector<U>& out) {
    auto add = [&](U h) { if (h >= 1 && h <= bound && tindex(h) < 0 && !hasv(K.v, K.n, h)) out.push_back(h); };
    if (t > x) add(t - x);
    if (x > t) add(x - t);
    if (x <= I.lim - t) add(t + x);
    if (t % x == 0) add(t / x);
    if (x % t == 0) add(x / t);
    if (x <= I.lim / t) add(t * x);
}

// one helper chosen by full enumeration: every h in next(K)
static void expand(const St& K, int depth, bool term_hits, bool mid_hits, Counters& c, WS& w) {
    MUST(depth >= 0 && depth + 1 < MAXD);
    std::vector<U>& nx = w.nxs[depth];
    next_vec(K, nx);
    const bool par = OPT_TWO && depth == I.NH - 3 && K.hits == 0 && I.ng >= 3;
    if (par) parent_prep(K, w);
    for (size_t q = 0; q < nx.size(); q++) {
        const U h = nx[q];
        St K1 = K; ins(K1, h);
        closure_step(K1, h, c);
        c.gen(depth + 1)++;
        const int ptype = term_hits ? 1 : ((mid_hits || K1.hits) ? 2 : 3);
        if (K1.hits == I.FULL) { record_hit(K1, ptype, c); if (!OPT_ALL) return; continue; }
        if (!K1.hits && !growth_ok(K1.v[K1.n - 1], depth + 1)) { c.skip(depth + 1)++; continue; }
        w.par_ok = par && K1.hits == 0; w.par_h = h;
        process(K1, depth + 1, term_hits, mid_hits || (K1.hits != 0), c, w);
        w.par_ok = false;
        if (stop_now()) return;
    }
}
// S2 helper: use h as the next helper of the closed set K, then decide the last helper exactly
// a 4096-bit filter of next(K): two bits per value; a clear bit is a sure 'not one instruction from K'
static inline unsigned bh1(U h) { return (unsigned)((h * 0x9E3779B97F4A7C15ULL) >> 52); }
static inline unsigned bh2(U h) { return (unsigned)(((h ^ (h >> 29)) * 0xBF58476D1CE4E5B9ULL) >> 52); }
static inline void bloom_build(const St& K, uint64_t* bl) {
    std::memset(bl, 0, 64 * sizeof(uint64_t));
    auto put = [&](U x) { const unsigned a = bh1(x), b = bh2(x); bl[a >> 6] |= 1ULL << (a & 63); bl[b >> 6] |= 1ULL << (b & 63); };
    for (int i = 0; i < K.n; i++) for (int j = i; j < K.n; j++) {
        const U x = K.v[i], y = K.v[j];
        if (x <= I.lim - y) put(x + y);
        if (y > x) put(y - x);
        if (x <= I.lim / y) put(x * y);
        if (y % x == 0) put(y / x);
    }
}
static inline bool bloom_may(const uint64_t* bl, U h) {
    const unsigned a = bh1(h), b = bh2(h);
    return ((bl[a >> 6] >> (a & 63)) & 1) && ((bl[b >> 6] >> (b & 63)) & 1);
}
static inline bool one_from_K(const St& K, const uint64_t* bl, U h) { return bloom_may(bl, h) && direct(K.v, K.n, h); }
// inv_forms over A = K, keeping only h that pass the original checks AND are one instruction from K
static inline void inv_forms_next(U t, const St& K, U bound, const uint64_t* bl, std::vector<U>& out) {
    auto add = [&](U h) { if (h >= 1 && h <= bound && bloom_may(bl, h) && tindex(h) < 0 && !hasv(K.v, K.n, h) && direct(K.v, K.n, h)) out.push_back(h); };
    if (!(t & 1)) add(t / 2);                                    // t = h + h
    { U q = isqrt_floor(t); if (q * q == t) add(q); }            // t = h * h
    for (int i = 0; i < K.n; i++) {
        U x = K.v[i];
        if (t > x) add(t - x);                                   // t = h + x
        if (x > t) add(x - t);                                   // t = x - h
        if (x <= I.lim - t) add(t + x);                          // t = h - x
        if (t % x == 0) add(t / x);                              // t = h * x
        if (x % t == 0) add(x / t);                              // t = x / h
        if (x <= I.lim / t) add(t * x);                          // t = h / x
    }
}
static void try_first(const St& K, U h, bool term_hits, bool mid_hits, Counters& c, WS& w) {
    St K1 = K; ins(K1, h);
    closure_step(K1, h, c);
    const int ptype = term_hits ? 1 : ((mid_hits || K1.hits) ? 2 : 3);
    if (K1.hits == I.FULL) { record_hit(K1, ptype, c); return; }
    c.f[K1A + ptype - 1]++;
    last_helper(K1, ptype, c, w);
}
// S2: exactly two helpers left
static void two_helper(const St& K, int depth, bool term_hits, bool mid_hits, Counters& c, WS& w) {
    const bool use_par = w.par_ok && depth == I.NH - 2 && K.hits == 0;   // the parent data are fresh: K = parent + {par_h}
    w.par_ok = false;
    bool collapse = K.hits == 0 && I.ng >= 3;
    if (collapse && use_par) {
        for (int g = 0; g < I.ng && collapse; g++) {
            if (w.par_free[g]) { collapse = false; break; }
            const std::vector<U>& A = w.par_A[g];
            const unsigned mask = I.GM[g];
            for (int j = 0; j < I.nt; j++) if (((mask >> j) & 1) && direct_with_new(A.data(), (int)A.size(), w.par_h, I.T[j])) { collapse = false; break; }
        }
    } else if (collapse)
        for (int g = 0; g < I.ng && collapse; g++) {
            const unsigned mask = I.GM[g];
            std::vector<U>& A = w.Ag[g];
            A.assign(K.v, K.v + K.n);
            for (int j = 0; j < I.nt; j++) if (!((mask >> j) & 1)) A.push_back(I.T[j]);       // K holds no target: every target outside g
            std::sort(A.begin(), A.end());
            for (int j = 0; j < I.nt; j++) if (((mask >> j) & 1) && direct(A.data(), (int)A.size(), I.T[j])) { collapse = false; break; }   // free hit: g is not forcing
        }
    if (!collapse) { c.f[THF]++; expand(K, depth, term_hits, mid_hits, c, w); return; }
    c.f[THC]++;
    const U M = K.v[K.n - 1], b1 = step_bound(M), b2 = step_bound(b1);
    bloom_build(K, w.bl);                                       // shared: one filter of next(K) for every path of this set
    for (int g = 0; g < I.ng; g++) {
        std::vector<U>& B = w.Bg[g];
        if (use_par) {                                              // the parent's forms cut at b2, minus par_h, plus the forms with x = par_h
            const std::vector<U>& P = w.par_B[g];
            B.assign(P.begin(), std::upper_bound(P.begin(), P.end(), b2));
            auto it = std::lower_bound(B.begin(), B.end(), w.par_h);
            if (it != B.end() && *it == w.par_h) B.erase(it);
            const size_t old = B.size();
            for (int j = 0; j < I.nt; j++) if ((I.GM[g] >> j) & 1) inv_forms_x(I.T[j], w.par_h, b2, K, B);
            if (B.size() > old) {
                std::sort(B.begin() + old, B.end());
                std::inplace_merge(B.begin(), B.begin() + old, B.end());
                B.erase(std::unique(B.begin(), B.end()), B.end());
            }
            continue;
        }
        B.clear();
        for (int j = 0; j < I.nt; j++) if ((I.GM[g] >> j) & 1) inv_forms(I.T[j], w.Ag[g].data(), (int)w.Ag[g].size(), b2, K, B);
        sort_unique(B);
    }
    U before;
    // Path 1: some group's first target uses h1 (with a value of A_g, or h1 twice)
    w.U1.clear();
    for (int g = 0; g < I.ng; g++) for (U h : w.Bg[g]) if (h <= b1) w.U1.push_back(h);
    sort_unique(w.U1);
    w.done.clear();
    for (U h1 : w.U1) {
        if (!one_from_K(K, w.bl, h1)) continue;
        c.f[P1TRY]++; w.done.push_back(h1);                     // U1 is sorted, so done stays sorted
        before = c.fullsum(); try_first(K, h1, term_hits, mid_hits, c, w); c.f[HITP1] += c.fullsum() - before;
        if (stop_now()) return;
    }
    // Path 2a: two groups whose first targets are two different operations of the pair {h1, h2}
    for (const auto& pr : PAIRS) for (int s = 0; s < 2; s++) {
        const U h1 = s ? pr.second : pr.first;
        if (h1 > b1 || tindex(h1) >= 0 || hasv(K.v, K.n, h1)) continue;
        if (std::binary_search(w.done.begin(), w.done.end(), h1)) continue;
        if (!one_from_K(K, w.bl, h1)) continue;
        c.f[P2ATRY]++; w.done.insert(std::lower_bound(w.done.begin(), w.done.end(), h1), h1);
        before = c.fullsum(); try_first(K, h1, term_hits, mid_hits, c, w); c.f[HITP2A] += c.fullsum() - before;
        if (stop_now()) return;
    }
    // Path 2b: two groups whose first targets use h2 (with a value of A_g, or h2 twice)
    w.U2.clear();
    for (int i = 0; i < I.ng; i++) for (int j = i + 1; j < I.ng; j++)
        std::set_intersection(w.Bg[i].begin(), w.Bg[i].end(), w.Bg[j].begin(), w.Bg[j].end(), std::back_inserter(w.U2));
    sort_unique(w.U2);
    c.f[P2BCAND] += w.U2.size();
    for (U h2 : w.U2) {
        if (h2 <= b1 && one_from_K(K, w.bl, h2)) {             // (alpha) h2 is one instruction from K: use it first
            if (!std::binary_search(w.done.begin(), w.done.end(), h2)) {
                c.f[P2BALPHA]++; w.done.insert(std::lower_bound(w.done.begin(), w.done.end(), h2), h2);
                before = c.fullsum(); try_first(K, h2, term_hits, mid_hits, c, w); c.f[HITP2BA] += c.fullsum() - before;
                if (stop_now()) return;
            }
            continue;
        }
        w.I1.clear();                                           // (beta) h2 is computed from h1 and a value of K + {h1}
        inv_forms_next(h2, K, b1, w.bl, w.I1);                 // the same forms, kept only when h1 is one instruction from K
        sort_unique(w.I1);
        for (U h1 : w.I1) {
            if (h1 == h2) continue;
            St K1 = K; ins(K1, h1);
            closure_step(K1, h1, c);
            const int ptype = term_hits ? 1 : ((mid_hits || K1.hits) ? 2 : 3);
            if (K1.hits == I.FULL) { record_hit(K1, ptype, c); c.f[HITP2BB]++; if (stop_now()) return; continue; }
            if (hasv(K1.v, K1.n, h2) || !direct(K1.v, K1.n, h2)) continue;
            c.f[P2BBETA]++;
            St L = K1; ins(L, h2); close_all(L);
            if (L.hits == I.FULL) { record_hit(L, ptype, c); c.f[HITP2BB]++; if (stop_now()) return; }
        }
    }
}
// K: closed, not complete, growth-checked; depth = helpers used so far
static void process(const St& K, int depth, bool term_hits, bool mid_hits, Counters& c, WS& w) {
    if (depth == I.NH - 1) {
        const int ptype = term_hits ? 1 : (mid_hits ? 2 : 3);
        c.f[K1A + ptype - 1]++;
        last_helper(K, ptype, c, w);
        return;
    }
    if (depth == I.NH - 2) {
        const U before = c.fullsum();
        if (OPT_TWO) two_helper(K, depth, term_hits, mid_hits, c, w); else expand(K, depth, term_hits, mid_hits, c, w);
        if (c.fullsum() != before) c.f[PRELASTHIT]++;
        return;
    }
    expand(K, depth, term_hits, mid_hits, c, w);
}

// ---- level storage: small states (at most 8 values) are kept in 64 bytes ----
struct K8 { U v[8]; bool operator==(const K8& o) const { return std::memcmp(v, o.v, sizeof v) == 0; } };
struct KB { U v[MAXV]; bool operator==(const KB& o) const { return std::memcmp(v, o.v, sizeof v) == 0; } };
static inline size_t mixhash(const U* v, int n) {
    U h = 0x9e3779b97f4a7c15ULL;
    for (int i = 0; i < n; i++) { h ^= v[i] + 0x9e3779b97f4a7c15ULL + (h << 6) + (h >> 2); h *= 0xff51afd7ed558ccdULL; h ^= h >> 33; }
    return (size_t)h;
}
struct H8 { size_t operator()(const K8& k) const { return mixhash(k.v, 8); } };
struct HB { size_t operator()(const KB& k) const { return mixhash(k.v, MAXV); } };
static inline St from_vals(const U* v, int cap) {
    St K; K.n = 0; K.hits = 0;
    for (int i = 0; i < cap && v[i]; i++) { K.v[K.n++] = v[i]; int t = tindex(v[i]); if (t >= 0) K.hits |= 1u << t; }
    return K;
}

// write one derivation of the value set L (a valid program if L is derivable), return the number of helper instructions
static int derive_program(const St& L, std::ostream& os) {
    std::vector<U> av(I.S, I.S + I.ns), rest;
    std::sort(av.begin(), av.end());
    for (int i = 0; i < L.n; i++) if (!std::binary_search(av.begin(), av.end(), L.v[i])) rest.push_back(L.v[i]);
    int helpers = 0, step = 0;
    bool progress = true;
    while (!rest.empty() && progress) {
        progress = false;
        for (int pass = 0; pass < 2 && !progress; pass++)
            for (size_t r = 0; r < rest.size() && !progress; r++) {
                U t = rest[r];
                bool is_t = tindex(t) >= 0;
                if ((pass == 0) != is_t) continue;
                for (size_t i = 0; i < av.size() && !progress; i++) for (size_t j = 0; j < av.size() && !progress; j++) {
                    U x = av[i], y = av[j];
                    char op = 0;
                    if (x + y == t) op = '+';
                    else if (x > y && x - y == t) op = '-';
                    else if (y != 0 && x <= I.lim / y && x * y == t) op = '*';
                    else if (y != 0 && x % y == 0 && x / y == t) op = '/';
                    if (op) {
                        os << "  " << ++step << ": " << t << " = " << x << " " << op << " " << y << (is_t ? "   [target]" : "   [helper]") << "\n";
                        if (!is_t) helpers++;
                        av.insert(std::lower_bound(av.begin(), av.end(), t), t);
                        rest.erase(rest.begin() + r);
                        progress = true;
                    }
                }
            }
    }
    MUST(rest.empty());
    return helpers;
}

static void setup_groups(const std::vector<int>& sizes) {
    I.ng = 0;
    int top = I.nt;
    for (int s : sizes) {
        MUST(s >= 1 && top - s >= 0 && I.ng < MAXG);
        unsigned m = 0;
        for (int j = top - s; j < top; j++) m |= 1u << j;
        I.GM[I.ng++] = m;
        top -= s;
    }
    MUST(top == 0);
}
static void setup_threshold() {
    const U Tmin = I.T[0];
    const U Gw = isqrt_ceil(Tmin);
    I.G = Gw; I.strong_ok = false; I.Gns = 0; I.ns_ok = false; I.ns_strong = false;
    bool c1 = false, c2 = false;
    U minH = 0, maxL = 0;
    if (I.ng >= 2) {                                                 // Top = the first group
        const unsigned hm = I.GM[0];
        for (int j = 0; j < I.nt; j++) {
            if ((hm >> j) & 1) { if (!minH || I.T[j] < minH) minH = I.T[j]; }
            else maxL = std::max(maxL, I.T[j]);
        }
        MUST(minH > 0 && maxL > 0);
        c1 = minH >= 8 && maxL <= (minH - 1) / 2;                    // C1: min(Top) > 2*max(Low)
        c2 = true;                                                   // C2: no lower target divides a top target
        for (int j = 0; j < I.nt && c2; j++) if ((hm >> j) & 1)
            for (int k = 0; k < I.nt && c2; k++) if (!((hm >> k) & 1) && I.T[j] % I.T[k] == 0) c2 = false;
    }
    if (OPT_PRUNE >= 2 && c1 && c2) {                                // L4 strong
        const U Gh = isqrt_ceil(minH);
        bool c3 = true;
        for (int s = 0; s < I.ns; s++) if (I.S[s] >= Gh) c3 = false;  // C3: starts are below the bound
        if (c3) { I.G = std::min(Tmin, Gh); I.strong_ok = true; MUST(I.G >= Gw); }
    }
    if (OPT_PRUNE == 3) {                                            // S1
        bool c4 = true;                                              // C4: no target is a perfect square
        for (int j = 0; j < I.nt; j++) { U q = isqrt_floor(I.T[j]); if (q * q == I.T[j]) c4 = false; }
        if (c4) {
            const U c0 = icbrt_ceil(Tmin);
            I.ns_ok = true; I.Gns = c0;
            if (c1 && c2) { I.Gns = std::min(icbrt_ceil(minH), c0 * c0); I.ns_strong = true; MUST(I.Gns >= c0); }
        }
    }
    if (OPT_REQSTRONG) { if (OPT_PRUNE == 3) MUST(I.ns_ok && I.ns_strong); else MUST(I.strong_ok); }
}
static int group_of(int j) { for (int g = 0; g < I.ng; g++) if ((I.GM[g] >> j) & 1) return g; MUST(false); return -1; }
// S2 path 2a table: all a > b >= 1, a <= lim, with two DIFFERENT operations of (a, b) giving targets of two DIFFERENT groups
static void setup_pairs() {
    PAIRS.clear();
    if (I.ng < 2) return;
    auto add = [&](U128 a, U128 b, U t, U u, int sys) {
        if (!(b >= 1 && a > b && a <= (U128)I.lim)) return;
        const U A = (U)a, B = (U)b;
        const U128 s = (U128)A + B, p = (U128)A * B;
        const U d = A - B;
        const bool divs = (A % B == 0);
        const U qv = divs ? A / B : 0;
        bool ok = false;
        switch (sys) {
            case 0: ok = (s == t && d == u); break;
            case 1: ok = (s == t && p == u); break;
            case 2: ok = (d == t && p == u); break;
            case 3: ok = (s == t && divs && qv == u); break;
            case 4: ok = (d == t && divs && qv == u); break;
            case 5: ok = (p == t && divs && qv == u); break;
        }
        MUST(ok);                                                    // every table entry is re-checked by direct computation
        PAIRS.push_back({A, B});
    };
    for (int i = 0; i < I.nt; i++) for (int j = 0; j < I.nt; j++) {
        if (i == j || group_of(i) == group_of(j)) continue;
        const U tt = I.T[i], uu = I.T[j];
        const U128 t = tt, u = uu;
        if (t > u && ((t + u) & 1) == 0) add((t + u) / 2, (t - u) / 2, tt, uu, 0);                               // a + b = t, a - b = u
        if (t * t > 4 * u) { U128 D = t * t - 4 * u, q = isqrt128(D); if (q * q == D && ((t + q) & 1) == 0) add((t + q) / 2, (t - q) / 2, tt, uu, 1); }   // a + b = t, a * b = u
        { U128 D = t * t + 4 * u, q = isqrt128(D); if (q * q == D && q > t && ((q - t) & 1) == 0) { U128 b = (q - t) / 2; add(b + t, b, tt, uu, 2); } }     // a - b = t, a * b = u
        if (u >= 2 && t % (u + 1) == 0) { U128 b = t / (u + 1); add(u * b, b, tt, uu, 3); }                         // a + b = t, a / b = u
        if (u >= 2 && t % (u - 1) == 0) { U128 b = t / (u - 1); add(u * b, b, tt, uu, 4); }                         // a - b = t, a / b = u
        if (u >= 2 && t % u == 0) { U128 bb = t / u, b = isqrt128(bb); if (b * b == bb) add(u * b, b, tt, uu, 5); }  // a * b = t, a / b = u
    }
    std::sort(PAIRS.begin(), PAIRS.end());
    PAIRS.erase(std::unique(PAIRS.begin(), PAIRS.end()), PAIRS.end());
}

static std::string solve() {
    auto t0 = std::chrono::steady_clock::now();
    auto secs = [&]() { return std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(); };
    g_found.store(false); g_wits.clear();
    MUST(I.ns >= 1 && I.ns <= MAXS && I.nt >= 1 && I.nt <= MAXT && I.NH >= 0 && I.ns + I.NH + I.nt <= MAXV && I.NH + 1 < MAXD);
    MUST(I.lim >= 2 && I.lim <= 2000000000000000000ULL);
    std::sort(I.S, I.S + I.ns); std::sort(I.T, I.T + I.nt);
    for (int i = 0; i < I.ns; i++) { MUST(I.S[i] >= 2 && I.S[i] <= I.lim); MUST(i == 0 || I.S[i] != I.S[i - 1]); }
    for (int j = 0; j < I.nt; j++) { MUST(I.T[j] >= 1 && I.T[j] <= I.lim); MUST(j == 0 || I.T[j] != I.T[j - 1]); MUST(!std::binary_search(I.S, I.S + I.ns, I.T[j])); }
    I.FULL = (1u << I.nt) - 1;
    setup_threshold();
    if (OPT_TWO) setup_pairs(); else PAIRS.clear();
    int DD = OPT_DD >= 0 ? OPT_DD : (I.NH <= 8 ? std::max(0, I.NH - 2) : std::max(6, I.NH - 4));   // never store level 7 or deeper by default
    if (I.NH >= 1) MUST(DD <= I.NH - 1 && DD >= I.NH - 4); else DD = 0;
    int threads = OPT_THREADS > 0 ? OPT_THREADS : (int)std::max(1u, std::thread::hardware_concurrency());

    std::ostringstream hdr;
    hdr << "INSTANCE " << I.id << " NH=" << I.NH << " lim=" << I.lim << " starts=[";
    for (int i = 0; i < I.ns; i++) hdr << (i ? " " : "") << I.S[i];
    hdr << "] targets=[";
    for (int j = 0; j < I.nt; j++) hdr << (j ? " " : "") << I.T[j];
    hdr << "] group_masks=[";
    for (int g = 0; g < I.ng; g++) hdr << (g ? " " : "") << I.GM[g];
    const char* pn = OPT_PRUNE == 3 ? "nonsquare" : OPT_PRUNE == 2 ? "strong" : OPT_PRUNE == 1 ? "weak" : "none";
    hdr << "] prune=" << pn << " G=" << I.G << " high_conditions=" << (I.strong_ok ? "hold" : "not_used")
        << " Gns=" << I.Gns << " nonsquare=" << (I.ns_ok ? (I.ns_strong ? "strong" : "weak") : "not_used")
        << " two_helper=" << (OPT_TWO ? 1 : 0) << " pairs=" << PAIRS.size()
        << " bound_filter=" << (OPT_BOUND ? 1 : 0) << " dd=" << DD << " threads=" << threads << " all=" << (OPT_ALL ? 1 : 0);
    if (!OPT_QUIET) std::cout << hdr.str() << std::endl;

    Counters tot, wtot;
    std::vector<U> states(DD + 1, 0), with_hits(DD + 1, 0), genL(DD + 1, 0), prunedL(DD + 1, 0);
    U pruned = 0, early_full = 0, large_sets = 0;
    std::vector<K8> cur8, nxt8; std::vector<St> curB, nxtB;
    std::vector<uint32_t> curm8, nxtm8, curmB, nxtmB;                 // number of ways each set of the level is reached
    WS w0;

    // level 0
    {
        St K; K.n = 0; K.hits = 0;
        for (int i = 0; i < I.ns; i++) K.v[K.n++] = I.S[i];
        close_all(K);
        states[0] = 1; if (K.hits) with_hits[0] = 1;
        if (K.hits == I.FULL) { record_hit(K, 0, tot); early_full++; }
        else if (K.hits || growth_ok(K.v[K.n - 1], 0)) {
            if (K.n <= 8) { K8 k; std::memset(&k, 0, sizeof k); MUST(sizeof(U) * (size_t)K.n <= sizeof k.v); std::memcpy(k.v, K.v, 8 * K.n); cur8.push_back(k); curm8.push_back(1); }
            else { curB.push_back(K); curmB.push_back(1); large_sets++; }
        } else { pruned++; }
    }
    // levels 1..DD (every new non-target one-step value; sets seen before at the same level are counted, not expanded twice)
    for (int d = 0; d < DD && !stop_now(); d++) {
        std::unordered_map<K8, uint32_t, H8> seen8; std::unordered_map<KB, uint32_t, HB> seenB;
        nxt8.clear(); nxtB.clear(); nxtm8.clear(); nxtmB.clear();
        auto expand_level = [&](const St& K) {
            next_vec(K, w0.nxs[0]);
            for (U h : w0.nxs[0]) {
                St N = K; ins(N, h);
                closure_step(N, h, tot);
                genL[d + 1]++;
                if (N.hits == I.FULL) { record_hit(N, 0, tot); early_full++; continue; }
                if (!N.hits && !growth_ok(N.v[N.n - 1], d + 1)) { pruned++; prunedL[d + 1]++; continue; }
                if (N.n <= 8) {
                    K8 k; std::memset(&k, 0, sizeof k); MUST(sizeof(U) * (size_t)N.n <= sizeof k.v); std::memcpy(k.v, N.v, 8 * N.n);
                    auto it = seen8.emplace(k, (uint32_t)nxt8.size());
                    if (it.second) { nxt8.push_back(k); nxtm8.push_back(1); states[d + 1]++; if (N.hits) with_hits[d + 1]++; }
                    else nxtm8[it.first->second]++;
                } else {
                    KB k; std::memset(&k, 0, sizeof k); MUST(sizeof(U) * (size_t)N.n <= sizeof k.v); std::memcpy(k.v, N.v, 8 * N.n);
                    auto it = seenB.emplace(k, (uint32_t)nxtB.size());
                    if (it.second) { nxtB.push_back(N); nxtmB.push_back(1); states[d + 1]++; large_sets++; if (N.hits) with_hits[d + 1]++; }
                    else nxtmB[it.first->second]++;
                }
                if ((long long)(nxt8.size() + nxtB.size()) > OPT_MAXSTATES) {
                    std::cerr << "STOP: level " << (d + 1) << " holds more than " << OPT_MAXSTATES << " sets (--max-states). Use a smaller --dd. Nothing was decided." << std::endl;
                    std::exit(3);
                }
            }
        };
        for (const K8& k : cur8) expand_level(from_vals(k.v, 8));
        for (const St& K : curB) expand_level(K);
        cur8.swap(nxt8); curB.swap(nxtB); curm8.swap(nxtm8); curmB.swap(nxtmB);
        if (!OPT_QUIET) std::cerr << "level " << (d + 1) << " states " << states[d + 1] << " t=" << secs() << "s" << std::endl;
    }
    nxt8.clear(); nxt8.shrink_to_fit(); nxtB.clear(); nxtB.shrink_to_fit(); nxtm8.clear(); nxtm8.shrink_to_fit(); nxtmB.clear(); nxtmB.shrink_to_fit();

    const size_t n8 = cur8.size(), nB = curB.size(), NTERM = n8 + nB;
    U fingerprint = 0;                                                // order-sensitive hash of the terminal list (slices of one run must agree)
    for (size_t i = 0; i < n8; i++) fingerprint = (fingerprint * 1000003ULL) ^ (U)mixhash(cur8[i].v, 8);
    for (size_t i = 0; i < nB; i++) fingerprint = (fingerprint * 1000003ULL) ^ (U)mixhash(curB[i].v, curB[i].n);
    size_t RA = 0, RB = NTERM;
    const bool ranged = OPT_RA >= 0;
    if (ranged) { MUST(OPT_RB >= OPT_RA && (size_t)OPT_RB <= NTERM); RA = (size_t)OPT_RA; RB = (size_t)OPT_RB; }
    bool ran_terminals = false;
    U only_matched = 0;
    if (I.NH >= 1 && !stop_now()) {
        std::atomic<size_t> next_idx(RA), done_terms(0), next_report(0);
        std::vector<Counters> cs(threads), wcs(threads);
        std::vector<U> matched(threads, 0);
        const size_t CHUNK = 64;
        const size_t rep_step = std::max<size_t>(1, (RB - RA) / 200);
        auto worker = [&](int tid) {
            WS w; Counters& c = cs[tid];
            for (;;) {
                size_t b = next_idx.fetch_add(CHUNK);
                if (b >= RB) break;
                size_t e = std::min(RB, b + CHUNK);
                for (size_t idx = b; idx < e; idx++) {
                    if (stop_now()) return;
                    if (OPT_PILOT > 1 && idx % (size_t)OPT_PILOT != 0) continue;
                    St K = idx < n8 ? from_vals(cur8[idx].v, 8) : curB[idx - n8];
                    if (!OPT_ONLY.empty()) {
                        if ((size_t)K.n != OPT_ONLY.size() || std::memcmp(K.v, OPT_ONLY.data(), 8 * K.n) != 0) continue;
                        matched[tid]++;
                    }
                    const Counters before = c;
                    c.f[TERM]++;
                    process(K, DD, K.hits != 0, false, c, w);
                    if (c.fullsum() != before.fullsum()) c.f[TERMHIT]++;
                    if (OPT_WEIGHTED) wcs[tid].addmul(c, before, idx < n8 ? curm8[idx] : curmB[idx - n8]);
                }
                if (!OPT_QUIET) {
                    size_t dn = done_terms.fetch_add(e - b) + (e - b);
                    size_t want = dn / rep_step, have = next_report.load();
                    if (want > have && next_report.compare_exchange_strong(have, want)) {
                        double s = secs();
                        std::lock_guard<std::mutex> lk(g_mu);
                        std::cerr << "progress " << dn << " / " << (RB - RA) << " terminals, " << s << " s elapsed" << std::endl;
                    }
                }
            }
        };
        std::vector<std::thread> pool;
        for (int t = 1; t < threads; t++) pool.emplace_back(worker, t);
        worker(0);
        for (auto& th : pool) th.join();
        for (int t = 0; t < threads; t++) { tot.add(cs[t]); wtot.add(wcs[t]); only_matched += matched[t]; }
        ran_terminals = true;
    }

    const bool hit = g_found.load();
    const bool pilot = OPT_PILOT > 1;
    const bool partial = pilot || !OPT_ONLY.empty() || (ranged && !(RA == 0 && RB == NTERM));
    if (I.NH >= 1 && (!hit || OPT_ALL) && !pilot && OPT_ONLY.empty()) MUST(ran_terminals && tot.f[TERM] == RB - RA);   // every terminal set of the range processed
    if (!OPT_ONLY.empty() && (!hit || OPT_ALL)) MUST(only_matched == 1);
    std::ostringstream out;
    out << "LEVELS states:";
    for (int d = 0; d <= DD; d++) out << " " << states[d];
    out << " | with_hits:";
    for (int d = 0; d <= DD; d++) out << " " << with_hits[d];
    out << " | pruned_by_growth: " << pruned << " | full_before_terminals: " << early_full << " | large_sets: " << large_sets << " | generated:";
    for (int d = 0; d <= DD; d++) out << " " << genL[d];
    out << " | pruned_at:";
    for (int d = 0; d <= DD; d++) out << " " << prunedL[d];
    out << "\n";
    out << "TERMINALS total=" << NTERM << " processed=" << tot.f[TERM] << " with_hits=" << [&]() { U n = 0; for (size_t i = 0; i < nB; i++) if (curB[i].hits) n++; for (size_t i = 0; i < n8; i++) { for (int q = 0; q < 8 && cur8[i].v[q]; q++) if (tindex(cur8[i].v[q]) >= 0) { n++; break; } } return n; }()
        << " range=" << RA << "-" << RB << " fingerprint=" << fingerprint << "\n";
    const int dl = I.NH - 1;                                          // the depth right before the last helper
    out << "PHASE2 expansions=" << (dl > DD ? tot.gen(dl) : 0) << " skipped_by_threshold=" << (dl > DD ? tot.skip(dl) : 0) << " k1_case1=" << tot.f[K1A] << " k1_case2=" << tot.f[K1B]
        << " k1_case3=" << tot.f[K1C] << " last_helper_calls=" << tot.f[LASTC] << " dead_by_groups=" << tot.f[DEAD] << " unforced=" << tot.f[UNF]
        << " candidates=" << tot.f[CAND] << " one_step_ok=" << tot.f[DIROK] << " partial_hits=" << tot.f[PART]
        << " full_hits=" << tot.fullsum() << " (early " << tot.f[FULL0] << ", case1 " << tot.f[FULL1] << ", case2 " << tot.f[FULL2] << ", case3 " << tot.f[FULL3] << ")";
    if (OPT_CHECKCLOSE) out << " close_checks=" << tot.f[CLOSECHK];
    out << "\n";
    out << "DEPTHS";
    for (int d = DD + 1; d <= I.NH - 1; d++) out << " depth" << d << "_generated=" << tot.gen(d) << " depth" << d << "_skipped=" << tot.skip(d);
    out << " prelast_states_with_hit=" << tot.f[PRELASTHIT] << " terminals_with_hit=" << tot.f[TERMHIT] << "\n";
    if (OPT_TWO) out << "TWOHELPER collapsed=" << tot.f[THC] << " not_collapsed=" << tot.f[THF] << " path1_tried=" << tot.f[P1TRY] << " path2a_tried=" << tot.f[P2ATRY]
        << " path2b_candidates=" << tot.f[P2BCAND] << " path2b_alpha_tried=" << tot.f[P2BALPHA] << " path2b_beta_tried=" << tot.f[P2BBETA]
        << " hits_path1=" << tot.f[HITP1] << " hits_path2a=" << tot.f[HITP2A] << " hits_path2b_alpha=" << tot.f[HITP2BA] << " hits_path2b_beta=" << tot.f[HITP2BB] << "\n";
    auto dump = [&](const char* tag, Counters& c) {
        out << tag;
        for (int i = 1; i < NF; i++) if (i != CLOSECHK && i != TERMHIT) out << " " << CNAME[i] << "=" << c.f[i];
        for (int d = DD + 1; d <= I.NH - 1; d++) out << " depth" << d << "_generated=" << c.gen(d) << " depth" << d << "_skipped=" << c.skip(d);
        out << "\n";
    };
    dump("COUNTERS", tot);
    if (OPT_WEIGHTED) dump("WEIGHTED", wtot);
    std::string status = hit ? "HIT" : (partial ? "PARTIAL_NO_CLAIM" : "EXCLUDED");
    if (hit) {
        size_t shown = 0;
        for (const Wit& wv : g_wits) {
            if (shown >= (OPT_ALL ? WIT_CAP : (size_t)1)) break;
            shown++;
            int nh = 0; std::ostringstream hs;
            for (int i = 0; i < wv.L.n; i++) if (tindex(wv.L.v[i]) < 0 && !std::binary_search(I.S, I.S + I.ns, wv.L.v[i])) { hs << (nh ? " " : "") << wv.L.v[i]; nh++; }
            out << "WITNESS case=" << wv.ptype << " helpers=" << nh << " : " << hs.str() << "\n";
            if (!OPT_ALL) { std::ostringstream prog; int h2 = derive_program(wv.L, prog); MUST(h2 == nh && nh <= I.NH); out << "PROGRAM (" << (nh + I.nt) << " instructions, " << nh << " helpers)\n" << prog.str(); }
        }
    }
    out << "STATUS " << I.id << " " << status << " (at most " << I.NH << " helpers, i.e. at most " << (I.NH + I.nt) << " instructions) seconds=" << secs() << "\n";
    out << "RESULT " << I.id << " " << status;
    if (partial) out << " range=" << RA << "-" << RB << " of=" << NTERM << " processed=" << tot.f[TERM] << " full_hits=" << tot.fullsum() << " fingerprint=" << fingerprint;
    out << "\n";
    return out.str();
}

static void default_instance() {
    I = Inst();
    I.id = "60bit_multi_target"; I.lim = 1000000000000000000ULL; I.NH = 8; I.ns = 2; I.nt = 7;
    I.S[0] = 3; I.S[1] = 5;
    const U T[7] = {1000000007ULL, 1000000012ULL, 2000000014ULL, 1000000000039ULL, 1000000000044ULL, (1ULL << 58) - 1, (1ULL << 58) + 2};
    for (int j = 0; j < 7; j++) I.T[j] = T[j];
    // the startup premises for the real target set, stated explicitly
    for (int i = 0; i <= 4; i++) { MUST(I.T[5] % I.T[i] != 0); MUST(I.T[6] % I.T[i] != 0); }      // C2
    for (int j = 0; j < 7; j++) { U q = isqrt_floor(I.T[j]); MUST(q * q != I.T[j]); }               // C4: no target is a perfect square
    setup_groups({2, 2, 3});
}

static long long parse_ll(const char* s, long long maxv) {
    char* e = nullptr;
    long long v = std::strtoll(s, &e, 10);
    MUST(*s != 0 && e != nullptr && *e == 0 && v >= 0 && v <= maxv);   // a typo must not silently become 0
    return v;
}
static int parse_int(const char* s) { return (int)parse_ll(s, 1000000); }

int main(int argc, char** argv) {
    std::string file;
    int opt_nh = -1;
    for (int i = 1; i < argc; i++) {
        std::string a = argv[i];
        if (a == "--file" && i + 1 < argc) file = argv[++i];
        else if (a == "--threads" && i + 1 < argc) OPT_THREADS = parse_int(argv[++i]);
        else if (a == "--dd" && i + 1 < argc) OPT_DD = parse_int(argv[++i]);
        else if (a == "--pilot" && i + 1 < argc) OPT_PILOT = parse_int(argv[++i]);
        else if (a == "--list-case" && i + 1 < argc) OPT_LISTCASE = parse_int(argv[++i]);
        else if (a == "--nh" && i + 1 < argc) opt_nh = parse_int(argv[++i]);          // only for the built-in 60-bit instance
        else if (a == "--range" && i + 2 < argc) { OPT_RA = parse_ll(argv[++i], 4000000000000LL); OPT_RB = parse_ll(argv[++i], 4000000000000LL); }
        else if (a == "--only-terminal" && i + 1 < argc) {
            std::stringstream ss(argv[++i]); std::string tok;
            while (std::getline(ss, tok, ',')) OPT_ONLY.push_back((U)parse_ll(tok.c_str(), 2000000000000000000LL));
            std::sort(OPT_ONLY.begin(), OPT_ONLY.end());
            MUST(!OPT_ONLY.empty());
        }
        else if (a == "--prune" && i + 1 < argc) { std::string p = argv[++i]; MUST(p == "nonsquare" || p == "strong" || p == "weak" || p == "none"); OPT_PRUNE = p == "nonsquare" ? 3 : p == "strong" ? 2 : p == "weak" ? 1 : 0; }
        else if (a == "--max-states" && i + 1 < argc) OPT_MAXSTATES = parse_ll(argv[++i], 4000000000000LL);
        else if (a == "--two-helper") OPT_TWO = true;
        else if (a == "--weighted") OPT_WEIGHTED = true;
        else if (a == "--no-bound-filter") OPT_BOUND = false;
        else if (a == "--all") OPT_ALL = true;
        else if (a == "--check-close") OPT_CHECKCLOSE = true;
        else if (a == "--require-strong") OPT_REQSTRONG = true;
        else if (a == "--quiet") OPT_QUIET = true;
        else { std::cerr << "bad argument " << a << std::endl; return 2; }
    }
    if (file.empty()) {
        default_instance();
        if (opt_nh >= 0) I.NH = opt_nh;
        std::cout << solve();
        return 0;
    }
    MUST(opt_nh < 0);            // --nh would be ignored with --file: refuse it
    std::ifstream in(file);
    MUST(in.good());
    std::string line;
    while (std::getline(in, line)) {
        std::istringstream ss(line);
        I = Inst();
        if (!(ss >> I.id)) continue;
        MUST(bool(ss >> I.lim >> I.NH >> I.ns >> I.nt));
        MUST(I.ns >= 1 && I.ns <= MAXS && I.nt >= 1 && I.nt <= MAXT);
        for (int i = 0; i < I.ns; i++) MUST(bool(ss >> I.S[i]));
        for (int j = 0; j < I.nt; j++) MUST(bool(ss >> I.T[j]));
        std::vector<int> sizes;
        std::string tag;
        if (ss >> tag) { MUST(tag == "G"); int ng; MUST(bool(ss >> ng)); for (int g = 0; g < ng; g++) { int s; MUST(bool(ss >> s)); sizes.push_back(s); } }
        else if (I.nt == 7) sizes = {2, 2, 3};
        else sizes = {I.nt};
        std::sort(I.T, I.T + I.nt);
        setup_groups(sizes);
        std::cout << solve();
        std::cout.flush();
    }
    return 0;
}
