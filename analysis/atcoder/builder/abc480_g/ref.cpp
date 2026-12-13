// dp[i] = min_{j<=i-2} dp[j] + max(A[j+1..i]) - min(A[j+1..i]). Lazy segment tree over j holds
// dp[j] + max - min; monotonic stacks turn max/min changes into range adds.
#include <bits/stdc++.h>
using namespace std; using ll = long long; const ll INF = (ll)1e18;
int sz; vector<ll> mn, lz;
void apply(int x, ll v) { mn[x] += v; lz[x] += v; }
void push(int x) { if (lz[x]) { apply(2 * x, lz[x]); apply(2 * x + 1, lz[x]); lz[x] = 0; } }
void add(int x, int l, int r, int ql, int qr, ll v) { if (qr < l || r < ql) return; if (ql <= l && r <= qr) { apply(x, v); return; } push(x); int m = (l + r) / 2; add(2 * x, l, m, ql, qr, v); add(2 * x + 1, m + 1, r, ql, qr, v); mn[x] = min(mn[2 * x], mn[2 * x + 1]); }
void setv(int x, int l, int r, int p, ll v) { if (l == r) { mn[x] = v; return; } push(x); int m = (l + r) / 2; if (p <= m) setv(2 * x, l, m, p, v); else setv(2 * x + 1, m + 1, r, p, v); mn[x] = min(mn[2 * x], mn[2 * x + 1]); }
ll query(int x, int l, int r, int ql, int qr) { if (qr < l || r < ql) return INF * 4; if (ql <= l && r <= qr) return mn[x]; push(x); int m = (l + r) / 2; return min(query(2 * x, l, m, ql, qr), query(2 * x + 1, m + 1, r, ql, qr)); }
int main() {
    int n; scanf("%d", &n); vector<ll> a(n + 1); for (int i = 1; i <= n; i++) scanf("%lld", &a[i]);
    sz = n; mn.assign(4 * n + 4, INF); lz.assign(4 * n + 4, 0);
    vector<ll> dp(n + 1, INF); dp[0] = 0;
    vector<tuple<ll,int,int>> mx, mi;   // (value, lo, hi) over j
    for (int i = 1; i <= n; i++) {
        setv(1, 0, n - 1, i - 1, dp[i - 1]);
        int lo = i - 1;
        while (!mx.empty() && get<0>(mx.back()) <= a[i]) { auto [v, l, h] = mx.back(); mx.pop_back(); add(1, 0, n - 1, l, h, a[i] - v); lo = l; }
        mx.push_back({a[i], lo, i - 1});
        lo = i - 1;
        while (!mi.empty() && get<0>(mi.back()) >= a[i]) { auto [v, l, h] = mi.back(); mi.pop_back(); add(1, 0, n - 1, l, h, v - a[i]); lo = l; }
        mi.push_back({a[i], lo, i - 1});
        if (i >= 2) dp[i] = min(INF, query(1, 0, n - 1, 0, i - 2));
    }
    printf("%lld\n", dp[n]);
}
