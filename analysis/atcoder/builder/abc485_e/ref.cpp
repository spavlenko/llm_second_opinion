// BFS over edges (state = last edge). A vertex is expanded at most twice: on the first arrival
// (colour c1) relax every out-edge of another colour; on the first arrival with a colour != c1,
// relax the out-edges of colour c1. Later arrivals add nothing shorter.
#include <bits/stdc++.h>
using namespace std;
int main() {
    int n, m; scanf("%d %d", &n, &m); vector<int> U(m), V(m), C(m); vector<vector<int>> out(n);
    for (int i = 0; i < m; i++) { scanf("%d %d %d", &U[i], &V[i], &C[i]); U[i]--; V[i]--; out[U[i]].push_back(i); }
    vector<int> dist(m, -1), first(n, -1), state(n, 0); deque<int> q;
    auto relax = [&](int v, int d, int only, int skip) { for (int e : out[v]) if (dist[e] < 0 && (only < 0 ? C[e] != skip : C[e] == only)) { dist[e] = d + 1; q.push_back(e); } };
    relax(0, 0, -1, -1); state[0] = 2;
    while (!q.empty()) { int e = q.front(); q.pop_front(); int v = V[e], c = C[e];
        if (state[v] == 0) { state[v] = 1; first[v] = c; relax(v, dist[e], -1, c); }
        else if (state[v] == 1 && c != first[v]) { state[v] = 2; relax(v, dist[e], first[v], -1); } }
    int best = -1; for (int e = 0; e < m; e++) if (V[e] == n - 1 && dist[e] >= 0 && (best < 0 || dist[e] < best)) best = dist[e];
    printf("%d\n", best);
}
