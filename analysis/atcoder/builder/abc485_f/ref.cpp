// Sweep j from M down to 0. Items with c_i <= j are free (always taken). The rest are "paid";
// dp_k[s] = best value of k paid items with original price sum s. It does not depend on j; only the
// feasible window kj+k <= s <= kj+M slides down as j decreases. Circular buffer of size M+1 per k,
// prefix maxima over the window rebuilt after each item insertion.
#include <bits/stdc++.h>
using namespace std; using ll = long long; const ll NEG = LLONG_MIN / 4;
int main() {
    int n, M; scanf("%d %d", &n, &M); vector<int> c(n); vector<ll> v(n); for (int i = 0; i < n; i++) scanf("%d %lld", &c[i], &v[i]);
    int K = min(n, M); int B = M + 1;
    vector<vector<ll>> dp(K + 1, vector<ll>(B, NEG)), pm(K + 1, vector<ll>(B, NEG));
    dp[0][0] = 0; pm[0].assign(B, 0);
    vector<vector<int>> at(M + 1); ll fr = 0; for (int i = 0; i < n; i++) { at[c[i]].push_back(i); fr += v[i]; }
    vector<ll> ans(M + 1);
    auto lo = [&](int k, ll j) { return k * j + k; }; auto hi = [&](int k, ll j) { return k * j + M; };
    for (int j = M; j >= 0; j--) {
        if (j < M) {
            for (int k = 1; k <= K; k++) for (ll s = lo(k, j); s < lo(k, j + 1) && s <= hi(k, j); s++) { dp[k][s % B] = NEG; pm[k][s % B] = NEG; }
            for (int i : at[j + 1]) {   // c_i = j+1 > j: becomes paid
                fr -= v[i];
                for (int k = K - 1; k >= 0; k--) for (ll s = lo(k, j); s <= hi(k, j); s++) {
                    ll cur = dp[k][s % B]; if (cur == NEG) continue; ll s2 = s + c[i];
                    if (s2 >= lo(k + 1, j) && s2 <= hi(k + 1, j)) { ll& t = dp[k + 1][s2 % B]; t = max(t, cur + v[i]); } }
            }
            if (!at[j + 1].empty()) for (int k = 0; k <= K; k++) { ll run = NEG; for (ll s = lo(k, j); s <= hi(k, j); s++) { run = max(run, dp[k][s % B]); pm[k][s % B] = run; } }
        }
        ll best = 0; for (int k = 0; k <= K; k++) if (lo(k, j) <= hi(k, j)) best = max(best, pm[k][hi(k, j) % B]);
        ans[j] = fr + best;
    }
    string out; for (int j = 0; j <= M; j++) out += to_string(ans[j]) + "\n"; fputs(out.c_str(), stdout);
}
