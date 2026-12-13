// The undetermined set after step k is exactly the participants whose correctness prefix equals
// the decision path (0 = accept step, 1 = reject step). Keep a trie of correctness strings with
// counts; each query re-inserts one string and walks the path in O(K).
#include <bits/stdc++.h>
using namespace std;
int N, M, K; vector<array<int,2>> ch; vector<int> cnt;
int node() { ch.push_back({-1, -1}); cnt.push_back(0); return ch.size() - 1; }
void add(const string& c, int d) { int v = 0; cnt[v] += d;
    for (int k = 0; k < K; k++) { int b = c[k] - '0'; if (ch[v][b] < 0) { int u = node(); ch[v][b] = u; } v = ch[v][b]; cnt[v] += d; } }
int main() {
    scanf("%d %d %d", &N, &M, &K); vector<string> S(N); static char buf[256];
    scanf("%s", buf); string T = buf; for (auto& s : S) { scanf("%s", buf); s = buf; }
    vector<string> C(N, string(K, '0'));
    ch.reserve(8000000); cnt.reserve(8000000); node();
    for (int i = 0; i < N; i++) { for (int k = 0; k < K; k++) C[i][k] = S[i][k] == T[k] ? '1' : '0'; add(C[i], 1); }
    int q; scanf("%d", &q); string out;
    while (q--) {
        int i, j; scanf("%d %d", &i, &j); i--; j--;
        add(C[i], -1); C[i][j] ^= 1; add(C[i], 1);
        int v = 0, qual = 0; bool pass = false;
        for (int k = 0; k < K; k++) {
            int c1 = (v >= 0 && ch[v][1] >= 0) ? cnt[ch[v][1]] : 0;
            int step = (qual + c1 <= M) ? 0 : 1;   // 0: correct ones qualify; 1: incorrect ones drop
            if (step == 0) qual += c1;
            int b = C[i][k] - '0';
            if (b != step) { pass = (step == 0 && b == 1); break; }
            v = (v >= 0) ? ch[v][step] : -1;
        }
        out += pass ? "Yes\n" : "No\n";
    }
    fputs(out.c_str(), stdout);
}
