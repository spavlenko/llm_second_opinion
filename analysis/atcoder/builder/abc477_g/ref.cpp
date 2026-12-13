// Mo's algorithm on a tree (Euler tour with in/out times; the LCA added separately). Keep
// cnt[value] and num[f] = number of values with count f, plus block sums of num for range sums.
#include <bits/stdc++.h>
using namespace std;
int n, q, LOG = 18; vector<int> x, tin, tout, ord, dep; vector<vector<int>> g, up;
int lca(int a, int b) { if (dep[a] < dep[b]) swap(a, b); for (int k = LOG - 1; k >= 0; k--) if (dep[a] - (1 << k) >= dep[b]) a = up[k][a];
    if (a == b) return a; for (int k = LOG - 1; k >= 0; k--) if (up[k][a] != up[k][b]) { a = up[k][a]; b = up[k][b]; } return up[0][a]; }
int main() {
    scanf("%d %d", &n, &q); x.resize(n); for (auto& v : x) scanf("%d", &v);
    g.assign(n, {}); for (int i = 0; i < n - 1; i++) { int u, v; scanf("%d %d", &u, &v); u--; v--; g[u].push_back(v); g[v].push_back(u); }
    tin.assign(n, 0); tout.assign(n, 0); dep.assign(n, 0); up.assign(LOG, vector<int>(n, 0));
    { vector<pair<int,int>> st = {{0, -1}}; vector<size_t> it(n, 0);   // iterative DFS
      vector<int> par(n, 0); while (!st.empty()) { auto [v, p] = st.back();
        if (it[v] == 0) { tin[v] = ord.size(); ord.push_back(v); par[v] = p < 0 ? 0 : p; }
        if (it[v] < g[v].size()) { int w = g[v][it[v]++]; if (w != p) { dep[w] = dep[v] + 1; st.push_back({w, v}); } }
        else { tout[v] = ord.size(); ord.push_back(v); st.pop_back(); } }
      up[0] = par; for (int k = 1; k < LOG; k++) for (int v = 0; v < n; v++) up[k][v] = up[k - 1][up[k - 1][v]]; }
    struct Qr { int l, r, extra, a, b, id; }; vector<Qr> qs(q);
    for (int i = 0; i < q; i++) { int s, t, a, b; scanf("%d %d %d %d", &s, &t, &a, &b); s--; t--;
        if (tin[s] > tin[t]) swap(s, t); int c = lca(s, t);
        if (c == s) qs[i] = {tin[s], tin[t], -1, a, b, i}; else qs[i] = {tout[s], tin[t], c, a, b, i}; }
    int B = max(1, (int)(2 * n / sqrt((double)q + 1))); 
    sort(qs.begin(), qs.end(), [&](const Qr& u, const Qr& v) { int bu = u.l / B, bv = v.l / B; if (bu != bv) return bu < bv; return (bu & 1) ? u.r > v.r : u.r < v.r; });
    int S = max(1, (int)sqrt((double)n)); vector<int> cnt(n + 2, 0), num(n + 2, 0), blk(n / S + 2, 0); vector<char> in(n, 0);
    auto chg = [&](int f, int d) { if (f > 0) { num[f] += d; blk[f / S] += d; } };
    auto toggle = [&](int v) { int c = cnt[x[v]]; chg(c, -1); c += in[v] ? -1 : 1; in[v] ^= 1; cnt[x[v]] = c; chg(c, 1); };
    auto rsum = [&](int a, int b) { b = min(b, n); long long s = 0; if (a > b) return 0LL; int ba = a / S, bb = b / S;
        if (ba == bb) { for (int f = a; f <= b; f++) s += num[f]; return s; }
        for (int f = a; f < (ba + 1) * S; f++) s += num[f]; for (int k = ba + 1; k < bb; k++) s += blk[k]; for (int f = bb * S; f <= b; f++) s += num[f]; return s; };
    vector<long long> ans(q); int cl = 0, cr = -1;
    for (auto& z : qs) { while (cr < z.r) toggle(ord[++cr]); while (cl > z.l) toggle(ord[--cl]); while (cr > z.r) toggle(ord[cr--]); while (cl < z.l) toggle(ord[cl++]);
        if (z.extra >= 0) toggle(z.extra); ans[z.id] = rsum(z.a, z.b); if (z.extra >= 0) toggle(z.extra); }
    string out; for (auto v : ans) out += to_string(v) + "\n"; fputs(out.c_str(), stdout);
}
