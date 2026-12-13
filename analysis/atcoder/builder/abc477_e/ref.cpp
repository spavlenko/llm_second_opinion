// Dijkstra from the hub gives d_i. A path either avoids the hub (one of the two arcs) or uses it
// (at least d_S + d_T). Arcs from prefix sums.
#include <bits/stdc++.h>
using namespace std; using ll = long long;
int main() {
    int n, q; scanf("%d %d", &n, &q); vector<ll> A(n), B(n);
    for (auto& x : A) scanf("%lld", &x); for (auto& x : B) scanf("%lld", &x);
    vector<ll> d(B); priority_queue<pair<ll,int>, vector<pair<ll,int>>, greater<>> pq;
    for (int i = 0; i < n; i++) pq.push({d[i], i});
    while (!pq.empty()) { auto [w, v] = pq.top(); pq.pop(); if (w != d[v]) continue;
        int nb[2] = {(v + 1) % n, (v + n - 1) % n}; ll c[2] = {A[v], A[(v + n - 1) % n]};
        for (int k = 0; k < 2; k++) if (d[v] + c[k] < d[nb[k]]) { d[nb[k]] = d[v] + c[k]; pq.push({d[nb[k]], nb[k]}); } }
    vector<ll> P(n + 1, 0); for (int i = 0; i < n; i++) P[i + 1] = P[i] + A[i];
    string out;
    while (q--) { int s, t; scanf("%d %d", &s, &t); s--; t--; ll ans;
        if (t == n) ans = d[s];
        else { ll cw = P[t] - P[s], ccw = P[n] - cw; ans = min({cw, ccw, d[s] + d[t]}); }
        out += to_string(ans) + "\n"; }
    fputs(out.c_str(), stdout);
}
