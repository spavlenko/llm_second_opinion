// Optimal play: flip the card known to hold x if any, otherwise an unknown card. Unknown cards are
// revealed in a uniformly random order; value v is found by a fresh flip iff it is a left-to-right
// record of the reveal positions. Ops = 2N - records, and P(records = r) = c(N, r) / N!
// (unsigned Stirling numbers of the first kind: coefficients of x(x+1)...(x+N-1)).
#include <bits/stdc++.h>
#include <atcoder/convolution>
#include <atcoder/modint>
using namespace std; using mint = atcoder::modint998244353;
vector<mint> prod(int lo, int hi) {   // product of (x + i) for i in [lo, hi)
    if (hi - lo == 1) return {mint(lo), mint(1)};
    int mid = (lo + hi) / 2; return atcoder::convolution(prod(lo, mid), prod(mid, hi));
}
int main() {
    long long n, k; cin >> n >> k; long long r = 2 * n - k;
    if (r < 1 || r > n) { cout << 0 << endl; return 0; }
    vector<mint> p = prod(0, n); mint f = 1; for (int i = 1; i <= n; i++) f *= i;
    cout << (p[r] / f).val() << endl;
}
