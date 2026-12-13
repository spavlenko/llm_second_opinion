// X = sum_w I_w. q_w = P(w not shown) = 0 if some card is (w,w), else 2^-deg(w).
// P(neither w nor w') = q_w q_w' unless some card has faces {w,w'} (then 0).
// E[X^2] = S + S^2 - sum p_w^2 - 2 * sum_{distinct card pairs {w,w'}} q_w q_w', p = 1 - q, S = sum p.
#include <bits/stdc++.h>
using namespace std; using ll = long long; const ll MOD = 998244353;
int main() {
    int n; scanf("%d", &n); int V = 2 * n + 1; vector<int> deg(V + 1, 0); vector<bool> self(V + 1, false), seen(V + 1, false); set<pair<int,int>> pr;
    for (int i = 0; i < n; i++) { int a, b; scanf("%d %d", &a, &b); seen[a] = seen[b] = true;
        if (a == b) self[a] = true; else { deg[a]++; deg[b]++; pr.insert({min(a, b), max(a, b)}); } }
    vector<ll> ih(2 * n + 2, 1); ll inv2 = (MOD + 1) / 2; for (int i = 1; i < (int)ih.size(); i++) ih[i] = ih[i - 1] * inv2 % MOD;
    vector<ll> q(V + 1, 1); ll S = 0, S2 = 0;
    for (int w = 1; w <= V; w++) { if (!seen[w]) continue; q[w] = self[w] ? 0 : ih[deg[w]]; ll p = (1 - q[w] + MOD) % MOD; S = (S + p) % MOD; S2 = (S2 + p * p) % MOD; }
    ll ans = (S + S * S % MOD - S2 + MOD) % MOD;
    for (auto [a, b] : pr) ans = (ans - 2 * q[a] % MOD * q[b] % MOD + 2 * MOD) % MOD;
    printf("%lld\n", ans);
}
