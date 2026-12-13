// Fewer digits is smaller (no zeros), so the best walk is a shortest path; among those, compare
// lexicographically. Layer by layer: key(v) = min over (u->v, dist[u]+1 == dist[v]) of
// (rank[u], c); sort the layer by key to rank it. Value mod p follows the chosen edge.
#include <bits/stdc++.h>
using namespace std; using ll = long long; const ll MOD = 998244353;
int main() {
    int n, m; scanf("%d %d", &n, &m); vector<vector<pair<int,int>>> g(n), rg(n);
    for (int i = 0; i < m; i++) { int a, b, c; scanf("%d %d %d", &a, &b, &c); a--; b--; g[a].push_back({b, c}); rg[b].push_back({a, c}); }
    vector<int> dist(n, -1); dist[0] = 0; vector<vector<int>> layers = {{0}};
    while (true) { vector<int> nx; for (int u : layers.back()) for (auto [v, c] : g[u]) if (dist[v] < 0) { dist[v] = dist[u] + 1; nx.push_back(v); }
        if (nx.empty()) break; layers.push_back(nx); }
    vector<ll> rk(n, 0), val(n, 0);
    for (size_t L = 1; L < layers.size(); L++) {
        vector<tuple<ll,int,int>> key;   // (rank of parent, digit, v)
        for (int v : layers[L]) { pair<ll,int> best = {LLONG_MAX, 10}; int bu = -1;
            for (auto [u, c] : rg[v]) if (dist[u] == dist[v] - 1 && make_pair(rk[u], c) < best) { best = {rk[u], c}; bu = u; }
            val[v] = (val[bu] * 10 + best.second) % MOD; key.push_back({best.first, best.second, v}); }
        sort(key.begin(), key.end()); ll r = -1; pair<ll,int> prev = {-1, -1};
        for (auto [a, c, v] : key) { if (make_pair(a, c) != prev) { r++; prev = {a, c}; } rk[v] = r; }
    }
    string out; for (int v = 1; v < n; v++) out += to_string(val[v]) + "\n"; fputs(out.c_str(), stdout);
}
