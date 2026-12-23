// hunt_22.cpp - Task 2 (upper bound hunt) for the 60-bit seven-target puzzle.
// Build: g++ -O3 -std=c++17 -static -pthread hunt_22.cpp -o hunt_22.exe
// Usage: hunt_22.exe <sec_P3_extra4> <sec_per_task_restricted> <sec_phase_restricted>
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <mutex>
#include <string>
#include <thread>
#include <vector>
#define MUST(x) do { if (!(x)) { std::cerr << "FAIL " #x "\n"; std::abort(); } } while(0)
typedef uint64_t u64;
static const u64 LIM = 1000000000000000000ULL;
static const u64 P58 = 1ULL << 58;
static const u64 T[7] = {1000000007ULL, 1000000012ULL, 2000000014ULL, 1000000000039ULL, 1000000000044ULL, P58 - 1, P58 + 2};
// helper set of both known 23-instruction programs, in program order of program 1 (the 6-register witness)
static const u64 H[16] = {8, 64, 128, 1ULL << 14, 1ULL << 28, 1ULL << 29, P58, 1, 7, 25, 39, 125, 1000, 1000000ULL, 1000000000ULL, 1000000000000ULL};
// program order of program 2 (atlas 60bit_multi_target) as indices into H
static const int ORD2[16] = {0, 9, 11, 12, 13, 14, 15, 1, 10, 2, 3, 4, 5, 6, 7, 8};

typedef std::chrono::steady_clock Clock;
static double nowSec() { return std::chrono::duration<double>(Clock::now().time_since_epoch()).count(); }

struct AS {
    u64 v[56]; int n; u64 t[256];
    void init() { n = 0; memset(t, 0, sizeof t); }
    inline bool has(u64 x) const {
        unsigned h = (unsigned)((x * 0x9E3779B97F4A7C15ULL) >> 56);
        while (t[h]) { if (t[h] == x) return true; h = (h + 1) & 255; }
        return false;
    }
    void add(u64 x) {
        MUST(n < 56); MUST(x >= 1);
        v[n++] = x;
        unsigned h = (unsigned)((x * 0x9E3779B97F4A7C15ULL) >> 56);
        while (t[h]) h = (h + 1) & 255;
        t[h] = x;
    }
};
// is s computable by ONE instruction from values in A (s not necessarily absent)
static inline bool computable(const AS& A, u64 s) {
    for (int i = 0; i < A.n; i++) {
        u64 a = A.v[i];
        if (s > a && A.has(s - a)) return true;            // a + b = s
        if (s + a <= LIM && A.has(s + a)) return true;     // b - a = s
        if (s % a == 0 && A.has(s / a)) return true;       // a * b = s
        if (a <= LIM / s && A.has(a * s)) return true;     // b / a = s
    }
    return false;
}
static std::vector<u64> UNIV; // sorted restricted universe
static inline bool inU(u64 x) { return std::binary_search(UNIV.begin(), UNIV.end(), x); }

struct Ctx {
    std::vector<u64> S;   // allowed outputs besides new helpers: V u T
    bool restrictU = false;
    double deadline = 0;
    bool timedOut = false;
    u64 nodes = 0;
    std::vector<u64> sol;
};
static void closure(AS& A, const Ctx& c) {
    bool ch = true;
    while (ch) {
        ch = false;
        for (u64 s : c.S) if (!A.has(s) && computable(A, s)) { A.add(s); ch = true; }
    }
}
static inline bool allT(const AS& A) { for (int i = 0; i < 7; i++) if (!A.has(T[i])) return false; return true; }
static void onestep(const AS& A, std::vector<u64>& out) {
    out.clear();
    for (int i = 0; i < A.n; i++) for (int j = i; j < A.n; j++) {
        u64 a = A.v[i], b = A.v[j];
        if (a + b <= LIM) out.push_back(a + b);
        if (a > b) out.push_back(a - b); else if (b > a) out.push_back(b - a);
        if (a <= LIM / b) out.push_back(a * b);
        if (a % b == 0) out.push_back(a / b);
        if (b % a == 0) out.push_back(b / a);
    }
    std::sort(out.begin(), out.end());
    out.erase(std::unique(out.begin(), out.end()), out.end());
    size_t w = 0;
    for (u64 x : out) if (!A.has(x)) out[w++] = x;
    out.resize(w);
}
static inline bool isForb(const std::vector<u64>& f, u64 x) { return std::binary_search(f.begin(), f.end(), x); }
static u64 isqrt_exact(u64 s) { u64 r = (u64)std::sqrt((long double)s); while (r * r > s) r--; while ((r + 1) * (r + 1) <= s) r++; return r * r == s ? r : 0; }

// A is already closed. k = number of new helpers still allowed. forb = values that may not be chosen (canonical order).
static bool dfs(const AS& A, int k, const std::vector<u64>& forb, Ctx& c, std::vector<u64>& chosen) {
    c.nodes++;
    if (allT(A)) { c.sol = chosen; return true; }
    if (k == 0) return false;
    if ((c.nodes & 63) == 0 && nowSec() > c.deadline) c.timedOut = true;
    if (c.timedOut) return false;
    std::vector<u64> os; onestep(A, os);
    if (k == 1) {
        // inverse-operand trick: the last helper must be an operand of the next produced value of S
        std::vector<u64> cand; bool need1 = false;
        for (u64 s : c.S) if (!A.has(s)) { if (s == 1) need1 = true; }
        if (need1) cand = os; // 1 = h / h for any h: no restriction possible
        else {
            for (u64 s : c.S) if (!A.has(s)) {
                for (int i = 0; i < A.n; i++) {
                    u64 a = A.v[i];
                    if (s > a) cand.push_back(s - a);          // s = h + a
                    if (s + a <= LIM) cand.push_back(s + a);   // s = h - a
                    if (a > s) cand.push_back(a - s);          // s = a - h
                    if (s % a == 0) cand.push_back(s / a);     // s = h * a
                    if (s <= LIM / a) cand.push_back(s * a);   // s = h / a
                    if (a % s == 0) cand.push_back(a / s);     // s = a / h
                }
                if (s % 2 == 0) cand.push_back(s / 2);         // s = h + h
                u64 r = isqrt_exact(s); if (r) cand.push_back(r); // s = h * h
            }
            std::sort(cand.begin(), cand.end());
            cand.erase(std::unique(cand.begin(), cand.end()), cand.end());
        }
        for (u64 h : cand) {
            if (h < 1 || h > LIM || A.has(h)) continue;
            if (!need1 && !std::binary_search(os.begin(), os.end(), h)) continue; // must be one instruction away
            if (isForb(forb, h)) continue;
            if (c.restrictU && !inU(h)) continue;
            AS B = A; B.add(h); closure(B, c);
            c.nodes++;
            if (allT(B)) { chosen.push_back(h); c.sol = chosen; chosen.pop_back(); return true; }
        }
        return false;
    }
    std::vector<u64> nf = forb;
    for (u64 x : os) {
        if (isForb(forb, x)) continue;
        if (c.restrictU && !inU(x)) continue;
        AS B = A; B.add(x); closure(B, c);
        chosen.push_back(x);
        bool ok = dfs(B, k - 1, nf, c, chosen);
        chosen.pop_back();
        if (ok) return true;
        if (c.timedOut) return false;
        nf.insert(std::lower_bound(nf.begin(), nf.end(), x), x); // any solution containing x was covered with x first
    }
    return false;
}

struct Task { unsigned mask; int k; bool restrictU; int status = -1; /* -1 not started, 0 exhaustive no, 1 found, 2 timed out */ std::vector<u64> sol; u64 nodes = 0; double sec = 0; };

static void runTask(Task& t, double deadline) {
    Ctx c; c.restrictU = t.restrictU; c.deadline = deadline;
    for (int i = 0; i < 16; i++) if (!((t.mask >> i) & 1)) c.S.push_back(H[i]);
    for (int i = 0; i < 7; i++) c.S.push_back(T[i]);
    AS A; A.init(); A.add(3); A.add(5); closure(A, c);
    std::vector<u64> chosen, forb;
    double t0 = nowSec();
    bool ok = dfs(A, t.k, forb, c, chosen);
    t.sec = nowSec() - t0; t.nodes = c.nodes; t.sol = c.sol;
    t.status = ok ? 1 : (c.timedOut ? 2 : 0);
}
static std::string maskStr(unsigned m) {
    std::string s = "{";
    bool f = true;
    for (int i = 0; i < 16; i++) if ((m >> i) & 1) { if (!f) s += ","; f = false; s += std::to_string(H[i]); }
    return s + "}";
}
static std::mutex outMu;
static int totalSuccess = 0;
// returns successes
static void runPhase(const char* name, std::vector<Task>& tasks, double phaseSec, double perTaskSec, bool expectFound = false) {
    double t0 = nowSec(), phaseDl = t0 + phaseSec;
    std::atomic<size_t> next(0);
    auto worker = [&]() {
        for (;;) {
            size_t i = next.fetch_add(1);
            if (i >= tasks.size()) return;
            double now = nowSec();
            if (now >= phaseDl) return; // stays "not started"
            runTask(tasks[i], std::min(phaseDl, now + perTaskSec));
            if (tasks[i].status == 1) {
                std::lock_guard<std::mutex> g(outMu);
                printf("  FOUND phase=%s W=%s k=%d X={", name, maskStr(tasks[i].mask).c_str(), tasks[i].k);
                for (size_t j = 0; j < tasks[i].sol.size(); j++) printf("%s%llu", j ? "," : "", (unsigned long long)tasks[i].sol[j]);
                printf("}\n"); fflush(stdout);
            }
        }
    };
    std::vector<std::thread> th;
    for (int i = 0; i < 8; i++) th.emplace_back(worker);
    for (auto& x : th) x.join();
    size_t ex = 0, found = 0, to = 0, ns = 0; u64 nodes = 0;
    for (auto& t : tasks) { nodes += t.nodes; if (t.status == 0) ex++; else if (t.status == 1) found++; else if (t.status == 2) to++; else ns++; }
    printf("PHASE %s: tasks=%zu exhaustive_no=%zu found=%zu timed_out=%zu not_started=%zu nodes=%llu seconds=%.2f\n",
           name, tasks.size(), ex, found, to, ns, (unsigned long long)nodes, nowSec() - t0);
    for (auto& t : tasks) if (t.status == 2) printf("  TIMEOUT W=%s k=%d nodes=%llu\n", maskStr(t.mask).c_str(), t.k, (unsigned long long)t.nodes);
    fflush(stdout);
    if (!expectFound) totalSuccess += (int)found;
}
static void buildUniverse() {
    std::vector<u64>& U = UNIV;
    for (u64 x = 1; x <= 128; x++) U.push_back(x);
    // 2^a * 5^b * 3^c (c<=2) up to LIM
    for (u64 p3 = 1, c = 0; c <= 2; c++, p3 *= 3)
        for (u64 p5 = p3; p5 <= LIM; p5 *= 5) { for (u64 p2 = p5; p2 <= LIM; p2 *= 2) U.push_back(p2); if (p5 > LIM / 5) break; }
    // divisors of the targets
    const std::vector<std::vector<u64>> fac = {
        {1000000007ULL}, {2, 2, 11, 47, 79, 6121}, {2, 1000000007ULL}, {1000000000039ULL}, {2, 2, 3, 3, 3701, 7505479ULL},
        {3, 59, 233, 1103, 2089, 3033169ULL}, {2, 3, 3, 571, 174763ULL, 160465489ULL}};
    for (int i = 0; i < 7; i++) {
        u64 prod = 1; for (u64 f : fac[i]) prod *= f;
        MUST(prod == T[i]);
        for (unsigned m = 0; m < (1u << fac[i].size()); m++) { u64 d = 1; for (size_t j = 0; j < fac[i].size(); j++) if ((m >> j) & 1) d *= fac[i][j]; U.push_back(d); }
    }
    // anchors near targets and near big powers
    std::vector<u64> anchors(T, T + 7);
    for (int e = 20; e <= 59; e++) anchors.push_back(1ULL << e);
    { u64 p = 1; for (int e = 0; e <= 18; e++) { anchors.push_back(p); if (e < 18) p *= 10; } }
    anchors.push_back(2000000000ULL); anchors.push_back(500000000ULL); anchors.push_back(500000000000ULL);
    const u64 offs[] = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 15, 16, 24, 25, 32, 34, 37, 39, 40, 44, 49, 64};
    for (u64 a : anchors) for (u64 o : offs) { if (a > o) U.push_back(a - o); if (a + o <= LIM) U.push_back(a + o); }
    std::sort(U.begin(), U.end()); U.erase(std::unique(U.begin(), U.end()), U.end());
    size_t w = 0; for (u64 x : U) if (x >= 1 && x <= LIM) U[w++] = x; U.resize(w);
}
int main(int argc, char** argv) {
    double secExtra4 = argc > 1 ? atof(argv[1]) : 120, perTaskR = argc > 2 ? atof(argv[2]) : 20, phaseR = argc > 3 ? atof(argv[3]) : 150;
    double secWin4 = argc > 4 ? atof(argv[4]) : 240;
    double tAll = nowSec();
    // startup self-checks (always run)
    {
        AS A; A.init(); A.add(3); A.add(5);
        Ctx c; for (int i = 0; i < 16; i++) c.S.push_back(H[i]); for (int i = 0; i < 7; i++) c.S.push_back(T[i]);
        closure(A, c);
        MUST(allT(A)); MUST(A.n == 2 + 16 + 7); // the known 16-helper set really produces all targets, every helper computable
    }
    buildUniverse();
    printf("hunt_22: universe size=%zu, helper set size=16 (program 1 and program 2 have the SAME helper set)\n", UNIV.size());
    // CONTROL (teeth): with k = |W| allowed the engine must re-find a solution; with nothing removed k=0 succeeds
    {
        std::vector<Task> ctl;
        Task a; a.mask = 0; a.k = 0; a.restrictU = false; ctl.push_back(a);
        unsigned ms[] = {1u << 8, (1u << 5) | (1u << 6), (1u << 10) | (1u << 8), (1u << 11) | (1u << 12) | (1u << 13), (1u << 3) | (1u << 4) | (1u << 5)};
        for (unsigned m : ms) { Task t; t.mask = m; t.k = __builtin_popcount(m); t.restrictU = false; ctl.push_back(t); }
        for (unsigned m : ms) { Task t; t.mask = m; t.k = __builtin_popcount(m); t.restrictU = true; ctl.push_back(t); }
        runPhase("CONTROL_k_equals_W(expect all found)", ctl, 60, 60, true);
        for (auto& t : ctl) MUST(t.status == 1);
        printf("CONTROL passed: %zu/%zu re-found\n", ctl.size(), ctl.size());
    }
    // PART W exhaustive: all subsets of size 1,2,3
    for (int sz = 1; sz <= 3; sz++) {
        std::vector<Task> ts;
        for (unsigned m = 1; m < (1u << 16); m++) if (__builtin_popcount(m) == sz) { Task t; t.mask = m; t.k = sz - 1; t.restrictU = false; ts.push_back(t); }
        std::string nm = "W_size" + std::to_string(sz) + "_all_subsets_unrestricted";
        runPhase(nm.c_str(), ts, 600, 600);
    }
    // contiguous windows helper
    auto windows = [&](int sz) {
        std::vector<unsigned> ms;
        for (int s = 0; s + sz <= 16; s++) { unsigned m1 = 0, m2 = 0; for (int j = 0; j < sz; j++) { m1 |= 1u << (s + j); m2 |= 1u << ORD2[s + j]; } ms.push_back(m1); ms.push_back(m2); }
        std::sort(ms.begin(), ms.end()); ms.erase(std::unique(ms.begin(), ms.end()), ms.end());
        return ms;
    };
    std::vector<unsigned> w4 = windows(4);
    if (argc > 5) { // extra mode: only the restricted size-5 windows, with a longer per-task budget
        double b5 = atof(argv[5]);
        std::vector<Task> ts;
        for (unsigned m : windows(5)) { Task t; t.mask = m; t.k = 4; t.restrictU = true; ts.push_back(t); }
        runPhase("W_size5_contiguous_windows_RESTRICTED_universe_LONG", ts, b5, b5);
        printf("TOTAL successes: %d\nTOTAL seconds=%.2f\n", totalSuccess, nowSec() - tAll);
        return 0;
    }
    {
        std::vector<Task> ts;
        for (unsigned m : w4) { Task t; t.mask = m; t.k = 3; t.restrictU = false; ts.push_back(t); }
        runPhase("W_size4_contiguous_windows_both_orders_unrestricted", ts, secWin4, secWin4);
    }
    // restricted: windows of size 5..7 (new helpers limited to the universe)
    for (int sz = 5; sz <= 7; sz++) {
        std::vector<Task> ts;
        for (unsigned m : windows(sz)) { Task t; t.mask = m; t.k = sz - 1; t.restrictU = true; ts.push_back(t); }
        std::string nm = "W_size" + std::to_string(sz) + "_contiguous_windows_RESTRICTED_universe";
        runPhase(nm.c_str(), ts, phaseR, perTaskR);
    }
    // PART B (heuristic): replace whole structural groups by fewer universe values
    {
        std::vector<Task> ts;
        auto add = [&](std::initializer_list<int> ix) { unsigned m = 0; for (int i : ix) m |= 1u << i; Task t; t.mask = m; t.k = __builtin_popcount(m) - 1; t.restrictU = true; ts.push_back(t); };
        add({1, 2, 3, 4, 5, 6});            // whole power-of-two chain 64..2^58
        add({1, 2, 3, 4, 5, 6, 7});         // chain + 1
        add({0, 1, 2, 3, 4, 5, 6});         // 8 + chain
        add({9, 11, 12, 13, 14, 15});       // whole decimal chain 25..10^12
        add({9, 10, 11, 12, 13, 14, 15});   // decimal chain + 39
        add({0, 7, 8, 9, 10});              // all small numbers except 64
        add({0, 1, 7, 8, 9, 10});           // all small numbers
        add({7, 8, 10, 14, 15});            // offsets + anchors 10^9, 10^12
        add({6, 7, 8, 10, 14, 15});         // offsets + all three anchors
        add({5, 6, 14, 15, 7});             // top of both chains + 1
        add({0, 1, 2, 7, 8, 9, 10, 11});    // everything below 1000 (8 -> 7)
        runPhase("PARTB_structural_groups_RESTRICTED_universe(heuristic)", ts, phaseR, perTaskR);
    }
    // more 4-subsets, unrestricted, until the budget ends (deterministic pseudo-random order)
    {
        std::vector<unsigned> ms;
        for (unsigned m = 1; m < (1u << 16); m++) if (__builtin_popcount(m) == 4 && !std::binary_search(w4.begin(), w4.end(), m)) ms.push_back(m);
        u64 s = 88172645463325252ULL;
        for (size_t i = ms.size(); i > 1; i--) { s ^= s << 13; s ^= s >> 7; s ^= s << 17; std::swap(ms[i - 1], ms[(s >> 11) % i]); }
        std::vector<Task> ts;
        for (unsigned m : ms) { Task t; t.mask = m; t.k = 3; t.restrictU = false; ts.push_back(t); }
        runPhase("W_size4_further_subsets_unrestricted(shuffled, time-boxed)", ts, secExtra4, secExtra4);
    }
    printf("TOTAL successes (a set X with |X| <= |W|-1, i.e. a <= 22-instruction relaxed program): %d\n", totalSuccess);
    printf("BEST instruction count reached: %d\n", totalSuccess ? 22 : 23);
    printf("TOTAL seconds=%.2f\n", nowSec() - tAll);
    return 0;
}
