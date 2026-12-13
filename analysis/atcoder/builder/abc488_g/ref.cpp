// S(n, a) = sum_{i<=n} floor(i a). a >= 1: subtract k = floor(a), add k n(n+1)/2. a in (0,1),
// irrational: S(n, a) = n m - S(m, 1/a), m = floor(n a). a = (sqrt D + P)/Q with Q | D - P^2,
// so 1/a = (sqrt D - P)/((D - P^2)/Q) stays in that form (continued-fraction state).
#include <bits/stdc++.h>
using namespace std; using ll = long long; using L = __int128; const ll MOD = 998244353;
L fdiv(L a, L b) { if (b < 0) { a = -a; b = -b; } L q = a / b; if (a % b != 0 && a < 0) q--; return q; }
L isq(L x) { L y = (L)sqrtl((long double)x); while (y > 0 && y * y > x) y--; while ((y + 1) * (y + 1) <= x) y++; return y; }
ll solve(ll n, ll D) {
    ll r = (ll)isq(D); L tri = (L)n * (n + 1) / 2;
    if (r * r == D) return (ll)((L)r % MOD * (tri % MOD) % MOD);
    L P = 0, Q = 1, acc = 0; int sg = 1; L N = n;
    while (N > 0) {
        L k = Q > 0 ? fdiv(r + P, Q) : fdiv(-r - 1 - P, -Q);
        L t = N * (N + 1) / 2 % MOD; acc += sg * (k % MOD * t % MOD); P -= k * Q;
        L R = isq(N * N * D); L m = Q > 0 ? fdiv(R + N * P, Q) : fdiv(-R - 1 - N * P, -Q);
        acc += sg * (N % MOD * (m % MOD) % MOD); acc %= MOD;
        sg = -sg; L Q2 = (D - P * P) / Q; P = -P; Q = Q2; N = m;
    }
    return (ll)((acc % MOD + MOD) % MOD);
}
int main() { int T; scanf("%d", &T); string out; while (T--) { ll n, a; scanf("%lld %lld", &n, &a); out += to_string(solve(n, a)) + "\n"; } fputs(out.c_str(), stdout); }
