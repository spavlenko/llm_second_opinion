// ops = D + (crossing pairs) - 2 * (crossing pairs moving in opposite directions), D = total
// displacement. A swap of two people heading opposite ways saves a step; any other crossing
// pushes one of them back a step. Count both kinds with Fenwick trees.
#include <bits/stdc++.h>
using namespace std; using ll = long long;
struct BIT { int n; vector<int> t; BIT(int n): n(n), t(n + 1, 0) {} void add(int i) { for (i++; i <= n; i += i & -i) t[i]++; } int sum(int i) { int s = 0; for (; i > 0; i -= i & -i) s += t[i]; return s; } };
int main() {
    int n; scanf("%d", &n); vector<ll> S(n), T(n); for (auto& v : S) scanf("%lld", &v); for (auto& v : T) scanf("%lld", &v);
    ll D = 0; for (int i = 0; i < n; i++) D += llabs(S[i] - T[i]);
    vector<int> o(n); iota(o.begin(), o.end(), 0); sort(o.begin(), o.end(), [&](int a, int b) { return S[a] < S[b]; });
    vector<ll> ts(T); sort(ts.begin(), ts.end()); auto rk = [&](ll v) { return int(lower_bound(ts.begin(), ts.end(), v) - ts.begin()); };
    BIT all(n), right(n); ll inv = 0, good = 0;
    for (int k = 0; k < n; k++) { int j = o[k]; int r = rk(T[j]);
        inv += k - all.sum(r + 1);                       // earlier i with T_i > T_j
        if (T[j] < S[j]) good += right.sum(n) - right.sum(r + 1);   // earlier right-movers with T_i > T_j
        all.add(r); if (T[j] > S[j]) right.add(r); }
    printf("%lld\n", D + inv - 2 * good);
}
