// RL 用的回合執行器。世界直接沿用 greedy_24h/fast.c（和 sim/world.py 逐回合核對過），這裡只加：
// 可以暫停在「有車閒下來」的主迴圈、觀測、動作遮罩、reward 要用的累計量。
#include "../../greedy_24h/fast.c"

#define NQ 6            // 每站 6 個動作：裝 4、9、14 輛，卸 4、9、14 輛
#define NF_ST 16        // 每站的事實特徵數
#define NF_RATE 7       // 選用：平均借還率的特徵數。後 4 個是未來 1、3、6、12 小時的平均淨流入
#define NF_GL 24       // 最後一個：今天到目前為止的借車數和平常比（對數），和 greedy 的「熱度」相同意思
#define SNAP 60.0
#define NSNAP 40       // 環狀緩衝，最近 40 分鐘的車數
static const int AMT[3] = {4, 9, 14};

typedef struct {
  Sim S; double t0, t1; int wd0, closed; int ia, cur, todo[NT]; float *et[NS]; signed char *ek[NS]; int en[NS], ep[NS]; float *ebuf; signed char *kbuf; double *ide, icum, prev; int ns; short snap[NSNAP][NS];
} Env;
typedef struct { double near[NS][NS]; const double *rate; } Aux;   // rate：[2][NS][120] 週一 00:00 起 5 天每小時的借車、還車，NULL 表示不給

size_t env_size(void) { return sizeof(Env); }
int env_dims(int k) { return k == 0 ? NF_ST : k == 1 ? NF_RATE : k == 2 ? NF_GL : NQ; }

static double ideal_one(const World *w, const Stu *u) {
  if (u->o >= NS) return rv(w, u->o, u->d, w->ret[u->o][u->d][0]);
  double a = w->lb[u->o][u->d][0], b = w->D[u->o][u->d] / WALK; return a < b ? a : b;
}
static void issue(Sim *S, int i, int c, int a, int k) {
  const World *w = S->w; Truck *v = &S->v[i]; v->cmd = c; v->k = k;
  if (S->log && S->nlog < S->maxlog) { double *L = S->log + 5 * S->nlog++; L[0] = S->t; L[1] = i; L[2] = c; L[3] = c == C_GO ? a : c == C_WAIT ? 0 : v->at; L[4] = k; }
  if (c == C_GO) { v->phase = 1; v->tgt = a; v->plan = k; double x = w->drive[v->at][a]; v->m += x; v->eta = S->t + x / w->speed; push(S, v->eta, E_VARR, i, a); return; }
  v->phase = 2; v->tgt = c == C_WAIT ? -1 : v->at; v->plan = c == C_LOAD ? -k : c == C_UNLOAD ? k : 0;
  v->eta = S->t + (c == C_WAIT ? (double)k : w->fix + w->per * k); push(S, v->eta, E_VDONE, i, 0);
}
static int feasible(const Sim *S, int i, int s, int put) {   // 這台車現在在站 s 最多能裝或卸幾輛
  const Truck *v = &S->v[i]; int a = put ? v->load : S->w->truck_cap - v->load, b = put ? S->w->cap[s] - S->bikes[s] : S->bikes[s]; return a < b ? a : b;
}
static void snaps(Env *E, double t, int strict) {
  for (;;) { double g = E->t0 + SNAP * E->ns; if (g > t || (strict && g == t)) return; short *z = E->snap[E->ns % NSNAP]; for (int s = 0; s < NS; s++) z[s] = E->S.bikes[s]; E->ns++; }
}
// 推進到有車要決策（回傳 1，車號在 cur）。時間到 t1 時回傳 0：世界還沒結束，只是這段切到這裡。
// closed 之後（env_finish）貨車不再接指令，把路上的學生跑完。
static int advance(Env *E) {
  Sim *S = &E->S; const Stu *s = S->s; E->cur = -1;
  for (;;) {
    if (!E->closed && S->t < E->t1) for (int i = 0; i < S->nv; i++) if (S->v[i].phase == 0) {
      int k = E->todo[i]; E->todo[i] = 0;
      if (k) { int q = feasible(S, i, S->v[i].at, k > 0); if (q > abs(k)) q = abs(k); if (q > 0) { issue(S, i, k > 0 ? C_UNLOAD : C_LOAD, 0, q); continue; } S->v[i].tgt = -1; }
      E->cur = i; return 1; }                                 // 到站後已經做不了：不浪費時間，直接重新決策
    int has = S->nh > 0, ap = E->ia < S->n, app = 0; Ev x;
    if (ap) { x = (Ev){s[E->ia].t, (E_APPEAR << 24) | E->ia, 0, 0}; app = !has || lt(&x, &S->h[0]); }
    double next = app ? x.t : has ? S->h[0].t : INF;
    if (!E->closed && next >= E->t1) {                        // 切在 t1。下一台會閒下來的車當作觀測的主角
      snaps(E, E->t1, 1); S->t = E->t1; E->cur = 0; for (int i = 1; i < S->nv; i++) if (S->v[i].eta < S->v[E->cur].eta) E->cur = i; return 0; }
    if (next >= INF) return 0;
    snaps(E, next, 1);
    if (!app) { step_ev(S, pop(S)); continue; }
    int i = E->ia++; S->t = x.t; S->pos[i] = s[i].o; E->icum += E->ide[i];
    if (s[i].o >= NS) ride(S, i, s[i].o, choose_ret(S, s[i].o, s[i].d)); else go_next(S, i);
  }
}
void env_free(Env *E) { free(E->S.pos); free(E->S.h); free(E->ide); free(E->ebuf); free(E->kbuf); memset(E, 0, sizeof *E); }
// 只給訓練用的 critic：每站接下來真正會發生的借車、還車（照騎車直達估還車時刻），照時間排好
typedef struct { float t; signed char k; } Pe;
static int pcmp(const void *a, const void *b) { float x = ((const Pe *)a)->t, y = ((const Pe *)b)->t; return x < y ? -1 : x > y; }
void env_future(Env *E) {
  const Sim *S = &E->S; const World *w = S->w; int cnt[NS] = {0}, tot = 0; if (E->ebuf) return;
  for (int i = 0; i < S->n; i++) { if (S->s[i].o < NS) cnt[S->s[i].o]++; if (S->s[i].d < NS) cnt[S->s[i].d]++; }
  for (int s = 0; s < NS; s++) tot += cnt[s]; Pe *p = malloc((tot + 1) * sizeof *p); int off[NS + 1]; off[0] = 0; for (int s = 0; s < NS; s++) { off[s + 1] = off[s] + cnt[s]; cnt[s] = off[s]; }
  for (int i = 0; i < S->n; i++) { const Stu *u = &S->s[i]; if (u->o < NS) p[cnt[u->o]++] = (Pe){u->t, -1}; if (u->d < NS) p[cnt[u->d]++] = (Pe){u->t + w->D[u->o][u->d] / RIDE, 1}; }
  E->ebuf = malloc((tot + 1) * sizeof(float)); E->kbuf = malloc(tot + 1);
  for (int s = 0; s < NS; s++) { qsort(p + off[s], off[s + 1] - off[s], sizeof *p, pcmp); E->et[s] = E->ebuf + off[s]; E->ek[s] = E->kbuf + off[s]; E->en[s] = off[s + 1] - off[s]; E->ep[s] = 0; }
  for (int i = 0; i < tot; i++) { E->ebuf[i] = p[i].t; E->kbuf[i] = p[i].k; } free(p);
}
// 照真正的未來、貨車都不動，每站會有幾人借不到、還不了：1 小時內、6 小時內（按 hl 折現）
void env_hind(Env *E, double hl, float *x, float *g) {
  const Sim *S = &E->S; const World *w = S->w; float t = S->t, dc[72], z[NS][4]; double sum[4] = {0}, nb[2] = {0}; for (int i = 0; i < 72; i++) dc[i] = pow(.5, (i + .5) * 300 / hl);
  for (int s = 0; s < NS; s++) { const float *T = E->et[s]; const signed char *K = E->ek[s]; int n = E->en[s], i = E->ep[s], b = S->bikes[s], c = w->cap[s]; while (i < n && T[i] <= t) i++; E->ep[s] = i; float e1 = 0, f1 = 0, e = 0, f = 0;
    for (; i < n && T[i] < t + 21600; i++) { float a = T[i] - t, d = dc[(int)(a / 300)]; int in = a < 3600;
      if (K[i] < 0) { nb[0] += in; nb[1]++; if (b > 0) b--; else { e += d; e1 += in; } } else if (b < c) b++; else { f += d; f1 += in; } }
    z[s][0] = e1; z[s][1] = f1; z[s][2] = e; z[s][3] = f; for (int k = 0; k < 4; k++) sum[k] += z[s][k]; }
  for (int q = 0; q < w->nstop; q++) for (int k = 0; k < 4; k++) *x++ = z[w->stops[q]][k] / 20;
  for (int k = 0; k < 4; k++) *g++ = sum[k] / 500; *g++ = nb[0] / 2000; *g++ = nb[1] / 8000;
}
// 殘差策略的底：greedy 對每個動作的單步分數（省下的秒數 ÷ 花的秒數）× beta，greedy 真正會選的動作再加 bonus
int env_teacher(const Env *E, const Policy *P, const unsigned char *mask);
void env_prior(const Env *E, const Policy *P, const unsigned char *mask, double beta, double bonus, float *out) {
  const Sim *S = &E->S; const World *w = S->w; const Theta *h = &P->th; Obs o = {w, S->t, S->bikes, S->v, S->nv, S->nbor}; View V; view(&o, P, &V); const Truck *v = &S->v[E->cur]; double inv[NS]; Cand x;
  for (int s = 0; s < NS; s++) inv[s] = S->bikes[s]; for (int j = 0; j < S->nv; j++) if (j != E->cur && S->v[j].tgt >= 0 && S->v[j].phase) { int s = S->v[j].tgt; inv[s] = clampd(inv[s] + h->resv * S->v[j].plan, w->cap[s]); }
  for (int q = 0; q < w->nstop; q++) { int s = w->stops[q], ok = best_op(&o, &V, inv, v->at, s, S->t, v->load, &x);
    for (int j = 0; j < NQ; j++) { double sc = -.5; if (ok) { int k = j < 3 ? -AMT[j] : AMT[j - 3]; double gap = fabs((double)k - x.dl); sc = x.sc * (s == v->at ? h->stick : 1) - .08 * gap; } out[q * NQ + j] = mask[q * NQ + j] ? beta * (sc < -.5 ? -.5 : sc > 4 ? 4 : sc) : 0; } }
  out[w->nstop * NQ] = beta * h->thr; if (bonus) out[env_teacher(E, P, mask)] += bonus;
}
// 從 t0 到 t1（秒，t0 = 第一天 00:00 起算），wd0 是第一天星期幾（0 = 週一），nv 台貨車
int env_reset(Env *E, const World *w, const Stu *s, int n, const int *b0, double t0, double t1, int wd0, int nv) {
  if (E->ide) env_free(E);
  memset(E, 0, sizeof *E); Sim *S = &E->S; S->w = w; S->s = s; S->n = n; S->t = t0; S->nv = nv; E->t0 = t0; E->t1 = t1; E->wd0 = wd0; memcpy(S->bikes, b0, sizeof S->bikes);
  for (int i = 0; i < nv; i++) { S->v[i].at = w->start; S->v[i].tgt = -1; S->v[i].eta = t0; }
  S->pos = malloc((n + 1) * sizeof(short)); S->h = malloc((n + 64) * sizeof(Ev)); E->ide = malloc((n + 1) * sizeof(double));
  for (int i = 0; i < n; i++) E->ide[i] = ideal_one(w, &s[i]);
  return advance(E);
}
// 動作 a：stops[a / 6] 站，a % 6 = 裝 4、9、14 或卸 4、9、14；最後一個動作是等 60 秒。
// 回傳 1 有下一次決策，0 這段到了 t1（要用 V 接上之後的價值）。rew = −(這段多花的秒數)，多花 = 成本 − 同一批人在「永遠有車有位」時的成本。
int env_step(Env *E, int a, double *rew, double *t) {
  Sim *S = &E->S; const World *w = S->w; int i = E->cur; S->ndec++;
  if (a >= w->nstop * NQ) issue(S, i, C_WAIT, 0, 60);
  else { int s = w->stops[a / NQ], j = a % NQ, k = j < 3 ? -AMT[j] : AMT[j - 3];
    E->todo[i] = k; if (s != S->v[i].at) issue(S, i, C_GO, s, k); }
  int more = advance(E); double x = S->cost - E->icum; *rew = -(x - E->prev); E->prev = x; *t = S->t; return more;
}
// 這段到 t1 之後：貨車停下，路上的學生跑完，拿最後成本（評估用）
void env_finish(Env *E) { E->closed = 1; advance(E); }
static const short *back(const Env *E, double sec) { int k = (int)floor((E->S.t - sec - E->t0) / SNAP); if (k < 0) k = 0; if (k >= E->ns) k = E->ns - 1; return E->snap[k % NSNAP]; }

void env_obs(Env *E, const Aux *A, float *x, float *g, unsigned char *mask) {
  const Sim *S = &E->S; const World *w = S->w; const Truck *me = &S->v[E->cur]; double t = S->t; int F = NF_ST + (A->rate ? NF_RATE : 0); snaps(E, t, 0);
  const short *b10 = back(E, 600), *b30 = back(E, 1800); double in[NS] = {0}, outp[NS] = {0}, eta[NS] = {0}; int others = 0, tot = 0;
  for (int j = 0; j < S->nv; j++) if (j != E->cur) { const Truck *v = &S->v[j]; others += v->load; if (v->phase && v->tgt >= 0) {
    if (v->plan > 0) in[v->tgt] += v->plan; else outp[v->tgt] -= v->plan; eta[v->tgt] = (v->eta - t) / 600; } }
  for (int s = 0; s < NS; s++) tot += S->bikes[s];
  for (int q = 0; q < w->nstop; q++, x += F) { int s = w->stops[q], b = S->bikes[s], f = w->cap[s] - b; double nb = 0, nf = 0, dr = w->drive[me->at][s] / w->speed;
    for (int j = 0; j < NS; j++) { nb += A->near[s][j] * S->bikes[j]; nf += A->near[s][j] * (w->cap[j] - S->bikes[j]); }
    x[0] = (float)b / w->cap[s]; x[1] = fmin(b, 14) / 14; x[2] = fmin(f, 14) / 14; x[3] = w->cap[s] / 50.; x[4] = fmax(-2, fmin(2, (b - b10[s]) / 10.)); x[5] = fmax(-2, fmin(2, (b - b30[s]) / 10.));
    x[6] = fmin(dr / 600, 3); x[7] = in[s] / 14; x[8] = outp[s] / 14; x[9] = eta[s]; x[10] = s == me->at; x[11] = nb / 50; x[12] = nf / 50; x[13] = b == 0; x[14] = f == 0; x[15] = me->load / 14.;
    if (A->rate) { double u = 0, d = 0; for (int m = 0; m < 6; m++) { int h = ((int)floor((t + 150 + 300 * m) / 3600) + 24 * E->wd0) % 120; d += A->rate[s * 120 + h] / 12; u += A->rate[(NS + s) * 120 + h] / 12; }
      x[16] = d / 20; x[17] = u / 20; x[18] = fmax(-1, fmin(2, (b + u - d) / w->cap[s]));
      static const int AH[4] = {1, 3, 6, 12}; double x0 = t / 3600; int h0 = (int)floor(x0); double fr = x0 - h0, net = 0; int n = 0;
      for (int m = 0; m <= 12; m++) { int h = (h0 + 24 * E->wd0 + m) % 120; double r = A->rate[(NS + s) * 120 + h] - A->rate[s * 120 + h];
        if (n < 4 && m == AH[n]) x[19 + n++] = fmax(-4, fmin(4, (net + fr * r) / w->cap[s])); net += (m ? 1 : 1 - fr) * r; } }
    for (int j = 0; j < NQ; j++) { int m = j % 3, lo = m ? AMT[m - 1] : 0; mask[q * NQ + j] = feasible(S, E->cur, s, j > 2) > lo; } }
  mask[w->nstop * NQ] = 1;
  double ph = 2 * M_PI * t / DAY; int c = 0, wd = ((int)floor(t / DAY) + E->wd0) % 5;   // 只有平日：週五 24:00 接週一 00:00
   for (int f = 1; f <= 64; f *= 2) { g[c++] = sin(f * ph); g[c++] = cos(f * ph); }
  for (int d = 0; d < 5; d++) g[c++] = wd == d;
  g[c++] = me->load / 14.; g[c++] = others / 42.; g[c++] = tot / 1000.; g[c++] = S->nv / 8.;
  double ex = 0; if (A->rate) { double x = fmod(t, DAY) / 3600; for (int s = 0; s < NS; s++) for (int h = 0; h < x; h++) ex += A->rate[s * 120 + wd * 24 + h] * (x - h < 1 ? x - h : 1); }
  g[c++] = fmax(-1.5, fmin(1.5, log(((S->day == (int)(t / DAY) ? S->nbor : 0) + 500.) / (ex + 500))));
}
// out：成本、理想成本、搬車、公尺、決策數、錯誤
void env_info(const Env *E, double *out, int *bikes) { const Sim *S = &E->S; out[0] = S->cost; out[1] = E->icum; out[2] = out[3] = 0; for (int i = 0; i < S->nv; i++) { out[2] += S->v[i].moved; out[3] += S->v[i].m; } out[4] = S->ndec; out[5] = S->bad; memcpy(bikes, S->bikes, sizeof S->bikes); }
// 老師：greedy 在這個狀態會做的事，裝卸量換成最接近、而且現在做得到的 4、9、14
int env_teacher(const Env *E, const Policy *P, const unsigned char *mask) {
  const Sim *S = &E->S; Obs o = {S->w, S->t, S->bikes, S->v, S->nv, S->nbor}; int a, k, c = decide(&o, P, E->cur, &a, &k), W0 = S->w->nstop * NQ; if (c == C_WAIT) return W0;
  int put = c == C_UNLOAD || (c == C_GO && k > 0), q = 0, best = -1; k = abs(k); while (S->w->stops[q] != a) q++;
  for (int j = 0; j < 3; j++) if (mask[q * NQ + 3 * put + j] && (best < 0 || abs(AMT[j] - k) < abs(AMT[best] - k))) best = j;
  return best < 0 ? W0 : q * NQ + 3 * put + best;
}
int env_cur(const Env *E) { return E->cur; }
double env_time(const Env *E) { return E->S.t; }
void env_setlog(Env *E, double *p, int max) { E->S.log = p; E->S.maxlog = max; E->S.nlog = 0; }   // 記錄每個指令：秒、車、指令、站、台數
int env_nlog(const Env *E) { return E->S.nlog; }
