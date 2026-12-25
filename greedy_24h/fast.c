// 快速世界：規則與 sim/world.py（學生選最快方案）相同，貨車動作是「開往站 s」「裝/卸 k」「等待」。
// 點 0..NS-1 是站，NS..2NS-1 是各站進出範圍的位置（exit_xy）。成本 = 總通勤秒數。
// D 用 math.hypot、G 用 numpy.hypot 算好傳進來，和官方世界用同一組浮點數。
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define NS 79
#define NP 158
#define NT 8
#define NBIN 96            // 一天 24 小時，15 分鐘一格，每天循環
#define NGRID 289          // 價值表，5 分鐘一格，最後一格 = 隔天 00:00
#define CAPMAX 101
#define T0 0.0
#define DAY 86400.0
#define T1 432000.0        // 週一 00:00 到週五 24:00
#define WALK 1.2
#define RIDE 4.0
#define INF 1e18
#define OUT (-1)
enum { E_RET, E_VDONE, E_VARR, E_APPEAR, E_STA };
enum { C_GO, C_LOAD, C_UNLOAD, C_WAIT };

typedef struct {
  double D[NP][NP], G[NP][NS], drive[NS][NS];   // drive：路網最短路（公尺），不能停的站是 INF
  int cap[NS], stop[NS], nstop, stops[NS], start;
  int truck_cap; double speed, fix, per;
  short ret[NP][NS][NS];                        // 從點 p 騎車、終點是站 d：還車站依總時間排序
  short ord[NS][NP][NS]; double lb[NS][NP][NS]; // 從站 p、終點 d：借車站依「全部有位時的總時間」排序
} World;

typedef struct { double t; short o, d; } Stu;   // o >= NS：騎進來；d >= NS：騎出去

typedef struct {
  double nb[NS][NBIN], fb[NS][NBIN], cb[NS][NBIN];  // 想在這站借的人、其中沒車的人、沒車多花的秒數
  double nr[NS][NBIN], fr[NS][NBIN], cr[NS][NBIN];  // 還車、因滿改去別站的人、多花的秒數
  double ok[NBIN], days;
} Stats;

#include "policy.h"

typedef struct { double t; int key, seq, b; } Ev;   // key = 順序*2^24 + 編號
typedef struct Sim {
  const World *w; const Stu *s; int n; double t;
  int bikes[NS], inb[NS]; short *pos; Ev *h; int nh, seq; Truck v[NT]; int nv; double cost; Stats *st; int bad;
  const Policy *pol; int ndec, nbor, day, nfail; double *log; int nlog, maxlog;
} Sim;

static inline int lt(const Ev *a, const Ev *b) {
  if (a->t != b->t) return a->t < b->t;
  if (a->key != b->key) return a->key < b->key;
  return a->seq < b->seq;
}
static void push(Sim *S, double t, int ord, int a, int b) {
  Ev e = {t, (ord << 24) | a, ++S->seq, b}; int i = S->nh++;
  while (i) { int p = (i - 1) >> 1; if (!lt(&e, &S->h[p])) break; S->h[i] = S->h[p]; i = p; }
  S->h[i] = e;
}
static Ev pop(Sim *S) {
  Ev r = S->h[0], e = S->h[--S->nh]; int i = 0, n = S->nh;
  for (;;) { int c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && lt(&S->h[c + 1], &S->h[c])) c++;
    if (!lt(&S->h[c], &e)) break; S->h[i] = S->h[c]; i = c; }
  S->h[i] = e; return r;
}
static inline double rv(const World *w, int p, int d, int j) { return w->G[p][j] / RIDE + w->G[d][j] / WALK; }
static inline int unclaimed(const Sim *S, int j) { return S->w->cap[j] - S->bikes[j] > S->inb[j]; }

static inline void today(Sim *S) { int d = (int)(S->t / DAY); if (d != S->day) { S->day = d; S->nbor = 0; } }
static int first_open(const Sim *S, const short *r) {      // 排序中第一個可還的站在第幾位
  for (int q = 0; q < NS; q++) if (unclaimed(S, r[q])) return q;
  for (int q = 0; q < NS; q++) if (S->bikes[r[q]] < S->w->cap[r[q]]) return q;
  return -1;
}
static int choose_ret(Sim *S, int p, int d) {              // p：現在的點，d：終點
  if (d >= NS) return OUT;
  const World *w = S->w; const short *r = w->ret[p][d]; int q = first_open(S, r); if (q < 0) { S->bad = 1; return r[0]; }
  if (S->st && q && S->t < T1) { int b = bin_of(S->t); double v = rv(w, p, d, r[q]);
    for (int j = 0; j < q; j++) { S->st->fr[r[j]][b]++; S->st->cr[r[j]][b] += v - rv(w, p, d, r[j]); } }
  return r[q];
}
static void ride(Sim *S, int i, int p, int r) {
  int q = r == OUT ? S->s[i].d : r; double x = S->w->D[p][q] / RIDE; S->cost += x; if (r != OUT) S->inb[r]++;
  push(S, S->t + x, E_RET, i, r);
}
static inline double after(const Sim *S, int s, int d) {   // 在 s 借到車之後還要多久
  const World *w = S->w; if (d >= NS) return w->G[d][s] / RIDE;
  const short *r = w->ret[s][d]; int q = first_open(S, r); return q < 0 ? INF : rv(w, s, d, r[q]);
}
static void go_next(Sim *S, int i) {
  const World *w = S->w; const Stu *u = &S->s[i]; int p = S->pos[i], d = u->d, bs = -1; double best = INF, direct = w->D[p][d] / WALK;
  const short *o = w->ord[p][d]; const double *lb = w->lb[p][d];
  for (int q = 0; q < NS; q++) { if (lb[q] > best || lb[q] > direct) break; int s = o[q]; if (!S->bikes[s]) continue;
    double x = w->G[p][s] / WALK + after(S, s, d); if (x < best || (x == best && s < bs)) { best = x; bs = s; } }
  if (bs >= 0 && best >= direct - 1e-9) bs = -1;
  if (S->st && S->t < T1) { double now = bs < 0 ? direct : best; int b = bin_of(S->t);   // 每個空站：如果它有車，這個人省多少
    for (int q = 0; q < NS; q++) { if (lb[q] >= now) break; int s = o[q]; if (S->bikes[s]) continue;
      double x = w->G[p][s] / WALK + after(S, s, d); if (x < now - 1e-9) { S->st->nb[s][b]++; S->st->fb[s][b]++; S->st->cb[s][b] += now - x; } } }
  double spent = S->t - u->t; if (bs >= 0 && spent > 0 && spent + best >= w->D[u->o][d] / WALK) bs = -1;
  if (bs < 0) { S->cost += direct; return; }
  double x = w->D[p][bs] / WALK; S->cost += x; push(S, S->t + x, E_STA, i, bs);
}
static void on_sta(Sim *S, int i, int s) {
  S->pos[i] = s; if (S->bikes[s] == 0) { S->nfail++; go_next(S, i); return; }
  if (S->st && S->t < T1) S->st->nb[s][bin_of(S->t)]++;
  S->bikes[s]--; int d = S->s[i].d, r = choose_ret(S, s, d);
  if (r == s) { S->bikes[s]++; S->cost += S->w->D[s][d] / WALK; return; }
  today(S); S->nbor++; if (S->st && S->t < T1) S->st->ok[bin_of(S->t)]++;
  ride(S, i, s, r);
}
static void step_ev(Sim *S, Ev e) {
  int o = e.key >> 24, i = e.key & 0xffffff; const World *w = S->w; S->t = e.t;
  if (o == E_RET) { int r = e.b; if (r == OUT) return; S->inb[r]--;
    if (S->bikes[r] < w->cap[r]) { S->bikes[r]++; if (S->st && S->t < T1) S->st->nr[r][bin_of(S->t)]++; S->cost += w->D[r][S->s[i].d] / WALK; }
    else ride(S, i, r, choose_ret(S, r, S->s[i].d));
  } else if (o == E_STA) on_sta(S, i, e.b);
  else { Truck *v = &S->v[i]; v->phase = 0; v->eta = S->t;
    if (o == E_VARR) v->at = e.b;
    else if (v->cmd == C_LOAD) { int s = v->at, n = v->k; if (n > S->bikes[s]) n = S->bikes[s]; if (n > w->truck_cap - v->load) n = w->truck_cap - v->load;
      S->bikes[s] -= n; v->load += n; v->moved += n; v->tgt = -1; }
    else if (v->cmd == C_UNLOAD) { int s = v->at, n = v->k; if (n > v->load) n = v->load; if (n > w->cap[s] - S->bikes[s]) n = w->cap[s] - S->bikes[s];
      S->bikes[s] += n; v->load -= n; v->moved += n; v->tgt = -1; } }
}
static void command(Sim *S, int i) {
  const World *w = S->w; Truck *v = &S->v[i]; int a = 0, k = 0, c; S->ndec++; today(S);
  if (S->pol) { Obs o = {w, S->t, S->bikes, S->v, S->nv, S->nbor}; c = decide(&o, S->pol, i, &a, &k); }
  else { c = C_WAIT; k = (int)(T1 - S->t); if (k < 1) k = 1; }
  if (S->log && S->nlog < S->maxlog) { double *L = S->log + 5 * S->nlog++; L[0] = S->t; L[1] = i; L[2] = c; L[3] = a; L[4] = k; }
  v->cmd = c; v->k = k;
  if (c == C_GO) { v->phase = 1; v->tgt = a; v->plan = k; double x = w->drive[v->at][a]; v->m += x; v->eta = S->t + x / w->speed; push(S, v->eta, E_VARR, i, a); return; }
  v->phase = 2; v->tgt = c == C_WAIT ? -1 : v->at; v->plan = c == C_LOAD ? -k : c == C_UNLOAD ? k : 0;
  v->eta = S->t + (c == C_WAIT ? (double)k : w->fix + w->per * k); push(S, v->eta, E_VDONE, i, 0);
}
static void run(Sim *S, int *ia) {
  const Stu *s = S->s; int n = S->n;
  for (;;) {
    if (S->t < T1) for (int i = 0; i < S->nv; i++) if (S->v[i].phase == 0) command(S, i);
    int has = S->nh > 0, ap = *ia < n; if (!has && !ap) return;
    if (ap) { Ev x = {s[*ia].t, (E_APPEAR << 24) | *ia, 0, 0}; if (!has || lt(&x, &S->h[0])) {
      int i = (*ia)++; S->t = x.t; S->pos[i] = s[i].o; if (s[i].o >= NS) ride(S, i, s[i].o, choose_ret(S, s[i].o, s[i].d)); else go_next(S, i); continue; } }
    step_ev(S, pop(S));
  }
}
static void init(Sim *S, const World *w, const Stu *s, int n, const int *b0, int nv) {
  memset(S, 0, sizeof *S); S->w = w; S->s = s; S->n = n; S->t = T0; S->nv = nv; memcpy(S->bikes, b0, sizeof S->bikes);
  for (int i = 0; i < nv; i++) { S->v[i].at = w->start; S->v[i].tgt = -1; S->v[i].eta = T0; }
  S->pos = malloc((n + 1) * sizeof(short)); S->h = malloc((n + 64) * sizeof(Ev));
}
// out：成本、搬車數、公尺、決策數、全滿錯誤、撲空次數
void episode(const World *w, const Stu *s, int n, const int *b0, int nv, const Policy *pol, Stats *st, double *out, int *bend, double *log, int maxlog, int *nlog) {
  Sim S; init(&S, w, s, n, b0, nv); S.st = st; S.pol = pol; S.log = log; S.maxlog = maxlog; int ia = 0; run(&S, &ia);
  if (st) st->days += T1 / DAY;
  out[0] = S.cost; out[1] = out[2] = 0; for (int i = 0; i < nv; i++) { out[1] += S.v[i].moved; out[2] += S.v[i].m; }
  out[3] = S.ndec; out[4] = S.bad; out[5] = S.nfail; if (bend) memcpy(bend, S.bikes, sizeof S.bikes); if (nlog) *nlog = S.nlog;
  free(S.pos); free(S.h);
}
static void sort_by(short *o, const double *v) {
  for (int a = 0; a < NS; a++) { int b = a; while (b && (v[o[b - 1]] > v[a])) { o[b] = o[b - 1]; b--; } o[b] = a; }
}
void prep(World *w) {
  double v[NS]; for (int p = 0; p < NP; p++) for (int d = 0; d < NS; d++) { for (int j = 0; j < NS; j++) v[j] = rv(w, p, d, j); sort_by(w->ret[p][d], v); }
  for (int p = 0; p < NS; p++) for (int d = 0; d < NP; d++) {
    for (int s = 0; s < NS; s++) v[s] = w->G[p][s] / WALK + (d >= NS ? w->G[d][s] / RIDE : rv(w, s, d, w->ret[s][d][0]));
    sort_by(w->ord[p][d], v); for (int q = 0; q < NS; q++) w->lb[p][d][q] = v[w->ord[p][d][q]]; }
}
// 下限：每個人都照「所有站都有車也有位」走
double ideal(const World *w, const Stu *s, int n) {
  double c = 0; for (int i = 0; i < n; i++) { if (s[i].o >= NS) { c += rv(w, s[i].o, s[i].d, w->ret[s[i].o][s[i].d][0]); continue; }
    double a = w->lb[s[i].o][s[i].d][0], b = w->D[s[i].o][s[i].d] / WALK; c += a < b ? a : b; }
  return c;
}
int sz(int k) { return k == 0 ? sizeof(World) : k == 1 ? sizeof(Stu) : k == 2 ? sizeof(Stats) : k == 3 ? sizeof(Theta) : k == 4 ? sizeof(Val) : sizeof(Policy); }
