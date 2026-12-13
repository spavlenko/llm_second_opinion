// For gap L, d_j = [A_j != A_{j+L}] (1 <= j <= N-L); count length-L windows of d starting at
// s <= N-2L+1 with exactly one 1. Each window holds exactly one multiple p of L; around p find the
// two nearest mismatches on each side by LCP/LCS (rolling hash mod 2^61-1, galloping search).
#include <bits/stdc++.h>
using namespace std; using ll = long long; using u64 = unsigned long long; const u64 MD = (1ULL << 61) - 1;
u64 mul(u64 a, u64 b) { __uint128_t c = (__uint128_t)a * b; u64 r = (u64)(c & MD) + (u64)(c >> 61); return r >= MD ? r - MD : r; }
int n; vector<u64> H, PW;
u64 hs(int i, int k) { u64 h = H[i + k - 1] + MD - mul(H[i - 1], PW[k]); return h >= MD ? h - MD : h; }   // A[i..i+k-1]
template <class F> int gallop(int mx, F eq) { if (mx <= 0 || !eq(1)) return 0; int lo = 1, st = 1;
    while (true) { int nx = min(mx, lo + st); if (nx == lo) return lo; if (eq(nx)) { lo = nx; st *= 2; } else { int hi = nx; while (hi - lo > 1) { int m = (lo + hi) / 2; if (eq(m)) lo = m; else hi = m; } return lo; } } }
int lcp(int i, int j, int mx) { return gallop(mx, [&](int k) { return hs(i, k) == hs(j, k); }); }
int lcs(int i, int j, int mx) { return gallop(mx, [&](int k) { return hs(i - k + 1, k) == hs(j - k + 1, k); }); }
int main() {
    scanf("%d", &n); vector<u64> A(n + 1); for (int i = 1; i <= n; i++) { ll x; scanf("%lld", &x); A[i] = x; }
    mt19937_64 rng(chrono::steady_clock::now().time_since_epoch().count()); u64 B = rng() % (MD - 1000) + 500;
    H.assign(n + 1, 0); PW.assign(n + 1, 1); for (int i = 1; i <= n; i++) { H[i] = (mul(H[i - 1], B) + A[i]) % MD; PW[i] = mul(PW[i - 1], B); }
    ll ans = 0;
    for (int L = 1; 2 * L <= n; L++) {
        int dom = n - L, smax = n - 2 * L + 1;
        for (int p = L; p <= dom; p += L) {
            ll lo = max(1, p - L + 1), hi = min(p, smax); if (lo > hi) continue;
            ll m1 = p + lcp(p, p + L, dom - p + 1), m2 = dom + 2;
            if (m1 <= dom) m2 = m1 + 1 + lcp(m1 + 1, m1 + 1 + L, dom - m1);
            ll b1 = p - 1 - lcs(p - 1, p - 1 + L, p - 1), b2 = -1;
            if (b1 >= 1) b2 = b1 - 1 - lcs(b1 - 1, b1 - 1 + L, b1 - 1);
            ll x = max({lo, b1 + 1, m1 - L + 1}), y = min(hi, m2 - L); if (x <= y) ans += y - x + 1;
            x = max(lo, b2 + 1); y = min({hi, b1, m1 - L}); if (x <= y) ans += y - x + 1;
        }
    }
    printf("%lld\n", ans);
}
