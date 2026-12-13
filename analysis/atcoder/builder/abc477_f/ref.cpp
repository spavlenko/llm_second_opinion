// black(A..B, C..D) = F(D) - F(C-1), F(x) = sum over rows of black cells in columns 1..x.
// Per row: 0 below L, x-L+1 inside, R-L+1 above. Sweep x with two Fenwick trees (x-coefficient
// and constant) over row index.
#include <bits/stdc++.h>
using namespace std; using ll = long long;
int n; struct BIT { vector<ll> t; void init(int n) { t.assign(n + 1, 0); } void add(int i, ll v) { for (; i <= n; i += i & -i) t[i] += v; } ll sum(int i) { ll s = 0; for (; i > 0; i -= i & -i) s += t[i]; return s; } } bx, bc;
int main() {
    int m, q; scanf("%d %d %d", &n, &m, &q); vector<int> L(n + 1), R(n + 1);
    for (int i = 1; i <= n; i++) scanf("%d %d", &L[i], &R[i]);
    vector<vector<int>> at(m + 2);   // rows changing state at x
    for (int i = 1; i <= n; i++) { at[L[i]].push_back(i); at[R[i] + 1].push_back(-i); }
    vector<array<int,4>> Q(q); vector<ll> ans(q, 0);
    vector<vector<pair<int,int>>> ev(m + 1);   // (query, sign)
    for (int k = 0; k < q; k++) { auto& z = Q[k]; scanf("%d %d %d %d", &z[0], &z[1], &z[2], &z[3]); ev[z[3]].push_back({k, 1}); ev[z[2] - 1].push_back({k, -1}); }
    bx.init(n); bc.init(n);
    for (int x = 0; x <= m; x++) {
        for (int e : at[x]) { if (e > 0) { bx.add(e, 1); bc.add(e, 1 - L[e]); } else { int i = -e; bx.add(i, -1); bc.add(i, -(1 - L[i])); bc.add(i, R[i] - L[i] + 1); } }
        for (auto [k, sg] : ev[x]) { int a = Q[k][0], b = Q[k][1];
            ll v = (bx.sum(b) - bx.sum(a - 1)) * x + (bc.sum(b) - bc.sum(a - 1)); ans[k] += sg * v; }
    }
    string out; for (ll v : ans) out += to_string(v) + "\n"; fputs(out.c_str(), stdout);
}
