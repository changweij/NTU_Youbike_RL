// net.py 的 C 版：同樣的網路、損失、梯度，逐筆算。tests 會和 numpy 版核對。
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct { long F, G, S, H, O; float *Wx, *Es, *Wg, *b1, *W2, *Wc, *b2, *W3, *b3, *w4, *w5, *b4; } Net;
static inline void axpy(float *restrict y, const float *restrict x, float a, long n) { for (long i = 0; i < n; i++) y[i] += a * x[i]; }
static inline float dot(const float *restrict x, const float *restrict y, long n) { float s = 0; for (long i = 0; i < n; i++) s += x[i] * y[i]; return s; }
typedef float V __attribute__((vector_size(64), aligned(4)));
// Y[n][H] += A · B[K][H]，A 的第 (i, k) 個在 A[i*rs + k*cs]。H 是 16 的倍數。累加都留在暫存器裡
static void gemm(float *Y, const float *A, const float *B, long n, long K, long H, long rs, long cs) {
  long i = 0;
  if (H % 32 == 0) for (; i + 2 <= n; i += 2) for (long j = 0; j < H; j += 32) { V *p = (V *)(Y + i * H + j), *q = (V *)(Y + (i + 1) * H + j), a = p[0], b = p[1], c = q[0], d = q[1]; const float *u = A + i * rs, *v = u + rs;
    for (long k = 0; k < K; k++) { const V *r = (const V *)(B + k * H + j); float x = u[k * cs], y = v[k * cs]; a += x * r[0]; b += x * r[1]; c += y * r[0]; d += y * r[1]; } p[0] = a; p[1] = b; q[0] = c; q[1] = d; }
  for (; i < n; i++) for (long j = 0; j < H; j += 16) { V *p = (V *)(Y + i * H + j), a = p[0]; for (long k = 0; k < K; k++) a += A[i * rs + k * cs] * *(const V *)(B + k * H + j); p[0] = a; }
}
typedef struct { float *h1, *h2, *c, *m, *e1, *e2, *t, *W2T, *W3T, *q3; } Buf;
static Buf mk(const Net *p) { long H = p->H, S = p->S, O = p->O; float *q = calloc(4 * S * H + 3 * H + H * H + 2 * O * H, 4); Buf b; b.h1 = q; b.h2 = q + S * H; b.e1 = q + 2 * S * H; b.e2 = q + 3 * S * H; b.W2T = q + 4 * S * H; b.c = b.W2T + H * H; b.m = b.c + H; b.t = b.m + H; b.W3T = b.t + H; b.q3 = b.W3T + O * H;
  for (long i = 0; i < H; i++) { for (long j = 0; j < H; j++) b.W2T[j * H + i] = p->W2[i * H + j]; for (long o = 0; o < O; o++) b.W3T[o * H + i] = p->W3[i * O + o]; } return b; }
static void done(const Net *p, const Net *q, Buf *b) { if (q) for (long i = 0; i < p->H; i++) for (long o = 0; o < p->O; o++) q->W3[i * p->O + o] += b->q3[o * p->H + i]; free(b->h1); }
static void fwd(const Net *p, const Buf *b, const float *x, const float *g, float *st, float *gl) {
  long H = p->H, S = p->S, O = p->O, n = S * H; float *t = b->t, *h1 = b->h1, *h2 = b->h2; memcpy(t, p->b1, H * 4); gemm(t, g, p->Wg, 1, p->G, H, p->G, 1);
  for (long s = 0; s < S; s++) for (long i = 0; i < H; i++) h1[s * H + i] = t[i] + p->Es[s * H + i];
  gemm(h1, x, p->Wx, S, p->F, H, p->F, 1); for (long i = 0; i < n; i++) h1[i] = h1[i] > 0 ? h1[i] : 0;
  for (long i = 0; i < H; i++) b->c[i] = b->m[i] = 0; for (long s = 0; s < S; s++) axpy(b->c, h1 + s * H, 1.f / S, H);
  memcpy(t, p->b2, H * 4); gemm(t, b->c, p->Wc, 1, H, H, H, 1); for (long s = 0; s < S; s++) memcpy(h2 + s * H, t, H * 4);
  gemm(h2, h1, p->W2, S, H, H, H, 1); for (long i = 0; i < n; i++) h2[i] = h2[i] > 0 ? h2[i] : 0;
  for (long s = 0; s < S; s++) { axpy(b->m, h2 + s * H, 1.f / S, H); for (long o = 0; o < O; o++) st[s * O + o] = p->b3[o] + dot(h2 + s * H, b->W3T + o * H, H); }
  *gl = dot(b->m, p->w4, H) + dot(g, p->w5, p->G) + p->b4[0];
}
static void bwd(const Net *p, const Net *q, const Buf *b, const float *x, const float *g, const float *dst, float dgl) {
  long H = p->H, S = p->S, O = p->O, n = S * H; float s2[H], s1[H], *e2 = b->e2, *e1 = b->e1; for (long i = 0; i < H; i++) s1[i] = s2[i] = 0;
  axpy(q->w4, b->m, dgl, H); axpy(q->w5, g, dgl, p->G); q->b4[0] += dgl;
  for (long s = 0; s < S; s++) { axpy(q->b3, dst + s * O, 1, O); for (long i = 0; i < H; i++) e2[s * H + i] = dgl / S * p->w4[i]; }
  gemm(b->q3, dst, b->h2, O, S, H, 1, O); gemm(e2, dst, b->W3T, S, O, H, O, 1); for (long i = 0; i < n; i++) e2[i] = b->h2[i] > 0 ? e2[i] : 0;
  for (long s = 0; s < S; s++) axpy(s2, e2 + s * H, 1, H);
  gemm(q->W2, b->h1, e2, H, S, H, 1, H); axpy(q->b2, s2, 1, H); for (long i = 0; i < H; i++) axpy(q->Wc + i * H, s2, b->c[i], H);
  for (long i = 0; i < H; i++) e1[i] = dot(p->Wc + i * H, s2, H) / S; for (long s = 1; s < S; s++) memcpy(e1 + s * H, e1, H * 4);
  gemm(e1, e2, b->W2T, S, H, H, H, 1); for (long i = 0; i < n; i++) e1[i] = b->h1[i] > 0 ? e1[i] : 0;
  for (long s = 0; s < S; s++) axpy(s1, e1 + s * H, 1, H); axpy(q->Es, e1, 1, n); gemm(q->Wx, x, e1, p->F, S, H, 1, p->F);
  axpy(q->b1, s1, 1, H); for (long i = 0; i < p->G; i++) axpy(q->Wg + i * H, s1, g[i], H);
}
void net_forward(const Net *p, long n, const float *x, const float *g, float *st, float *gl) {
  Buf b = mk(p); for (long i = 0; i < n; i++) fwd(p, &b, x + i * p->S * p->F, g + i * p->G, st + i * p->S * p->O, gl + i); done(p, NULL, &b);
}
// out：pg、熵、kl、clip 比例（都已平均）
void net_actor(const Net *p, const Net *q, long n, const float *x, const float *g, const unsigned char *mask, const float *prior, const long *a, const double *old, const double *adv, double clip, double ent, double *out) {
  Buf b = mk(p); long A = p->S * p->O + 1; float z[A], d[A]; double pr[A], lp[A]; memset(out, 0, 32);
  for (long i = 0; i < n; i++) { const unsigned char *k = mask + i * A; const float *X = x + i * p->S * p->F, *G = g + i * p->G; fwd(p, &b, X, G, z, z + A - 1); if (prior) for (long j = 0; j < A; j++) z[j] += prior[i * A + j];
    double mx = -1e30, Z = 0, H = 0; for (long j = 0; j < A; j++) if (k[j] && z[j] > mx) mx = z[j];
    for (long j = 0; j < A; j++) if (k[j]) Z += pr[j] = exp(z[j] - mx); double lz = log(Z);
    for (long j = 0; j < A; j++) if (k[j]) { pr[j] /= Z; lp[j] = z[j] - mx - lz; H -= pr[j] * lp[j]; }
    double lr = lp[a[i]] - old[i], r = exp(lr), c = r < 1 - clip ? 1 - clip : r > 1 + clip ? 1 + clip : r, t1 = r * adv[i], t2 = c * adv[i], w = (t1 <= t2 ? -t1 : 0) / n; if (clip < 0) { w = -1. / n; t1 = t2 = lp[a[i]]; }   // clip < 0：模仿用的交叉熵
    for (long j = 0; j < A; j++) d[j] = k[j] ? -pr[j] * w + ent / n * pr[j] * (lp[j] + H) : 0; d[a[i]] += w;
    out[0] -= (t1 < t2 ? t1 : t2) / n; out[1] += H / n; out[2] += (r - 1 - lr) / n; out[3] += (fabs(r - 1) > clip) / (double)n;
    bwd(p, q, &b, X, G, d, d[A - 1]); }
  done(p, q, &b);
}
void net_critic(const Net *p, const Net *q, long n, const float *x, const float *g, const double *target, double *loss) {
  Buf b = mk(p); long S = p->S; float st[S], d[S], gl; *loss = 0;
  for (long i = 0; i < n; i++) { const float *X = x + i * S * p->F, *G = g + i * p->G; fwd(p, &b, X, G, st, &gl); double v = gl; for (long s = 0; s < S; s++) v += st[s] / S;
    double e = v - target[i]; *loss += .5 * e * e / n; for (long s = 0; s < S; s++) d[s] = e / n / S; bwd(p, q, &b, X, G, d, e / n); }
  done(p, q, &b);
}
