// naive greedy（使用者 2026-12-23 定的規則）。每次貨車閒下來時：
//   車上超過 7 台：去車數比例最低的站卸車，卸到該站半滿或車上沒車。
//   車上 7 台以下：去車數比例最高的站裝車，裝到該站剩半滿或車上滿 14 台。
//   只考慮貨車能停的站，跳過別台車正要去（或正在作業）的站。沒有站可以搬就等 60 秒。
//   到站時照當下車數重算；已經不能搬就重新選站。
static int can(const Obs *S, const Truck *v, int s, int put) {
  int c = S->w->cap[s], b = S->bikes[s], n = put ? c / 2 - b : b - (c + 1) / 2, m = put ? v->load : S->w->truck_cap - v->load; return n < m ? n : m;
}
static int naive(const Obs *S, const Policy *P, int i, int *a, int *k) {
  const World *w = S->w; const Truck *v = &S->v[i]; int put = v->load > 7, best = -1; double br = 0; (void)P;
  if (v->cmd == C_GO && v->tgt == v->at) { int n = can(S, v, v->at, put); if (n > 0) { *a = v->at; *k = n; return put ? C_UNLOAD : C_LOAD; } }
  for (int q = 0; q < w->nstop; q++) { int s = w->stops[q], busy = 0; for (int j = 0; j < S->nv; j++) if (j != i && S->v[j].phase && S->v[j].tgt == s) busy = 1;
    if (busy || can(S, v, s, put) < 1) continue; double r = (double)S->bikes[s] / w->cap[s]; if (best < 0 || (put ? r < br : r > br)) { best = s; br = r; } }
  if (best < 0) { *a = 0; *k = 60; return C_WAIT; }
  int n = can(S, v, best, put); *a = best; if (best == v->at) { *k = n; return put ? C_UNLOAD : C_LOAD; }
  *k = put ? n : -n; return C_GO;
}
