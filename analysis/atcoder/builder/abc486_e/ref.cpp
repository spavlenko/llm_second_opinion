// Sort edges by weight; within a group of equal weight, update both endpoints from values taken
// before the group: best[v] = max(best[v], old[u] + c).
#include <bits/stdc++.h>
using namespace std; using ll = long long;
int main() {
    int T; scanf("%d", &T); string out;
    while (T--) { int n, m; scanf("%d %d", &n, &m); vector<array<ll,3>> E(m);
        for (auto& e : E) { scanf("%lld %lld %lld", &e[1], &e[2], &e[0]); e[1]--; e[2]--; }
        sort(E.begin(), E.end()); vector<ll> best(n, 0); ll ans = 0;
        for (int i = 0; i < m;) { int j = i; while (j < m && E[j][0] == E[i][0]) j++;
            vector<pair<int,ll>> upd; for (int k = i; k < j; k++) { auto [c, u, v] = E[k]; upd.push_back({v, best[u] + c}); upd.push_back({u, best[v] + c}); }
            for (auto [v, x] : upd) { best[v] = max(best[v], x); ans = max(ans, x); } i = j; }
        out += to_string(ans) + "\n"; }
    fputs(out.c_str(), stdout);
}
