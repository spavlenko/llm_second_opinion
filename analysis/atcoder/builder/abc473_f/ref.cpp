// A = +1, B = -1. T is buildable iff every prefix sum of T is >= 0 (A's are free, each B needs an
// earlier unmatched A). Segment tree of (sum, min prefix).
#include <bits/stdc++.h>
using namespace std;
int n, sz; vector<pair<int,int>> t;
pair<int,int> comb(pair<int,int> a, pair<int,int> b) { return {a.first + b.first, min(a.second, a.first + b.second)}; }
int main() {
    scanf("%d", &n); static char s[600000]; scanf("%s", s);
    sz = 1; while (sz < n) sz <<= 1; t.assign(2 * sz, {0, INT_MAX / 2});
    for (int i = 0; i < n; i++) { int v = s[i] == 'A' ? 1 : -1; t[sz + i] = {v, v}; }
    for (int i = sz - 1; i; i--) t[i] = comb(t[2 * i], t[2 * i + 1]);
    int q; scanf("%d", &q); string out;
    while (q--) {
        int ty; scanf("%d", &ty);
        if (ty == 1) { int i; char c[3]; scanf("%d %s", &i, c); i--; int v = c[0] == 'A' ? 1 : -1;
            int p = sz + i; t[p] = {v, v}; for (p >>= 1; p; p >>= 1) t[p] = comb(t[2 * p], t[2 * p + 1]); }
        else { int l, r; scanf("%d %d", &l, &r); l += sz - 1; r += sz;
            pair<int,int> L = {0, INT_MAX / 2}, R = {0, INT_MAX / 2};
            while (l < r) { if (l & 1) L = comb(L, t[l++]); if (r & 1) R = comb(t[--r], R); l >>= 1; r >>= 1; }
            out += comb(L, R).second >= 0 ? "Yes\n" : "No\n"; }
    }
    fputs(out.c_str(), stdout);
}
