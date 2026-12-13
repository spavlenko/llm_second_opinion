// A painted rectangle R gives the state determined by W∩R (W = white cells). Distinct nonempty
// W∩R correspond one-to-one to rectangles B with white cells on each of B's four sides inside B
// (B = bounding box of W∩B). Count those with H <= W over row pairs: O(H^2 W). Answer = 1 + count.
#include <bits/stdc++.h>
using namespace std; using ll = long long;
int main() {
    int H, W; scanf("%d %d", &H, &W); vector<string> g(H); static char buf[200005];
    for (auto& s : g) { scanf("%s", buf); s = buf; }
    if (H > W) { vector<string> t(W, string(H, '#')); for (int i = 0; i < H; i++) for (int j = 0; j < W; j++) t[j][i] = g[i][j]; g = t; swap(H, W); }
    vector<vector<int>> nw(H, vector<int>(W + 1, W));   // next white column at or after c
    for (int i = 0; i < H; i++) for (int c = W - 1; c >= 0; c--) nw[i][c] = g[i][c] == '.' ? c : nw[i][c + 1];
    ll total = 0; vector<char> ok(W); vector<int> suf(W + 1);
    for (int r1 = 0; r1 < H; r1++) {
        fill(ok.begin(), ok.end(), 0);
        for (int r2 = r1; r2 < H; r2++) {
            for (int c = 0; c < W; c++) ok[c] |= g[r2][c] == '.';
            suf[W] = 0; for (int c = W - 1; c >= 0; c--) suf[c] = suf[c + 1] + ok[c];
            for (int c = 0; c < W; c++) if (ok[c]) {
                int need = max(nw[r1][c], nw[r2][c]);
                if (need < W) total += suf[need];
            }
        }
    }
    printf("%lld\n", total + 1);
}
