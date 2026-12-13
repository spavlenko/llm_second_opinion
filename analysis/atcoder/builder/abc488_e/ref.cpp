// Largest integer x with #(means < x) < K. Mean of (l,r] < x iff B_r < B_l with B_i = P_i - x*i,
// so the count is the inversion count of B_0..B_N (merge sort).
#include <bits/stdc++.h>
using namespace std; using ll = long long;
vector<ll> B, tmp;
ll inv(int l, int r) { if (r - l <= 1) return 0; int m = (l + r) / 2; ll c = inv(l, m) + inv(m, r); int j = m;
    for (int i = l; i < m; i++) { while (j < r && B[j] < B[i]) j++; c += j - m; }
    merge(B.begin() + l, B.begin() + m, B.begin() + m, B.begin() + r, tmp.begin() + l); copy(tmp.begin() + l, tmp.begin() + r, B.begin() + l); return c; }
int main() {
    int n; ll K; scanf("%d %lld", &n, &K); vector<ll> P(n + 1, 0); for (int i = 1; i <= n; i++) { ll a; scanf("%lld", &a); P[i] = P[i - 1] + a; }
    tmp.resize(n + 1);
    auto cnt = [&](ll x) { B.resize(n + 1); for (int i = 0; i <= n; i++) B[i] = P[i] - x * i; return inv(0, n + 1); };
    ll lo = 1, hi = 1000000001;   // cnt(lo) < K <= cnt(hi)
    while (hi - lo > 1) { ll m = (lo + hi) / 2; if (cnt(m) < K) lo = m; else hi = m; }
    printf("%lld\n", lo);
}
