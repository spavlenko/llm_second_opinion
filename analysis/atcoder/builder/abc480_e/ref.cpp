// For each length L (3..19, since L! <= 1e18) and first term a, the product is increasing in d:
// binary search the largest d. Products in __int128 with early exit.
#include <bits/stdc++.h>
using namespace std; using ll = long long; using i128 = __int128;
ll N;
bool ok(ll a, ll d, int L) { i128 p = 1; for (int i = 0; i < L; i++) { p *= (a + (i128)d * i); if (p > N) return false; } return true; }
int main() {
    cin >> N; ll ans = 0;
    for (int L = 3; L <= 20; L++)
        for (ll a = 1; ok(a, 1, L); a++) {
            ll lo = 1, hi = 1; while (ok(a, hi * 2, L)) hi *= 2; hi *= 2;   // ok(lo), !ok(hi)
            while (hi - lo > 1) { ll m = lo + (hi - lo) / 2; if (ok(a, m, L)) lo = m; else hi = m; }
            ans += lo;
        }
    cout << ans << endl;
}
