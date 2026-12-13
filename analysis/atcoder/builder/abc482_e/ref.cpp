// Pairs at distance = diameter D: with D even and center c, vertices at depth D/2 from c in
// different branches of c; with D odd and center edge (c1,c2), depth (D-1)/2 on each side.
#include <bits/stdc++.h>
using namespace std; using ll = long long;
int n; vector<vector<int>> g;
vector<int> bfs(int s, vector<int>& par) { vector<int> d(n, -1); par.assign(n, -1); d[s] = 0; queue<int> q; q.push(s);
    while (!q.empty()) { int v = q.front(); q.pop(); for (int w : g[v]) if (d[w] < 0) { d[w] = d[v] + 1; par[w] = v; q.push(w); } } return d; }
int main() {
    scanf("%d", &n); g.assign(n, {}); for (int i = 0; i < n - 1; i++) { int u, v; scanf("%d %d", &u, &v); u--; v--; g[u].push_back(v); g[v].push_back(u); }
    vector<int> C(n); for (auto& c : C) scanf("%d", &c);
    vector<int> par; auto d0 = bfs(0, par); int a = max_element(d0.begin(), d0.end()) - d0.begin();
    auto da = bfs(a, par); int b = max_element(da.begin(), da.end()) - da.begin(); int D = da[b];
    vector<int> path; for (int v = b; v != -1; v = par[v]) path.push_back(v);
    // groups: list of vertex sets (one per branch); answer = same-colour pairs across groups
    vector<vector<int>> groups;
    auto collect = [&](int root, int block, int depth) {   // vertices at exact depth from root, avoiding block
        vector<int> res; vector<pair<int,int>> st = {{root, block}}; vector<int> dd = {0};
        vector<tuple<int,int,int>> s2 = {{root, block, 0}};
        while (!s2.empty()) { auto [v, p, k] = s2.back(); s2.pop_back(); if (k == depth) { res.push_back(v); continue; }
            for (int w : g[v]) if (w != p) s2.push_back({w, v, k + 1}); }
        return res; };
    if (D % 2 == 0) { int c = path[D / 2]; for (int w : g[c]) groups.push_back(collect(w, c, D / 2 - 1)); }
    else { int c1 = path[D / 2], c2 = path[D / 2 + 1]; groups.push_back(collect(c1, c2, D / 2)); groups.push_back(collect(c2, c1, D / 2)); }
    map<int, ll> tot; ll same = 0;
    for (auto& gr : groups) { map<int, ll> cnt; for (int v : gr) cnt[C[v]]++; for (auto [c, k] : cnt) { same += k * k; tot[c] += k; } }
    ll ans = 0; for (auto [c, k] : tot) ans += k * k; ans = (ans - same) / 2;
    printf("%lld\n", ans);
}
