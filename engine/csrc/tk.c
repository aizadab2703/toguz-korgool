// Fast Toguz Korgool search for labelling and matches.
// Same rules as engine/toguz/rules.py (checked by tests/test_c_engine.py).
// Protocol (stdin -> stdout), one command per line:
//   label <depth> <eval> <20 ints holes+kazans> <tuz0> <tuz1> <to_move>
//       -> "<score> <best_move>"   score from side to move, terminal = +-100000
//   play <depthA> <evalA> <depthB> <evalB> <ms_per_move or 0> <seed> <n_opening> <moves...>
//       -> "<kazan0> <kazan1> <result_for_A_as_player0 : 1/0.5/0>" (A plays player 0)
// eval: 0 = hand-written (kazan diff + 6 per tuz), 1 = linear, 2/3 = mlp in slot 0/1 ("weights <slot> <file>"; linear uses any slot)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include <stdint.h>

#define N 9
#define WIN 82
#define INF 1e9
#define WINSCORE 100000.0

typedef struct { int h[18]; int k[2]; int t[2]; int p; } S; // p = side to move, -1 finished

static int over(const S *s) {
  return s->p == -1 || s->k[0] >= WIN || s->k[1] >= WIN || (s->k[0] == 81 && s->k[1] == 81);
}
static int towner(const S *s, int i) { return s->t[0] == i ? 0 : (s->t[1] == i ? 1 : -1); }
static int legal(const S *s, int *m) {
  if (over(s)) return 0;
  int c = 0, b = s->p * N;
  for (int h = 0; h < N; h++) if (s->h[b + h] > 0 && towner(s, b + h) == -1) m[c++] = h;
  return c;
}
static void finish_if_stuck(S *s) {
  if (over(s)) return;
  int m[9];
  if (legal(s, m) == 0) {
    int q = 1 - s->p;
    for (int i = q * N; i < q * N + N; i++) if (towner(s, i) == -1) { s->k[q] += s->h[i]; s->h[i] = 0; }
    s->p = -1;
  }
}
// returns captured (+100 if tuz) for move ordering
static int apply(S *s, int h) {
  int p = s->p, start = p * N + h, n = s->h[start], last = start, gain = 0;
  s->h[start] = 0;
  if (n == 1) {
    last = (start + 1) % 18;
    int o = towner(s, last);
    if (o != -1) s->k[o]++; else s->h[last]++;
  } else {
    int i = start;
    for (int k = 0; k < n; k++) {
      int o = towner(s, i);
      if (o != -1) s->k[o]++; else s->h[i]++;
      last = i; i = (i + 1) % 18;
    }
  }
  if (last / N != p && towner(s, last) == -1) {
    int c = s->h[last];
    if (c % 2 == 0) { s->k[p] += c; s->h[last] = 0; gain = c; }
    else if (c == 3 && s->t[p] == -1 && last % N != N - 1 && !(s->t[1 - p] != -1 && s->t[1 - p] % N == last % N)) {
      s->t[p] = last; s->k[p] += 3; s->h[last] = 0; gain = 100;
    }
  }
  s->p = 1 - p;
  finish_if_stuck(s);
  return gain;
}

// ---------------- evaluations (side to move's view)
static double hand_eval(const S *s) {
  int p = s->p < 0 ? 0 : s->p;
  return (s->k[p] - s->k[1 - p]) + 6.0 * ((s->t[p] != -1) - (s->t[1 - p] != -1));
}
// MLP input encoding (39): 18 holes from mover's view /20, 2 kazans /82, 9-way tuz one-hot for mover and opponent, side bit
#define NIN 39
typedef struct { int nh1, nh2; double *W1, *B1, *W2, *B2, *W3, B3, scale; float *W1T, *B1f, *W2f, *B2f, *W3f; } Net;
static Net NETS[2]; static double SCALE = 40;
static double LW[NIN + 1]; static int have_lin = 0;
static void encode(const S *s, double *x) {
  int p = s->p < 0 ? 0 : s->p, q = 1 - p, j = 0;
  for (int i = 0; i < N; i++) x[j++] = s->h[p * N + i] / 20.0;
  for (int i = 0; i < N; i++) x[j++] = s->h[q * N + i] / 20.0;
  x[j++] = s->k[p] / 82.0; x[j++] = s->k[q] / 82.0;
  for (int i = 0; i < N; i++) x[j++] = (s->t[p] != -1 && s->t[p] % N == i) ? 1 : 0;   // my tuz (on opp side)
  x[j++] = (double)p;
}
// NOTE: 18 + 2 + 9 + 1 = 30 so far; opponent tuz one-hot adds 9 -> 39
static void encode39(const S *s, double *x) {
  encode(s, x);
  int p = s->p < 0 ? 0 : s->p, q = 1 - p;
  // move side bit to the end
  double side = x[29];
  for (int i = 0; i < N; i++) x[29 + i] = (s->t[q] != -1 && s->t[q] % N == i) ? 1 : 0;
  x[38] = side;
}
static double lin_eval(const S *s) {
  double x[NIN]; encode39(s, x);
  double z = LW[NIN];
  for (int i = 0; i < NIN; i++) z += LW[i] * x[i];
  return z * SCALE;
}
static double mlp_eval(const S *s, int slot) {
  /* Fast path: float weights, first layer stored column-major and summed over the non-zero inputs only
     (the 18 tuz one-hot inputs have at most two ones). Same function as the reference version. */
  Net *n = &NETS[slot]; int nh1 = n->nh1, nh2 = n->nh2;
  double xd[NIN]; encode39(s, xd);
  float a[256], b[256];
  for (int j = 0; j < nh1; j++) a[j] = n->B1f[j];
  for (int i = 0; i < NIN; i++) {
    float xi = (float)xd[i]; if (xi == 0.0f) continue;
    const float *w = n->W1T + i * nh1;
    for (int j = 0; j < nh1; j++) a[j] += w[j] * xi;
  }
  for (int j = 0; j < nh1; j++) a[j] = a[j] > 0 ? a[j] : 0;
  for (int j = 0; j < nh2; j++) { const float *w = n->W2f + j * nh1; float z = n->B2f[j]; for (int i = 0; i < nh1; i++) z += w[i] * a[i]; b[j] = z > 0 ? z : 0; }
  float z = (float)n->B3; for (int i = 0; i < nh2; i++) z += n->W3f[i] * b[i];
  return tanh((double)z) * n->scale;
}
static double evaluate(const S *s, int ev) { return ev == 0 ? hand_eval(s) : ev == 1 ? lin_eval(s) : mlp_eval(s, ev - 2); }

// ---------------- alpha-beta with transposition table
typedef struct { uint64_t key; int depth; double v; int8_t move, flag; } TTE;
#define TTN (1 << 20)
static TTE *TT;
static uint64_t Z[18][128], ZK[2][163], ZT[2][19], ZP[3];
static uint64_t rng64(void) { static uint64_t x = 88172645463325252ULL; x ^= x << 13; x ^= x >> 7; x ^= x << 17; return x; }
static uint64_t hashs(const S *s) {
  uint64_t h = ZP[s->p + 1];
  for (int i = 0; i < 18; i++) h ^= Z[i][s->h[i] & 127];
  h ^= ZK[0][s->k[0]] ^ ZK[1][s->k[1]] ^ ZT[0][s->t[0] + 1] ^ ZT[1][s->t[1] + 1];
  return h;
}
static long nodes; static int stop_flag; static clock_t deadline;
static double terminal(const S *s, int mover, int ply) {
  int a = s->k[mover], b = s->k[1 - mover];
  if (a == b) return 0;
  return a > b ? WINSCORE - ply : -(WINSCORE - ply);
}
static double negamax(const S *s, int depth, double alpha, double beta, int ply, int ev) {
  nodes++;
  if ((nodes & 4095) == 0 && deadline && clock() > deadline) stop_flag = 1;
  if (over(s)) return 0; // callers test children for game end before recursing
  if (depth == 0) return evaluate(s, ev);
  uint64_t key = hashs(s); TTE *e = &TT[key & (TTN - 1)];
  int hint = -1; double a0 = alpha;
  if (e->key == key) {
    hint = e->move;
    if (e->depth >= depth && (e->flag == 0 || (e->flag == 1 && e->v >= beta) || (e->flag == 2 && e->v <= alpha))) return e->v;
  }
  int m[9], n = legal(s, m), gains[9]; S kids[9];
  for (int i = 0; i < n; i++) { kids[i] = *s; gains[i] = apply(&kids[i], m[i]) + (m[i] == hint ? 1000 : 0); }
  // selection-sort ordering by gain
  double best = -INF; int bm = -1;
  for (int c = 0; c < n; c++) {
    int bi = c; for (int i = c + 1; i < n; i++) if (gains[i] > gains[bi]) bi = i;
    int tm = m[c]; m[c] = m[bi]; m[bi] = tm; int tg = gains[c]; gains[c] = gains[bi]; gains[bi] = tg; S tk = kids[c]; kids[c] = kids[bi]; kids[bi] = tk;
    double v;
    if (over(&kids[c])) v = terminal(&kids[c], s->p, ply + 1);
    else v = -negamax(&kids[c], depth - 1, -beta, -alpha, ply + 1, ev);
    if (v > best) { best = v; bm = m[c]; }
    if (v > alpha) alpha = v;
    if (alpha >= beta || stop_flag) break;
  }
  if (!stop_flag) { e->key = key; e->depth = depth; e->v = best; e->move = bm; e->flag = best <= a0 ? 2 : (best >= beta ? 1 : 0); }
  return best;
}
static double search(const S *s, int depth, int ev, int *bestm, double *scores) {
  int m[9], n = legal(s, m); double best = -INF; *bestm = n ? m[0] : -1;
  for (int d = 1; d <= depth; d++) {
    double b = -INF; int bmv = -1;
    for (int i = 0; i < n; i++) {
      S k = *s; apply(&k, m[i]);
      double v = over(&k) ? terminal(&k, s->p, 1) : -negamax(&k, d - 1, -INF, INF, 1, ev);
      if (stop_flag) break;
      if (scores) scores[m[i]] = v;
      if (v > b) { b = v; bmv = m[i]; }
    }
    if (stop_flag) break;
    best = b; *bestm = bmv;
  }
  return best;
}
static double timed_search(const S *s, int ms, int ev, int *bestm) {
  deadline = clock() + (clock_t)((double)ms / 1000.0 * CLOCKS_PER_SEC); stop_flag = 0;
  double v = search(s, 64, ev, bestm, NULL);
  deadline = 0; stop_flag = 0; return v;
}

static void load_weights(const char *path, int slot) {
  FILE *f = fopen(path, "r"); if (!f) { fprintf(stderr, "no weights %s\n", path); return; }
  char kind[16]; if (fscanf(f, "%15s", kind) != 1) return;
  if (!strcmp(kind, "linear")) { if (fscanf(f, "%lf", &SCALE) != 1) return; for (int i = 0; i <= NIN; i++) if (fscanf(f, "%lf", &LW[i]) != 1) return; have_lin = 1; }
  else {
    Net *n = &NETS[slot]; int nh1, nh2;
    if (fscanf(f, "%lf %d %d", &n->scale, &nh1, &nh2) != 3) return;
    n->nh1 = nh1; n->nh2 = nh2;
    double *W1, *B1, *W2, *B2, *W3;
    W1 = malloc(sizeof(double) * nh1 * NIN); B1 = malloc(sizeof(double) * nh1); W2 = malloc(sizeof(double) * nh2 * nh1); B2 = malloc(sizeof(double) * nh2); W3 = malloc(sizeof(double) * nh2);
    for (int i = 0; i < nh1 * NIN; i++) if (fscanf(f, "%lf", &W1[i]) != 1) return;
    for (int i = 0; i < nh1; i++) if (fscanf(f, "%lf", &B1[i]) != 1) return;
    for (int i = 0; i < nh2 * nh1; i++) if (fscanf(f, "%lf", &W2[i]) != 1) return;
    for (int i = 0; i < nh2; i++) if (fscanf(f, "%lf", &B2[i]) != 1) return;
    for (int i = 0; i < nh2; i++) if (fscanf(f, "%lf", &W3[i]) != 1) return;
    if (fscanf(f, "%lf", &n->B3) != 1) return;
    n->W1 = W1; n->B1 = B1; n->W2 = W2; n->B2 = B2; n->W3 = W3;
    n->W1T = malloc(sizeof(float) * nh1 * NIN); n->B1f = malloc(sizeof(float) * nh1); n->W2f = malloc(sizeof(float) * nh2 * nh1);
    n->B2f = malloc(sizeof(float) * nh2); n->W3f = malloc(sizeof(float) * nh2);
    for (int j = 0; j < nh1; j++) for (int i = 0; i < NIN; i++) n->W1T[i * nh1 + j] = (float)W1[j * NIN + i];
    for (int j = 0; j < nh1; j++) n->B1f[j] = (float)B1[j];
    for (int i = 0; i < nh2 * nh1; i++) n->W2f[i] = (float)W2[i];
    for (int i = 0; i < nh2; i++) { n->B2f[i] = (float)B2[i]; n->W3f[i] = (float)W3[i]; }
  }
  fclose(f);
}

int main(void) {
  TT = calloc(TTN, sizeof(TTE));
  for (int i = 0; i < 18; i++) for (int j = 0; j < 128; j++) Z[i][j] = rng64();
  for (int i = 0; i < 2; i++) { for (int j = 0; j < 163; j++) ZK[i][j] = rng64(); for (int j = 0; j < 19; j++) ZT[i][j] = rng64(); }
  for (int i = 0; i < 3; i++) ZP[i] = rng64();
  char cmd[32]; char path[512];
  while (scanf("%31s", cmd) == 1) {
    if (!strcmp(cmd, "weights")) { int slot; if (scanf("%d %511s", &slot, path) == 2) load_weights(path, slot); printf("ok\n"); }
    else if (!strcmp(cmd, "label")) {
      int d, ev; S s; if (scanf("%d %d", &d, &ev) != 2) break;
      for (int i = 0; i < 18; i++) if (scanf("%d", &s.h[i]) != 1) return 1;
      if (scanf("%d %d %d %d %d", &s.k[0], &s.k[1], &s.t[0], &s.t[1], &s.p) != 5) return 1;
      int bm; double sc[9]; for (int i = 0; i < 9; i++) sc[i] = -INF;
      double v = over(&s) ? 0 : search(&s, d, ev, &bm, sc);
      printf("%.6f %d", v, over(&s) ? -1 : bm);
      for (int i = 0; i < 9; i++) printf(" %.4f", sc[i]);
      printf(" %ld\n", nodes); nodes = 0;
    } else if (!strcmp(cmd, "play")) {
      int dA, eA, dB, eB, ms, seed, no; if (scanf("%d %d %d %d %d %d %d", &dA, &eA, &dB, &eB, &ms, &seed, &no) != 7) break;
      S s; for (int i = 0; i < 18; i++) s.h[i] = 9; s.k[0] = s.k[1] = 0; s.t[0] = s.t[1] = -1; s.p = 0;
      for (int i = 0; i < no; i++) { int h; if (scanf("%d", &h) != 1) return 1; int m[9], n = legal(&s, m); int ok = 0; for (int j = 0; j < n; j++) ok |= m[j] == h; if (ok) apply(&s, h); }
      int ply = 0; uint64_t rs = 0x9E3779B97F4A7C15ULL ^ (uint64_t)seed * 0xBF58476D1CE4E5B9ULL;
      for (int i = 0; i < no; i++) rs = rs * 31 + (uint64_t)s.h[i % 18] + 1;
      while (!over(&s) && ply < 600) {
        int A = s.p == 0, bm;
        int dd = A ? dA : dB;
        if (dd == 0) { int m[9], n = legal(&s, m); rs = rs * 6364136223846793005ULL + 1442695040888963407ULL; bm = m[(rs >> 33) % n]; }
        else if (ms > 0) timed_search(&s, ms, A ? eA : eB, &bm);
        else search(&s, dd, A ? eA : eB, &bm, NULL);
        apply(&s, bm); ply++;
      }
      double r = s.k[0] > s.k[1] ? 1 : (s.k[0] < s.k[1] ? 0 : 0.5);
      printf("%d %d %.1f %d\n", s.k[0], s.k[1], r, ply);
    } else if (!strcmp(cmd, "clear")) { memset(TT, 0, sizeof(TTE) * TTN); printf("ok\n"); }
    fflush(stdout);
  }
  return 0;
}
