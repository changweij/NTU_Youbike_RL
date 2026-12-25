// 邊際價值 greedy。候選 =（站, 裝卸量），分數 = 省下的學生秒數 ÷ 花的時間，再往前看兩步。
// 只看得到各站車數、貨車狀態、時刻、到目前為止的借車總數，以及各站各時段的平均借還率。
#define NF 3
static const double FL[NF] = {0.8, 1.0, 1.25};

typedef struct { int at, load, tgt, plan, phase; double eta; int cmd, k; double m; int moved; } Truck;   // phase 0 閒 1 開車 2 作業
typedef struct {
  double hl, kE, kF;           // 價值表的折現半衰期（秒）、缺車與滿位的倍率
  double a[3], b, mid;         // 車上車輛的價值 J(L) = a[時段]*L - b*(L - mid*容量)^2
  double tau0, d2, t2;         // 每次停站的額外秒數、後續步的價值權重、時間權重
  double resv, thr, wait;      // 其他車預定量的權重、最低分數、沒事做時等幾秒
  double stick, m2;            // 留在目前站的加分倍率、往前看的第一步候選數
  double fe, fs, m3;           // 當天熱度 = ((借車數 + fs) / (平均 + fs))^fe；第三步展開的候選數
  double pn;                   // 預估到站時車數，淨流量的權重
} Theta;
typedef struct { float E[NS][NGRID][CAPMAX], F[NS][NGRID][CAPMAX]; } Val;   // 缺車、滿位兩部分分開存
typedef struct { Theta th; Val *val[NF]; double up[NS][NBIN], dn[NS][NBIN], cum[NBIN + 1], aj[2][NBIN]; } Policy;   // aj：J 的 a、b 逐時修正
typedef struct { const World *w; double t; const int *bikes; const Truck *v; int nv, nbor; } Obs;
typedef struct { const Policy *P; const Val *A, *B; double w, f; } View;
typedef struct { int s, dl; double g, T, sc; } Cand;     // dl > 0 卸車，< 0 裝車

static inline int bin_of(double t) { return t < 0 ? 0 : (int)(t / 900.0) % NBIN; }
static inline int grid_of(double t) { return t < 0 ? 0 : (int)(t / 300.0 + 0.5) % (NGRID - 1); }
static double heat(const Obs *S, const Policy *P) {
  const Theta *h = &P->th; if (h->fe == 0) return 1; double x = fmod(S->t, DAY) / 900; int q = (int)x; if (q >= NBIN) q = NBIN - 1;
  double e = P->cum[q] + (x - q) * (P->cum[q + 1] - P->cum[q]), f = pow((S->nbor + h->fs) / (e + h->fs), h->fe);
  return f < .65 ? .65 : f > 1.5 ? 1.5 : f;
}
static void view(const Obs *S, const Policy *P, View *V) {
  const Theta *h = &P->th; double f = heat(S, P); int i = f < FL[1] ? 0 : 1; double w = log(f / FL[i]) / log(FL[i + 1] / FL[i]);
  V->P = P; V->A = P->val[i]; V->B = P->val[i + 1]; V->w = w < 0 ? 0 : w > 1 ? 1 : w; V->f = f;
}

static double pred(const Obs *S, const View *V, int s, double b, double te) {
  int q = bin_of(S->t), c = S->w->cap[s]; b += V->P->th.pn * V->f * (V->P->up[s][q] - V->P->dn[s][q]) * (te - S->t); return b < 0 ? 0 : b > c ? c : b;
}
static int best_op(const Obs *S, const View *V, const double *inv, int from, int s, double t, int L, Cand *o) {
  const World *w = S->w; const Theta *h = &V->P->th; double dt = w->drive[from][s] / w->speed, te = t + dt;
  if (te + w->fix > T1) return 0;
  double b = pred(S, V, s, inv[s], te); int cap = w->cap[s], g = grid_of(te + 120), ib = (int)b;
  int mx = L < cap - (int)ceil(b) ? L : cap - (int)ceil(b), mn = w->truck_cap - L < ib ? w->truck_cap - L : ib, n = mx + mn + 1;
  o->sc = -INF; o->s = s; if (n < 2) return 0;
  // val[q] = 裝卸 q - mn 輛之後的站價值，減掉車上車輛的價值
  float cur[64], val[64], sc[64], fr = b - ib, wb = V->w, wa = 1 - wb, e = h->kE, f = h->kF;
  const float *Ea = V->A->E[s][g] + ib - mn, *Eb = V->B->E[s][g] + ib - mn, *Fa = V->A->F[s][g] + ib - mn, *Fb = V->B->F[s][g] + ib - mn;
  for (int q = 0; q < n + (fr > 0); q++) cur[q] = e * (wa * Ea[q] + wb * Eb[q]) + f * (wa * Fa[q] + wb * Fb[q]);
  if (fr == 0) cur[n] = 0;
  double td = fmod(te, DAY); int per3 = td < 39600 ? 0 : td < 57600 ? 1 : 2; int qb = bin_of(te); float ja = h->a[per3] + V->P->aj[0][qb], jb = h->b + V->P->aj[1][qb], jm = h->mid * w->truck_cap, base = dt + w->fix + h->tau0, per = w->per;
  for (int q = 0; q < n; q++) { float x = L - (q - mn), y = x - jm; val[q] = (1 - fr) * cur[q] + fr * cur[q + 1] - ja * x + jb * y * y; }
  float v0 = val[mn]; for (int q = 0; q < n; q++) sc[q] = (v0 - val[q]) / (base + per * (float)abs(q - mn));
  sc[mn] = -1e30f; int bq = 0; for (int q = 1; q < n; q++) if (sc[q] > sc[bq]) bq = q;
  o->sc = sc[bq]; o->dl = bq - mn; o->g = v0 - val[bq]; o->T = dt + w->fix + per * abs(o->dl);
  return o->sc > -INF;
}
static inline double clampd(double x, double hi) { return x < 0 ? 0 : x > hi ? hi : x; }
static int singles(const Obs *S, const View *V, int i, double *inv, Cand *c) {
  const World *w = S->w; const Theta *h = &V->P->th; const Truck *v = &S->v[i]; int n = 0;
  for (int s = 0; s < NS; s++) inv[s] = S->bikes[s];
  for (int j = 0; j < S->nv; j++) if (j != i && S->v[j].tgt >= 0 && S->v[j].phase) { int s = S->v[j].tgt; inv[s] = clampd(inv[s] + h->resv * S->v[j].plan, w->cap[s]); }
  for (int q = 0; q < w->nstop; q++) if (best_op(S, V, inv, v->at, w->stops[q], S->t, v->load, &c[n])) { if (w->stops[q] == v->at) c[n].sc *= h->stick; n++; }
  return n;
}
static double ahead(const Obs *S, const View *V, int i, double *inv, const Cand *x) {
  const World *w = S->w; const Theta *h = &V->P->th; const Truck *v = &S->v[i]; double sc = x->sc;
  double keep = inv[x->s], te = S->t + x->T; Cand c[NS]; int n = 0; inv[x->s] = clampd(keep + x->dl, w->cap[x->s]);
  for (int p = 0; p < w->nstop; p++) { int s = w->stops[p]; if (s != x->s && best_op(S, V, inv, x->s, s, te, v->load - x->dl, &c[n])) n++; }
  int m = h->m3 < 1 ? 1 : (int)(h->m3 + .5); if (m > n) m = n; double bs = -INF;
  for (int r = 0; r < m; r++) { int q = r; for (int j = r + 1; j < n; j++) if (c[j].sc > c[q].sc) q = j; Cand y = c[q]; c[q] = c[r]; c[r] = y; if (y.sc <= 0) break;
    double G = x->g + h->d2 * y.g, T = x->T + h->tau0 + h->t2 * (y.T + h->tau0), u = G / T;
    if (h->m3 >= 1) { double k2 = inv[y.s], b3 = 0; Cand z; inv[y.s] = clampd(k2 + y.dl, w->cap[y.s]);
      for (int p = 0; p < w->nstop; p++) { int s = w->stops[p]; if (s != y.s && s != x->s && best_op(S, V, inv, y.s, s, te + y.T, v->load - x->dl - y.dl, &z) && z.sc > b3) {
          b3 = z.sc; u = (G + h->d2 * h->d2 * z.g) / (T + h->t2 * h->t2 * (z.T + h->tau0)); } }
      inv[y.s] = k2; }
    if (u > bs) bs = u; }
  inv[x->s] = keep; if (bs > -INF) { sc = bs; if (x->s == v->at) sc *= h->stick; }
  return sc;
}
static int decide(const Obs *S, const Policy *P, int i, int *a, int *k) {
  const Theta *h = &P->th; const World *w = S->w; View V; view(S, P, &V); Cand c[NS]; double inv[NS]; int n = singles(S, &V, i, inv, c), m = (int)(h->m2 + .5);
  if (m < 1) m = 1; if (m > n) m = n;
  for (int r = 0; r < m; r++) { int q = r; for (int j = r + 1; j < n; j++) if (c[j].sc > c[q].sc) q = j; Cand x = c[q]; c[q] = c[r]; c[r] = x; }
  int b = 0; if (h->d2 > 0) for (int r = 0; r < m; r++) { c[r].sc = ahead(S, &V, i, inv, &c[r]); if (c[r].sc > c[b].sc) b = r; }
  *a = 0; *k = (int)h->wait; if (!m || c[b].sc <= h->thr) return C_WAIT;
  const Cand *x = &c[b]; if (x->s != S->v[i].at) { *a = x->s; *k = x->dl; return C_GO; }
  int q = abs(x->dl), lim = x->dl > 0 ? w->cap[x->s] - S->bikes[x->s] : S->bikes[x->s]; if (q > lim) q = lim; if (q < 1) return C_WAIT;
  *a = x->s; *k = q; return x->dl > 0 ? C_UNLOAD : C_LOAD;
}

// 單站生滅過程往回推：從 g 時刻有 b 台車起的期望折現成本，缺車（E）與滿位（F）兩部分。率乘上熱度 f
__attribute__((optimize("fast-math")))
void build_val(const World *w, const double *up, const double *dn, const double *ce, const double *cf, double hl, double f, Val *V) {
  double k = log(2.0) / hl;
  for (int s = 0; s < NS; s++) { int c = w->cap[s];
    for (int part = 0; part < 2; part++) { float bx[CAPMAX + 2] = {0}, by[CAPMAX + 2] = {0}, *x = bx + 1, *y = by + 1; float (*O)[CAPMAX] = part ? V->F[s] : V->E[s];
      for (int j = 0; j <= c; j++) O[NGRID - 1][j] = 0;
      for (int pass = 0; pass < 2; pass++) {   // 第二輪從「隔天 00:00 的價值」開始，午夜前後才接得上
      if (pass) memcpy(O[NGRID - 1], O[0], sizeof O[0]);
      for (int g = NGRID - 2; g >= 0; g--) { int q = g / 3; double u = f * up[s * NBIN + q], d = f * dn[s * NBIN + q]; int n = (int)ceil((u + d) * 300.0 / 0.8); if (n < 1) n = 1;
        double dt = 300.0 / n; float ga = exp(-k * dt), pu = ga * u * dt, pd = ga * d * dt, st = ga - pu - pd, E = part ? 0 : ce[s * NBIN + q], F = part ? cf[s * NBIN + q] : 0;
        for (int m = 0; m < n; m++) { x[-1] = x[0] + E; x[c + 1] = x[c] + F;
          for (int j = 0; j <= c; j++) y[j] = st * x[j] + pu * x[j + 1] + pd * x[j - 1];
          float *z = x; x = y; y = z; }
        for (int j = 0; j <= c; j++) O[g][j] = x[j]; } } } }
}
