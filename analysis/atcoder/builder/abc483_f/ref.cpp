// sum (x+A_i) mod B_i = N x + sum A - F(x), F(x) = sum_i B_i floor((x+A_i)/B_i). The floor steps
// up at t = kB - A (k >= 1, t >= 1): a difference array D. Per B value, either scan t = 1..X with
// a residue table (cost X) or stride over each distinct A (cost distinct * X / B), whichever is less.
#include <bits/stdc++.h>
using namespace std; using ll = long long;
int main() {
    int n; scanf("%d", &n); const int X = 500000; vector<vector<pair<int,int>>> byB(X + 1); ll sumA = 0;
    vector<int> A(n), Bv(n); for (int i = 0; i < n; i++) { scanf("%d %d", &A[i], &Bv[i]); sumA += A[i]; byB[Bv[i]].push_back({A[i], 1}); }
    vector<ll> D(X + 2, 0); vector<ll> W;
    for (int b = 1; b <= X; b++) { auto& v = byB[b]; if (v.empty()) continue;
        sort(v.begin(), v.end()); vector<pair<int,ll>> d; for (auto [a, c] : v) { if (!d.empty() && d.back().first == a) d.back().second++; else d.push_back({a, 1}); }
        double strided = (double)d.size() * X / b;
        if (strided <= X) { for (auto [a, c] : d) for (ll t = b - a; t <= X; t += b) D[t] += c * b; }
        else { W.assign(b, 0); for (auto [a, c] : d) W[(b - a) % b] += c * b; int r = 1 % b; for (int t = 1; t <= X; t++) { D[t] += W[r]; if (++r == b) r = 0; } }
    }
    for (int t = 1; t <= X; t++) D[t] += D[t - 1];
    int q; scanf("%d", &q); string out;
    while (q--) { ll x; scanf("%lld", &x); out += to_string((ll)n * x + sumA - D[x]) + "\n"; }
    fputs(out.c_str(), stdout);
}
