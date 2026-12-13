// x_i = number of operations on i; y_j = sum of x over multiples of j = C - A_j. Moebius over
// multiples: x_j = m_j * C - b_j with m_j = sum_{k<=N/j} mu(k), b_j = sum_k mu(k) A_{jk}.
// Feasible C is an interval; the total operation count is y_1 = C - A_1, so take the least C.
#include <bits/stdc++.h>
using namespace std; using ll = long long;
ll fdiv(ll a, ll b) { ll q = a / b; if ((a % b != 0) && ((a < 0) != (b < 0))) q--; return q; }
ll cdiv(ll a, ll b) { return -fdiv(-a, b); }
int main() {
    int n; scanf("%d", &n); vector<ll> a(n + 1); for (int i = 1; i <= n; i++) scanf("%lld", &a[i]);
    vector<int> mu(n + 1, 1), isc(n + 1, 0); vector<int> pr;
    mu[1] = 1; vector<int> lp(n + 1, 0);
    for (int i = 2; i <= n; i++) { if (!lp[i]) { lp[i] = i; pr.push_back(i); mu[i] = -1; }
        for (int p : pr) { if (p > lp[i] || (ll)i * p > n) break; lp[i * p] = p; mu[i * p] = (p == lp[i]) ? 0 : -mu[i]; } }
    vector<ll> M(n + 1, 0); for (int i = 1; i <= n; i++) M[i] = M[i - 1] + mu[i];
    ll lo = *max_element(a.begin() + 1, a.end()), hi = LLONG_MAX;
    for (int j = 1; j <= n; j++) {
        ll m = M[n / j], b = 0;
        for (int k = 1; (ll)j * k <= n; k++) if (mu[k]) b += mu[k] * a[j * k];
        if (m > 0) lo = max(lo, cdiv(b, m));
        else if (m < 0) hi = min(hi, fdiv(b, m));
        else if (b > 0) { puts("-1"); return 0; }
    }
    if (lo > hi) puts("-1"); else printf("%lld\n", lo - a[1]);
}
