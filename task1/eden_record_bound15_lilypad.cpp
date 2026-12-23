// eden_record_bound15_lilypad.cpp  (2026-12-23, lab, computer-assisted; NOT a machine-checked proof)
//
// Exact decision, in the unlimited-register ("relaxed") model, of:
//     is there a program that produces ALL targets with at most NH helper instructions?
// (an instruction computes v = a op b, op in + - * exact-division, 1 <= v <= lim, from values already available;
//  an instruction whose value is a target is free, every other instruction is a helper.)
// Default instance: the 60-bit puzzle, NH = 8, i.e. "is there a program with at most 15 instructions?".
//
// WHY THE SEARCH IS COMPLETE (each step is argued in PROOF-SKETCH.md next to this file):
//  (1) Canonical form. Any program can be reordered so that every target is computed as soon as it is computable
//      ("closure"), with the helpers kept in their order. So it is enough to search helper sequences h1..hNH where
//      each helper is one step from the current closed value set.
//  (2) Levels 1..NH-1 enumerate EVERY new non-target one-step value (no heuristic choice). Value sets reached twice
//      with the same number of helpers are expanded once (levels up to DD, default NH-2).
//  (3) Last helper. For a group of targets with no hit yet: either one of its targets is computable when all targets
//      outside the group are given for free ("free hit": no constraint), or the last helper must be an operand of the
//      first hit inside the group, so it lies in the finite inverse-operand set of that group. Candidates = the
//      intersection over all such groups (or every one-step value if no group forces). Every candidate is then tested
//      exactly (one-step computable, closure complete). The grouping only affects speed, never correctness.
//  (4) Growth prune, only for value sets with NO target yet, after d helpers:  M^(2^(NH-d)) >= G  must hold, where M is
//      the largest value and G = ceil(sqrt(Tmin)) (always valid) or, when the startup conditions on the top group hold
//      (no lower target divides a top target, min(top) > 2*max(lower), starts < G), G = min(Tmin, ceil(sqrt(min top))).
//      For the 60-bit set G = 2^29: thresholds 153 after 6 helpers and 23171 after 7 helpers.
//  (5) Optional bound filter: a last-helper candidate larger than max(M*M, 2M) cannot be one step from the set; it is
//      dropped early. It never changes the verdict (the exact one-step test would reject it anyway).
//
// Build:  g++ -O3 -std=c++17 -static -pthread -o eden_record_bound15_lilypad.exe eden_record_bound15_lilypad.cpp
// Usage:  eden_record_bound15_lilypad.exe [--file INSTANCES] [--threads N] [--prune strong|weak|none] [--dd D]
//                                         [--no-bound-filter] [--all] [--list-case K] [--pilot F] [--check-close] [--require-strong] [--quiet] [--nh N]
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
#include <unordered_set>
#include <vector>

using U = uint64_t;
#define MUST(x) do { if (!(x)) { std::cerr << "FAIL " #x << " (line " << __LINE__ << ")" << std::endl; std::abort(); } } while (0)

static const int MAXV = 20, MAXT = 12, MAXS = 4, MAXG = 6;

struct Inst {
    std::string id;
    U lim = 0;
    int NH = 0, ns = 0, nt = 0, ng = 0;
    U S[MAXS];
    U T[MAXT];
    unsigned GM[MAXG];
    unsigned FULL = 0;
    U G = 0;            // growth threshold
    bool strong_ok = false;
};
static Inst I;

// options
static int OPT_THREADS = 0, OPT_DD = -1, OPT_PILOT = 0, OPT_LISTCASE = -1;   // LISTCASE: with --all, list only witnesses of this case (all are counted)
static int OPT_PRUNE = 2;               // 2 strong, 1 weak, 0 none
static bool OPT_BOUND = true, OPT_ALL = false, OPT_CHECKCLOSE = false, OPT_REQSTRONG = false, OPT_QUIET = false;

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
// may a target-free set with largest value M, after d helpers, still lead to a solution?   M^(2^(NH-d)) >= G
static inline bool growth_ok(U M, int d) {
    if (OPT_PRUNE == 0) return true;
    int e = I.NH - d;
    MUST(e >= 0);
    U m = M;
    for (int i = 0; i < e; i++) {
        if (m >= I.G) return true;
        if (m > 4294967295ULL) return true;      // m*m >= 2^64 > lim >= G
        m = m * m;
    }
    return m >= I.G;
}

struct Counters {
    U terminals = 0, expansions = 0, skipped_thr = 0, k1[4] = {0, 0, 0, 0}, last_calls = 0, dead_groups = 0, unforced = 0,
      cand = 0, direct_ok = 0, part_hits = 0, full[4] = {0, 0, 0, 0}, close_checks = 0;
    void add(const Counters& o) {
        terminals += o.terminals; expansions += o.expansions; skipped_thr += o.skipped_thr; last_calls += o.last_calls;
        dead_groups += o.dead_groups; unforced += o.unforced; cand += o.cand; direct_ok += o.direct_ok; part_hits += o.part_hits;
        close_checks += o.close_checks;
        for (int i = 0; i < 4; i++) { k1[i] += o.k1[i]; full[i] += o.full[i]; }
    }
};
struct WS { std::vector<U> H, B, A, C, nx, nx2; };

static std::mutex g_mu;
static std::atomic<bool> g_found(false);
struct Wit { St L; int ptype; };
static std::vector<Wit> g_wits;
static const size_t WIT_CAP = 200;

static void record_hit(const St& L, int ptype, Counters& c) {
    c.full[ptype]++;
    std::lock_guard<std::mutex> lk(g_mu);
    if (g_wits.size() < WIT_CAP && (OPT_LISTCASE < 0 || ptype == OPT_LISTCASE)) g_wits.push_back({L, ptype});
    g_found.store(true);
}

// LAST helper for the closed set K (exact).  ptype = path label for the report.
static void last_helper(const St& K, int ptype, Counters& c, WS& w) {
    c.last_calls++;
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
        if (w.H.empty()) { c.dead_groups++; return; }
    }
    if (!init) { c.unforced++; next_vec(K, w.nx2); w.H = w.nx2; }
    c.cand += w.H.size();
    for (U h : w.H) {
        if (!direct(K.v, K.n, h)) continue;
        c.direct_ok++;
        St L = K; ins(L, h); close_all(L);
        if (L.hits != K.hits) c.part_hits++;
        if (L.hits == I.FULL) { record_hit(L, ptype, c); if (!OPT_ALL) return; }
    }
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

static std::string vals(const St& K) { std::ostringstream o; for (int i = 0; i < K.n; i++) o << (i ? " " : "") << K.v[i]; return o.str(); }

// write one derivation of the value set L (a valid program if L is derivable), return the number of helper instructions
static int derive_program(const St& L, std::ostream& os) {
    std::vector<U> av(I.S, I.S + I.ns), rest;
    std::sort(av.begin(), av.end());
    for (int i = 0; i < L.n; i++) if (!std::binary_search(av.begin(), av.end(), L.v[i])) rest.push_back(L.v[i]);
    int helpers = 0, step = 0;
    bool progress = true;
    while (!rest.empty() && progress) {
        progress = false;
        // targets first (closure), then the smallest computable helper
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
    I.G = Gw; I.strong_ok = false;
    if (OPT_PRUNE == 2 && I.ng >= 2) {
        const unsigned hm = I.GM[0];
        U minH = 0, maxL = 0; bool ok = true;
        for (int j = 0; j < I.nt; j++) {
            if ((hm >> j) & 1) { if (!minH || I.T[j] < minH) minH = I.T[j]; }
            else maxL = std::max(maxL, I.T[j]);
        }
        MUST(minH > 0 && maxL > 0);
        if (!(minH >= 4 && maxL <= (minH - 1) / 2)) ok = false;                // min(top) > 2*max(lower)
        for (int j = 0; j < I.nt && ok; j++) if ((hm >> j) & 1)
            for (int k = 0; k < I.nt && ok; k++) if (!((hm >> k) & 1) && I.T[j] % I.T[k] == 0) ok = false;   // no lower target divides a top target
        const U Gh = isqrt_ceil(minH);
        for (int s = 0; s < I.ns && ok; s++) if (I.S[s] >= Gh) ok = false;      // starts are below the bound
        if (ok) { I.G = std::min(Tmin, Gh); I.strong_ok = true; MUST(I.G >= Gw); }
    }
    if (OPT_REQSTRONG) MUST(I.strong_ok);
}

static std::string solve() {
    auto t0 = std::chrono::steady_clock::now();
    auto secs = [&]() { return std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(); };
    g_found.store(false); g_wits.clear();
    MUST(I.ns >= 1 && I.ns <= MAXS && I.nt >= 1 && I.nt <= MAXT && I.NH >= 0 && I.ns + I.NH + I.nt <= MAXV);
    MUST(I.lim >= 2 && I.lim <= 2000000000000000000ULL);
    std::sort(I.S, I.S + I.ns); std::sort(I.T, I.T + I.nt);
    for (int i = 0; i < I.ns; i++) { MUST(I.S[i] >= 2 && I.S[i] <= I.lim); MUST(i == 0 || I.S[i] != I.S[i - 1]); }
    for (int j = 0; j < I.nt; j++) { MUST(I.T[j] >= 1 && I.T[j] <= I.lim); MUST(j == 0 || I.T[j] != I.T[j - 1]); MUST(!std::binary_search(I.S, I.S + I.ns, I.T[j])); }
    I.FULL = (1u << I.nt) - 1;
    setup_threshold();
    int DD = OPT_DD >= 0 ? OPT_DD : std::max(0, I.NH - 2);
    if (I.NH >= 1) MUST(DD == I.NH - 1 || DD == I.NH - 2); else DD = 0;
    int threads = OPT_THREADS > 0 ? OPT_THREADS : (int)std::max(1u, std::thread::hardware_concurrency());

    std::ostringstream hdr;
    hdr << "INSTANCE " << I.id << " NH=" << I.NH << " lim=" << I.lim << " starts=[";
    for (int i = 0; i < I.ns; i++) hdr << (i ? " " : "") << I.S[i];
    hdr << "] targets=[";
    for (int j = 0; j < I.nt; j++) hdr << (j ? " " : "") << I.T[j];
    hdr << "] group_masks=[";
    for (int g = 0; g < I.ng; g++) hdr << (g ? " " : "") << I.GM[g];
    hdr << "] prune=" << (OPT_PRUNE == 2 ? "strong" : OPT_PRUNE == 1 ? "weak" : "none") << " G=" << I.G << " high_conditions=" << (I.strong_ok ? "hold" : "not_used")
        << " bound_filter=" << (OPT_BOUND ? 1 : 0) << " dd=" << DD << " threads=" << threads << " all=" << (OPT_ALL ? 1 : 0);
    if (!OPT_QUIET) std::cout << hdr.str() << std::endl;

    Counters tot;
    std::vector<U> states(DD + 1, 0), with_hits(DD + 1, 0);
    U pruned = 0, early_full = 0, large_sets = 0;
    std::vector<K8> cur8, nxt8; std::vector<St> curB, nxtB;
    WS w0;

    // level 0
    {
        St K; K.n = 0; K.hits = 0;
        for (int i = 0; i < I.ns; i++) K.v[K.n++] = I.S[i];
        close_all(K);
        states[0] = 1; if (K.hits) with_hits[0] = 1;
        if (K.hits == I.FULL) { Counters c; record_hit(K, 0, c); tot.add(c); early_full++; }
        else if (K.hits || growth_ok(K.v[K.n - 1], 0)) {
            if (K.n <= 8) { K8 k; std::memset(&k, 0, sizeof k); MUST(sizeof(U) * (size_t)K.n <= sizeof k.v); std::memcpy(k.v, K.v, 8 * K.n); cur8.push_back(k); }
            else { curB.push_back(K); large_sets++; }
        } else pruned++;
    }
    // levels 1..DD (every new non-target one-step value; sets seen before at the same level are skipped)
    for (int d = 0; d < DD && !(g_found.load() && !OPT_ALL); d++) {
        std::unordered_set<K8, H8> seen8; std::unordered_set<KB, HB> seenB;
        nxt8.clear(); nxtB.clear();
        auto expand = [&](const St& K) {
            next_vec(K, w0.nx);
            for (U h : w0.nx) {
                St N = K; ins(N, h);
                if (OPT_CHECKCLOSE) { St N2 = N; close_all(N2); close_after_add(N, h); MUST(N.n == N2.n && N.hits == N2.hits && std::memcmp(N.v, N2.v, 8 * N.n) == 0); tot.close_checks++; }
                else close_after_add(N, h);
                if (N.hits == I.FULL) { Counters c; record_hit(N, 0, c); tot.add(c); early_full++; continue; }
                if (!N.hits && !growth_ok(N.v[N.n - 1], d + 1)) { pruned++; continue; }
                if (N.n <= 8) {
                    K8 k; std::memset(&k, 0, sizeof k); MUST(sizeof(U) * (size_t)N.n <= sizeof k.v); std::memcpy(k.v, N.v, 8 * N.n);
                    if (seen8.insert(k).second) { nxt8.push_back(k); states[d + 1]++; if (N.hits) with_hits[d + 1]++; }
                } else {
                    KB k; std::memset(&k, 0, sizeof k); MUST(sizeof(U) * (size_t)N.n <= sizeof k.v); std::memcpy(k.v, N.v, 8 * N.n);
                    if (seenB.insert(k).second) { nxtB.push_back(N); states[d + 1]++; large_sets++; if (N.hits) with_hits[d + 1]++; }
                }
            }
        };
        for (const K8& k : cur8) expand(from_vals(k.v, 8));
        for (const St& K : curB) expand(K);
        cur8.swap(nxt8); curB.swap(nxtB);
        if (!OPT_QUIET) std::cerr << "level " << (d + 1) << " states " << states[d + 1] << " t=" << secs() << "s" << std::endl;
    }
    nxt8.clear(); nxt8.shrink_to_fit(); nxtB.clear(); nxtB.shrink_to_fit();

    const size_t n8 = cur8.size(), nB = curB.size(), NTERM = n8 + nB;
    U term_hits = 0;
    bool ran_terminals = false;
    if (I.NH >= 1 && !(g_found.load() && !OPT_ALL)) {
        std::atomic<size_t> next_idx(0);
        std::vector<Counters> cs(threads);
        std::vector<U> th_hits(threads, 0);
        const size_t CHUNK = 256;
        auto worker = [&](int tid) {
            WS w; Counters& c = cs[tid];
            for (;;) {
                size_t b = next_idx.fetch_add(CHUNK);
                if (b >= NTERM) break;
                size_t e = std::min(NTERM, b + CHUNK);
                for (size_t idx = b; idx < e; idx++) {
                    if (g_found.load(std::memory_order_relaxed) && !OPT_ALL) return;
                    if (OPT_PILOT > 1 && idx % (size_t)OPT_PILOT != 0) continue;
                    St K = idx < n8 ? from_vals(cur8[idx].v, 8) : curB[idx - n8];
                    c.terminals++;
                    if (K.hits) th_hits[tid]++;
                    if (DD == I.NH - 1) { last_helper(K, K.hits ? 1 : 3, c, w); continue; }
                    next_vec(K, w.nx);
                    for (U h : w.nx) {
                        St K1 = K; ins(K1, h);
                        if (OPT_CHECKCLOSE) { St K2 = K1; close_all(K2); close_after_add(K1, h); MUST(K1.n == K2.n && K1.hits == K2.hits && std::memcmp(K1.v, K2.v, 8 * K1.n) == 0); c.close_checks++; }
                        else close_after_add(K1, h);
                        c.expansions++;
                        int ptype = K.hits ? 1 : (K1.hits ? 2 : 3);
                        if (K1.hits == I.FULL) { record_hit(K1, ptype, c); if (!OPT_ALL) return; continue; }
                        if (!K1.hits && !growth_ok(K1.v[K1.n - 1], I.NH - 1)) { c.skipped_thr++; continue; }
                        c.k1[ptype]++;
                        last_helper(K1, ptype, c, w);
                        if (g_found.load(std::memory_order_relaxed) && !OPT_ALL) return;
                    }
                }
                if (tid == 0 && !OPT_QUIET && (b / CHUNK) % 2048 == 0) std::cerr << "terminals " << b << " / " << NTERM << " t=" << secs() << "s" << std::endl;
            }
        };
        std::vector<std::thread> pool;
        for (int t = 1; t < threads; t++) pool.emplace_back(worker, t);
        worker(0);
        for (auto& th : pool) th.join();
        for (int t = 0; t < threads; t++) { tot.add(cs[t]); term_hits += th_hits[t]; }
        ran_terminals = true;
    }

    const bool hit = g_found.load();
    const bool pilot = OPT_PILOT > 1;
    if (I.NH >= 1 && !hit && !pilot) MUST(ran_terminals && tot.terminals == NTERM);   // EXCLUDED needs every terminal set processed
    std::ostringstream out;
    out << "LEVELS states:";
    for (int d = 0; d <= DD; d++) out << " " << states[d];
    out << " | with_hits:";
    for (int d = 0; d <= DD; d++) out << " " << with_hits[d];
    out << " | pruned_by_growth: " << pruned << " | full_before_terminals: " << early_full << " | large_sets: " << large_sets << "\n";
    out << "TERMINALS total=" << NTERM << " processed=" << tot.terminals << " with_hits=" << term_hits << "\n";
    out << "PHASE2 expansions=" << tot.expansions << " skipped_by_threshold=" << tot.skipped_thr << " k1_case1=" << tot.k1[1] << " k1_case2=" << tot.k1[2]
        << " k1_case3=" << tot.k1[3] << " last_helper_calls=" << tot.last_calls << " dead_by_groups=" << tot.dead_groups << " unforced=" << tot.unforced
        << " candidates=" << tot.cand << " one_step_ok=" << tot.direct_ok << " partial_hits=" << tot.part_hits
        << " full_hits=" << (tot.full[0] + tot.full[1] + tot.full[2] + tot.full[3]) << " (early " << tot.full[0] << ", case1 " << tot.full[1] << ", case2 " << tot.full[2] << ", case3 " << tot.full[3] << ")";
    if (OPT_CHECKCLOSE) out << " close_checks=" << tot.close_checks;
    out << "\n";
    std::string status = pilot ? "PILOT_NO_CLAIM" : (hit ? "HIT" : "EXCLUDED");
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
    out << "RESULT " << I.id << " " << status << "\n";
    return out.str();
}

static void default_instance() {
    I = Inst();
    I.id = "60bit_multi_target"; I.lim = 1000000000000000000ULL; I.NH = 8; I.ns = 2; I.nt = 7;
    I.S[0] = 3; I.S[1] = 5;
    const U T[7] = {1000000007ULL, 1000000012ULL, 2000000014ULL, 1000000000039ULL, 1000000000044ULL, (1ULL << 58) - 1, (1ULL << 58) + 2};
    for (int j = 0; j < 7; j++) I.T[j] = T[j];
    // the startup premise of the strong prune, stated explicitly for the real target set
    for (int i = 0; i <= 4; i++) { MUST(I.T[5] % I.T[i] != 0); MUST(I.T[6] % I.T[i] != 0); }
    setup_groups({2, 2, 3});
}

static int parse_int(const char* s) {
    char* e = nullptr;
    long v = std::strtol(s, &e, 10);
    MUST(*s != 0 && e != nullptr && *e == 0 && v >= 0 && v <= 1000000);   // a typo must not silently become 0
    return (int)v;
}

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
        else if (a == "--prune" && i + 1 < argc) { std::string p = argv[++i]; MUST(p == "strong" || p == "weak" || p == "none"); OPT_PRUNE = p == "strong" ? 2 : p == "weak" ? 1 : 0; }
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
