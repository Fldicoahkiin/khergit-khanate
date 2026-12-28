/* 静止场景的关键帧重投影: 用少量高质量关键帧(颜色 + 深度 + 相机)重建任意时刻的画面, 并对快门时段取样得到真实的运动模糊。
   cc -O3 -march=native -o warp warp.c -lm -lpthread        (苹果芯片用 -mcpu=native)
   warp keys.txt cams.txt W H OW OH SUB THREADS > out.rgb
   keys.txt: 每行 "t 颜色文件(rgb16le) 深度文件(f32le) fx m00..m23"; cams.txt: 每行 "t fx m00..m23", 每 SUB 行合成一帧。
   相机矩阵是 3x4 的相机→世界, 相机看向 -Z, 上方为 +Y。 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>
#include <pthread.h>
typedef struct { double t, fx, m[12]; uint16_t *c; float *z; uint8_t *cut; } Key;
typedef struct { double t, fx, m[12]; } Cam;
static int W, H, OW, OH, SUB, NT; static Key *K; static int nK; static Cam *C; static int nC;
static void *rd(const char *p, size_t n) { FILE *f = fopen(p, "rb"); void *b = malloc(n); if (!f || fread(b, 1, n, f) != n) { fprintf(stderr, "读取失败 %s\n", p); exit(1); } fclose(f); return b; }
/* 相邻像素是否属于同一连续表面: 平面在屏幕空间里 1/z 是线性的 */
static inline int joined(float a0, float a, float b, float b1) {
    float d = b-a, m = (a < b ? a : b); if (fabsf(d) < .006f*m) return 1;
    float e0 = fabsf(d-(a-a0)), e1 = fabsf(d-(b1-b)); return (e0 < e1 ? e0 : e1) < .0045f*m && fabsf(d) < .35f*m;
}
static void prep(Key *k) {      /* cut: 1=右边断开 2=下边断开; 深度就地换成 1/z */
    size_t n = (size_t)W*H; for (size_t i = 0; i < n; i++) { float z = k->z[i]; k->z[i] = 1.f/(z > 3e4f ? 3e4f : z < .02f ? .02f : z); }
    k->cut = calloc(n, 1); float *q = k->z;
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { size_t i = (size_t)y*W+x;
        if (x+1 < W && !joined(q[x ? i-1 : i], q[i], q[i+1], q[x+2 < W ? i+2 : i+1])) k->cut[i] |= 1;
        if (y+1 < H && !joined(q[y ? i-W : i], q[i], q[i+W], q[y+2 < H ? i+2*W : i+W])) k->cut[i] |= 2; }
    /* 4 = 沾了前景颜色的背景像素: 3 像素内有明显更近的东西。抗锯齿和降噪会把前景颜色混进来, 投影后变成残影 */
    float *mx = malloc(n*4), *m2 = malloc(n*4); uint8_t *ct = malloc(n), *c2 = malloc(n); const int R = 3;
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { float m = 0; uint8_t c = 0; for (int d = -R; d <= R; d++) { int u = x+d; if (u < 0 || u >= W) continue; size_t j = (size_t)y*W+u; if (q[j] > m) m = q[j]; c |= k->cut[j]&3; } mx[(size_t)y*W+x] = m; ct[(size_t)y*W+x] = c; }
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { float m = 0; uint8_t c = 0; for (int d = -R; d <= R; d++) { int v = y+d; if (v < 0 || v >= H) continue; size_t j = (size_t)v*W+x; if (mx[j] > m) m = mx[j]; c |= ct[j]; } m2[(size_t)y*W+x] = m; c2[(size_t)y*W+x] = c; }
    for (size_t i = 0; i < n; i++) if (c2[i] && m2[i] > q[i]*1.05f) k->cut[i] |= 4;
    free(mx); free(m2); free(ct); free(c2);
}
typedef struct { float *iz, *u, *v; uint8_t *f; } Lay;     /* 目标视图: 1/z, 源坐标, 置信(2=连续面 1=单像素) */
typedef struct { float x, y, iz, uz, vz; } V;
static inline void tri(Lay *L, const V *a, const V *b, const V *c, uint8_t fl) {
    float x0 = fminf(a->x, fminf(b->x, c->x)), x1 = fmaxf(a->x, fmaxf(b->x, c->x)), y0 = fminf(a->y, fminf(b->y, c->y)), y1 = fmaxf(a->y, fmaxf(b->y, c->y));
    int ix0 = (int)ceilf(x0-.5f), ix1 = (int)floorf(x1-.5f), iy0 = (int)ceilf(y0-.5f), iy1 = (int)floorf(y1-.5f);
    if (ix0 < 0) ix0 = 0; if (iy0 < 0) iy0 = 0; if (ix1 >= OW) ix1 = OW-1; if (iy1 >= OH) iy1 = OH-1; if (ix0 > ix1 || iy0 > iy1) return;
    float ar = (b->x-a->x)*(c->y-a->y)-(b->y-a->y)*(c->x-a->x); if (fabsf(ar) < 1e-9f) return; float r = 1.f/ar;
    for (int y = iy0; y <= iy1; y++) for (int x = ix0; x <= ix1; x++) {
        float px = x+.5f, py = y+.5f, w1 = ((px-a->x)*(c->y-a->y)-(py-a->y)*(c->x-a->x))*r, w2 = ((b->x-a->x)*(py-a->y)-(b->y-a->y)*(px-a->x))*r, w0 = 1.f-w1-w2;
        if (w0 < -1e-4f || w1 < -1e-4f || w2 < -1e-4f) continue;
        float iz = w0*a->iz+w1*b->iz+w2*c->iz; size_t i = (size_t)y*OW+x;
        float lim = L->iz[i]; if (iz <= lim*(fl < L->f[i] ? 1.02f : fl > L->f[i] ? .985f : 1.f)) continue;
        L->iz[i] = iz; L->u[i] = (w0*a->uz+w1*b->uz+w2*c->uz)/iz; L->v[i] = (w0*a->vz+w1*b->vz+w2*c->vz)/iz; L->f[i] = fl; }
}
typedef struct { double r[9], t[3], fk, ft; } Rel;
static Rel rel(const Key *k, const Cam *c) {              /* 源相机 → 目标相机 */
    Rel R; for (int i = 0; i < 3; i++) { for (int j = 0; j < 3; j++) { double s = 0; for (int q = 0; q < 3; q++) s += c->m[q*4+i]*k->m[q*4+j]; R.r[i*3+j] = s; } double s = 0; for (int q = 0; q < 3; q++) s += c->m[q*4+i]*(k->m[q*4+3]-c->m[q*4+3]); R.t[i] = s; }
    R.fk = k->fx; R.ft = c->fx*OW/(double)W; return R;
}
static inline int proj(const Rel *R, float u, float v, float iz, V *o) {
    double dx = (u-W*.5)/R->fk, dy = -(v-H*.5)/R->fk, dz = -1, w = iz;       /* 齐次: P*iz = d + ... */
    double x = R->r[0]*dx+R->r[1]*dy+R->r[2]*dz+R->t[0]*w, y = R->r[3]*dx+R->r[4]*dy+R->r[5]*dz+R->t[1]*w, z = -(R->r[6]*dx+R->r[7]*dy+R->r[8]*dz+R->t[2]*w);
    if (z < .02) return 0; float q = (float)(w/z); o->x = (float)(OW*.5+R->ft*x/z); o->y = (float)(OH*.5-R->ft*y/z); o->iz = q; o->uz = u*q; o->vz = v*q; return 1;
}
static void layer(const Key *k, const Cam *c, Lay *L, V *row, uint8_t *ok) {
    size_t n = (size_t)OW*OH; memset(L->iz, 0, n*4); memset(L->f, 0, n); Rel R = rel(k, c); V *a = row, *b = row+W; uint8_t *oa = ok, *ob = ok+W;
    for (int x = 0; x < W; x++) oa[x] = proj(&R, x+.5f, .5f, k->z[x], a+x);
    for (int y = 0; y < H; y++) {
        size_t i0 = (size_t)y*W; if (y+1 < H) for (int x = 0; x < W; x++) ob[x] = proj(&R, x+.5f, y+1.5f, k->z[i0+W+x], b+x);
        for (int x = 0; x < W; x++) { size_t i = i0+x; int cutme = k->cut[i]&3;
            if (x+1 < W && y+1 < H) { int e = (k->cut[i]&1)|(k->cut[i]&2)|(k->cut[i+1]&2)|(k->cut[i+W]&1);
                if (!e && oa[x] && oa[x+1] && ob[x] && ob[x+1]) { tri(L, a+x, a+x+1, b+x, 2); tri(L, a+x+1, b+x+1, b+x, 2); } cutme |= e; }
            if (x) cutme |= k->cut[i-1]&1; if (y) cutme |= k->cut[i-W]&2; if (x && y) cutme |= k->cut[i-1-W]&3;
            if (cutme || !x || !y || x == W-1 || y == H-1) { V q[4]; float z = k->z[i]; if (proj(&R, x-.02f, y-.02f, z, q) && proj(&R, x+1.02f, y-.02f, z, q+1) && proj(&R, x-.02f, y+1.02f, z, q+2) && proj(&R, x+1.02f, y+1.02f, z, q+3)) { tri(L, q, q+1, q+2, 1); tri(L, q+1, q+3, q+2, 1); } } }
        V *t = a; a = b; b = t; uint8_t *s = oa; oa = ob; ob = s; }
}
static inline float cr(float t, float a, float b, float c, float d) { return b+.5f*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a))); }
static inline void samp(const Key *k, float u, float v, float *o) {     /* Catmull-Rom, 限幅防振铃 */
    float x = u-.5f, y = v-.5f; int ix = (int)floorf(x), iy = (int)floorf(y); float fx = x-ix, fy = y-iy; int X[4], Y[4];
    for (int i = 0; i < 4; i++) { X[i] = ix-1+i; X[i] = X[i] < 0 ? 0 : X[i] >= W ? W-1 : X[i]; Y[i] = iy-1+i; Y[i] = Y[i] < 0 ? 0 : Y[i] >= H ? H-1 : Y[i]; }
    const uint16_t *p[4]; for (int j = 0; j < 4; j++) p[j] = k->c+(size_t)Y[j]*W*3;
    for (int c = 0; c < 3; c++) { float r[4], lo = 1e9f, hi = -1e9f; for (int j = 0; j < 4; j++) { float q[4]; for (int i = 0; i < 4; i++) q[i] = p[j][X[i]*3+c]; r[j] = cr(fx, q[0], q[1], q[2], q[3]); if (j == 1 || j == 2) for (int i = 1; i < 3; i++) { lo = fminf(lo, q[i]); hi = fmaxf(hi, q[i]); } }
        float s = cr(fy, r[0], r[1], r[2], r[3]), m = (hi-lo)*.12f; o[c] = s < lo-m ? lo-m : s > hi+m ? hi+m : s; }
}
static void fill(float *im, float *w) {      /* 空洞: 逐级缩小再放大填补 */
    int w0 = OW, h0 = OH, n = 0; float *I[14], *A[14]; int Ws[14], Hs[14]; I[0] = im; A[0] = w; Ws[0] = w0; Hs[0] = h0;
    while (n < 12 && Ws[n] > 4 && Hs[n] > 4) { int a = (Ws[n]+1)/2, b = (Hs[n]+1)/2; I[n+1] = calloc((size_t)a*b*3, 4); A[n+1] = calloc((size_t)a*b, 4); Ws[n+1] = a; Hs[n+1] = b;
        for (int y = 0; y < Hs[n]; y++) for (int x = 0; x < Ws[n]; x++) { size_t i = (size_t)y*Ws[n]+x, j = (size_t)(y/2)*a+x/2; float q = A[n][i] > 0; if (q == 0) continue; A[n+1][j] += 1; for (int c = 0; c < 3; c++) I[n+1][j*3+c] += I[n][i*3+c]; }
        for (size_t j = 0; j < (size_t)a*b; j++) if (A[n+1][j] > 0) for (int c = 0; c < 3; c++) I[n+1][j*3+c] /= A[n+1][j]; n++; }
    for (int l = n-1; l >= 0; l--) { for (int y = 0; y < Hs[l]; y++) for (int x = 0; x < Ws[l]; x++) { size_t i = (size_t)y*Ws[l]+x, j = (size_t)(y/2)*Ws[l+1]+x/2; if (A[l][i] <= 0) { int a2 = Ws[l+1], b2 = Hs[l+1]; float fx = (x+.5f)*.5f-.5f, fy = (y+.5f)*.5f-.5f; int x0 = (int)floorf(fx), y0 = (int)floorf(fy); fx -= x0; fy -= y0; float s = 0, o[3] = {0, 0, 0};      /* 双线性放大, 不留方块 */
                for (int q = 0; q < 4; q++) { int xx = x0+(q&1), yy = y0+(q>>1); if (xx < 0 || yy < 0 || xx >= a2 || yy >= b2) continue; size_t k = (size_t)yy*a2+xx; float w = ((q&1) ? fx : 1-fx)*((q>>1) ? fy : 1-fy)*(A[l+1][k] > 0); s += w; for (int c = 0; c < 3; c++) o[c] += w*I[l+1][k*3+c]; }
                for (int c = 0; c < 3; c++) I[l][i*3+c] = s > 1e-6f ? o[c]/s : I[l+1][j*3+c]; if (s > 1e-6f) A[l][i] = 1e-6f; } } free(I[l+1]); free(A[l+1]); }
}
static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER; static pthread_cond_t cv = PTHREAD_COND_INITIALIZER; static int nextF = 0, wrote = 0; static double holes = 0, worst = 0; static int worstF = 0;
static void *work(void *_) {
    size_t n = (size_t)OW*OH; Lay L[4]; for (int i = 0; i < 4; i++) { L[i].iz = malloc(n*4); L[i].u = malloc(n*4); L[i].v = malloc(n*4); L[i].f = malloc(n); }
    V *row = malloc(sizeof(V)*W*2); uint8_t *ok = malloc(W*2); float *acc = malloc(n*12), *im = malloc(n*12), *wt = malloc(n*4); uint8_t *out = malloc(n*3);
    for (;;) { pthread_mutex_lock(&mu); int f = nextF++; pthread_mutex_unlock(&mu); if (f*SUB >= nC) break; memset(acc, 0, n*12); double miss = 0;
        for (int s = 0; s < SUB; s++) { const Cam *c = &C[f*SUB+s]; int b = 0; while (b < nK && K[b].t <= c->t) b++; int A = b-1; if (A < 0) A = 0; if (b >= nK) b = nK-1;
            int id[4] = {A, b, A-1, b+1}; float tw = b == A ? 0 : (float)((c->t-K[A].t)/(K[b].t-K[A].t)); tw = tw*tw*(3-2*tw);
            for (int q = 0; q < 4; q++) { if (id[q] < 0 || id[q] >= nK || (q == 1 && b == A)) { id[q] = -1; continue; } if (q >= 2) { size_t h = 0; for (size_t i = 0; i < n; i += 7) h += !(L[0].iz[i] > 0 || (id[1] >= 0 && L[1].iz[i] > 0)); if (h*7 < n/4000) { id[q] = -1; continue; } } layer(&K[id[q]], c, &L[q], row, ok); }
            for (size_t i = 0; i < n; i++) { float best = 0; for (int q = 0; q < 4; q++) if (id[q] >= 0 && L[q].iz[i] > best && (q < 2 || best == 0)) best = L[q].iz[i];
                float sw = 0, o[3] = {0, 0, 0}; for (int q = 0; q < 4; q++) { if (id[q] < 0 || L[q].iz[i] <= 0 || (q >= 2 && sw > 0)) continue; if (L[q].iz[i] < best*.965f) continue; float w = (q == 0 ? 1-tw : q == 1 ? tw : .2f)+.004f; if (L[q].f[i] < 2) w *= .30f; { int su = (int)L[q].u[i], sv = (int)L[q].v[i]; su = su < 0 ? 0 : su >= W ? W-1 : su; sv = sv < 0 ? 0 : sv >= H ? H-1 : sv; if (K[id[q]].cut[(size_t)sv*W+su]&4) w *= .02f; } float p[3]; samp(&K[id[q]], L[q].u[i], L[q].v[i], p); for (int c_ = 0; c_ < 3; c_++) o[c_] += w*p[c_]; sw += w; }
                if (sw > 0) { for (int c_ = 0; c_ < 3; c_++) im[i*3+c_] = o[c_]/sw; wt[i] = 1; } else { wt[i] = 0; im[i*3] = im[i*3+1] = im[i*3+2] = 0; miss++; } }
            fill(im, wt); for (size_t i = 0; i < n*3; i++) { float v = im[i]/65535.f; acc[i] += v*v; } }
        uint32_t rs = 1234567u+f*7919u; for (size_t i = 0; i < n*3; i++) { rs ^= rs << 13; rs ^= rs >> 17; rs ^= rs << 5; float v = sqrtf(acc[i]/SUB)*255.f+(rs&1023)/1023.f; out[i] = v < 0 ? 0 : v > 255 ? 255 : (uint8_t)v; }
        pthread_mutex_lock(&mu); while (wrote != f) pthread_cond_wait(&cv, &mu); fwrite(out, 1, n*3, stdout); wrote++; double m = miss/SUB/n; holes += m; if (m > worst) { worst = m; worstF = f; } pthread_cond_broadcast(&cv); pthread_mutex_unlock(&mu); }
    return 0;
}
int main(int argc, char **argv) {
    if (argc < 9) return 1; W = atoi(argv[3]); H = atoi(argv[4]); OW = atoi(argv[5]); OH = atoi(argv[6]); SUB = atoi(argv[7]); NT = atoi(argv[8]); K = calloc(400, sizeof(Key)); C = calloc(200000, sizeof(Cam));
    FILE *f = fopen(argv[1], "r"); char a[2048], b[2048]; while (fscanf(f, "%lf %2047s %2047s %lf", &K[nK].t, a, b, &K[nK].fx) == 4) { for (int i = 0; i < 12; i++) if (fscanf(f, "%lf", &K[nK].m[i]) != 1) return 2; K[nK].c = rd(a, (size_t)W*H*6); K[nK].z = rd(b, (size_t)W*H*4); prep(&K[nK]); nK++; } fclose(f);
    f = fopen(argv[2], "r"); while (fscanf(f, "%lf %lf", &C[nC].t, &C[nC].fx) == 2) { for (int i = 0; i < 12; i++) if (fscanf(f, "%lf", &C[nC].m[i]) != 1) return 2; nC++; } fclose(f);
    pthread_t th[64]; for (int i = 0; i < NT; i++) pthread_create(&th[i], 0, work, 0); for (int i = 0; i < NT; i++) pthread_join(th[i], 0);
    fprintf(stderr, "WARP 帧 %d 关键帧 %d 平均空洞 %.4f%% 最大 %.3f%% @%d\n", wrote, nK, 100*holes/(wrote ? wrote : 1), 100*worst, worstF); return 0;
}
