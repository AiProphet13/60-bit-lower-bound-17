// oracle_small.cpp - deliberately simple exact decision oracle for SMALL instances
// of the generalised register puzzle (relaxed model: any number of values kept).
//
// Build: g++ -O3 -std=c++17 -static -o oracle_small.exe oracle_small.cpp
//
// Input (stdin or file argv[1]), one instance per line:
//   <id> <lim> <NH> <ns> <nt> <start_1..start_ns> <target_1..target_nt>
// Output, one line per instance: <id> HIT | <id> EXCLUDED | <id> TIMEOUT | <id> ERROR
// argv[2] = per-instance time budget in seconds (default 20).
//
// Method: plain depth-first search over states (sorted set of available values,
// helpers used). From every state EVERY instruction v = a op b is tried
// (a, b available, op in + - * exact-division, 1 <= v <= lim, v not available).
// v a target -> free; otherwise costs one helper (budget NH).
// Only prunings: the memo table (smallest helpers-used seen per value set) and
// the helper budget. No closure, no inverse tricks, no bounds, no symmetry.

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>

#define MUST(x) do { if (!(x)) { std::cerr << "FAIL " #x "\n"; std::abort(); } } while(0)

typedef unsigned long long u64;
typedef std::vector<u64> Vec;

static u64 LIM;
static int NH;
static Vec TARGETS;                       // sorted
static std::unordered_map<std::string, int> MEMO;
static std::chrono::steady_clock::time_point T0;
static double BUDGET = 20.0;
static bool TIMED_OUT;
static u64 NODES;

static bool is_target(u64 v) {
    return std::binary_search(TARGETS.begin(), TARGETS.end(), v);
}
static bool has(const Vec& s, u64 v) {
    return std::binary_search(s.begin(), s.end(), v);
}
static std::string key_of(const Vec& s) {
    return std::string((const char*)s.data(), s.size() * sizeof(u64));
}

// returns true iff all targets can be completed from state s with `used` helpers spent
static bool dfs(const Vec& s, int used) {
    if (TIMED_OUT) return false;
    if ((++NODES & 1023ULL) == 0) {
        double el = std::chrono::duration<double>(std::chrono::steady_clock::now() - T0).count();
        if (el > BUDGET) { TIMED_OUT = true; return false; }
    }
    bool all = true;
    for (u64 t : TARGETS) if (!has(s, t)) { all = false; break; }
    if (all) return true;

    std::string k = key_of(s);
    auto it = MEMO.find(k);
    if (it != MEMO.end()) {
        if (it->second <= used) return false;   // already explored with at least as much budget left
        it->second = used;
    } else {
        MEMO.emplace(k, used);
    }

    const size_t n = s.size();
    for (size_t i = 0; i < n; i++) {
        for (size_t j = 0; j < n; j++) {
            const u64 a = s[i], b = s[j];
            for (int op = 0; op < 4; op++) {
                u64 v = 0;
                bool ok = false;
                if (op == 0) {                       // a + b
                    if (a <= LIM && b <= LIM - a) { v = a + b; ok = true; }
                } else if (op == 1) {                // a - b
                    if (a > b) { v = a - b; ok = true; }
                } else if (op == 2) {                // a * b
                    if (a <= LIM / b) { v = a * b; ok = true; }
                } else {                             // a / b exact
                    if (a % b == 0) { v = a / b; ok = true; }
                }
                if (!ok) continue;
                if (v < 1 || v > LIM) continue;
                if (has(s, v)) continue;
                int nu = used;
                if (!is_target(v)) {
                    if (used >= NH) continue;        // helper budget
                    nu = used + 1;
                }
                Vec t(s);
                t.insert(std::upper_bound(t.begin(), t.end(), v), v);
                if (dfs(t, nu)) return true;
                if (TIMED_OUT) return false;
            }
        }
    }
    return false;
}

int main(int argc, char** argv) {
    std::ifstream fin;
    std::istream* in = &std::cin;
    if (argc >= 2 && std::string(argv[1]) != "-") {
        fin.open(argv[1]);
        MUST(fin.good());
        in = &fin;
    }
    if (argc >= 3) { BUDGET = std::atof(argv[2]); MUST(BUDGET > 0.0); }

    std::string line;
    while (std::getline(*in, line)) {
        std::istringstream ss(line);
        std::string id;
        if (!(ss >> id)) continue;                   // blank line
        if (id[0] == '#') continue;                  // comment line
        long long lim = 0, nh = -1, ns = 0, nt = 0;
        bool good = bool(ss >> lim >> nh >> ns >> nt);
        good = good && lim >= 1 && lim <= 1000000000000000000LL && nh >= 0 && ns >= 1 && nt >= 1
                    && ns <= 64 && nt <= 64 && nh <= 64;
        Vec st, tg;
        if (good) {
            for (long long i = 0; i < ns && good; i++) {
                long long x; if (!(ss >> x) || x < 1 || x > lim) good = false; else st.push_back((u64)x);
            }
            for (long long i = 0; i < nt && good; i++) {
                long long x; if (!(ss >> x) || x < 1 || x > lim) good = false; else tg.push_back((u64)x);
            }
            std::string extra;
            if (good && (ss >> extra)) good = false; // trailing junk
        }
        if (good) {
            std::sort(st.begin(), st.end());
            st.erase(std::unique(st.begin(), st.end()), st.end());
            std::sort(tg.begin(), tg.end());
            if (std::adjacent_find(tg.begin(), tg.end()) != tg.end()) good = false;   // targets distinct
            for (u64 t : tg) if (std::binary_search(st.begin(), st.end(), t)) good = false; // not a start
        }
        if (!good) {
            std::cerr << "bad instance line: " << line << "\n";
            std::cout << id << " ERROR" << std::endl;
            continue;
        }
        LIM = (u64)lim; NH = (int)nh; TARGETS = tg;
        MEMO.clear(); TIMED_OUT = false; NODES = 0;
        T0 = std::chrono::steady_clock::now();
        bool hit = dfs(st, 0);
        if (hit) std::cout << id << " HIT" << std::endl;            // a found program is valid even near the deadline
        else if (TIMED_OUT) std::cout << id << " TIMEOUT" << std::endl;
        else std::cout << id << " EXCLUDED" << std::endl;
    }
    return 0;
}
