// R_t (residues of divisors of N^t) = R_{t-1} * D(N), and multiplying by D(N) is e_p single
// multiplications by p for each prime p. One BFS round per t; each residue is multiplied by each
// prime once overall (a per-prime queue of residues not yet multiplied), so O(M * omega).
#include <bits/stdc++.h>
using namespace std; using ll = long long;
int main() {
    ll N, M; cin >> N >> M; vector<pair<ll,int>> pf; ll x = N;
    for (ll p = 2; p * p <= x; p++) if (x % p == 0) { int e = 0; while (x % p == 0) { x /= p; e++; } pf.push_back({p, e}); }
    if (x > 1) pf.push_back({x, 1});
    vector<int> ans(M, -1); int P = pf.size(); vector<vector<int>> q(P); vector<size_t> qh(P, 0);
    auto addres = [&](ll r, int t) { if (ans[r] < 0) { ans[r] = t; for (int i = 0; i < P; i++) q[i].push_back(r); return true; } return false; };
    addres(1 % M, 1);
    for (int t = 1;; t++) {
        bool any = false;
        for (int i = 0; i < P; i++) for (int s = 0; s < pf[i].second; s++) {
            size_t end = q[i].size(); ll pm = pf[i].first % M;
            for (; qh[i] < end; qh[i]++) any |= addres(q[i][qh[i]] * pm % M, t);
        }
        if (!any) break;
    }
    string out; for (int k = 0; k < M; k++) out += to_string(ans[k]) + "\n"; fputs(out.c_str(), stdout);
}
