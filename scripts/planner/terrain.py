"""高度场：噪声、河道、街道找坡、地块整平。所有高度单位为米。"""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt

def _hash(ix, iy, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / float(0xFFFFFF)

def vnoise(x, y, seed=0):
    ix, iy = np.floor(x), np.floor(y); fx, fy = x - ix, y - iy
    fx = fx*fx*fx*(fx*(fx*6-15)+10); fy = fy*fy*fy*(fy*(fy*6-15)+10)
    a = _hash(ix, iy, seed); b = _hash(ix+1, iy, seed); c = _hash(ix, iy+1, seed); d = _hash(ix+1, iy+1, seed)
    return (a*(1-fx)+b*fx)*(1-fy) + (c*(1-fx)+d*fx)*fy

def fbm(x, y, seed=0, octv=5, gain=.5, lac=2.03):
    s = 0; a = 1; n = 0
    for i in range(octv):
        s = s + a*(vnoise(x, y, seed+i*17)*2-1); n += a; a *= gain; x = x*lac+13.7; y = y*lac-7.1
    return s/n

def ridged(x, y, seed=0, octv=6):
    s = 0; a = 1; n = 0; w = 1
    for i in range(octv):
        v = 1-np.abs(vnoise(x, y, seed+i*31)*2-1); v = v*v*w; w = np.clip(v*1.6, 0, 1)
        s = s+a*v; n += a; a *= .5; x = x*2.07+5.3; y = y*2.07+1.9
    return s/n

def smooth(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)

def dist_polyline(X, Y, pts, ret_t=False):
    """到折线距离；ret_t 时额外返回沿线最近点的归一化顶点参数 (段号+t)。"""
    D = np.full(X.shape, 1e9); T = np.zeros(X.shape)
    for i in range(len(pts)-1):
        ax, ay = pts[i][:2]; bx, by = pts[i+1][:2]; dx, dy = bx-ax, by-ay; L = dx*dx+dy*dy+1e-9
        t = np.clip(((X-ax)*dx+(Y-ay)*dy)/L, 0, 1); d = np.hypot(X-ax-t*dx, Y-ay-t*dy)
        m = d < D; D = np.where(m, d, D); T = np.where(m, i+t, T)
    return (D, T) if ret_t else D

class HeightField:
    """1 m 分辨率内区网格，外区按解析函数求值。"""
    def __init__(self, func, R=260, res=1.0):
        self.func = func; self.R = R; self.res = res
        n = int(2*R/res)+1; ax = np.linspace(-R, R, n)
        self.X, self.Y = np.meshgrid(ax, ax); self.H = func(self.X, self.Y).astype(np.float64)
    def sample(self, x, y):
        x = np.asarray(x, float); y = np.asarray(y, float)
        ins = (np.abs(x) <= self.R) & (np.abs(y) <= self.R)
        v = map_coordinates(self.H, [(np.clip(y, -self.R, self.R)+self.R)/self.res, (np.clip(x, -self.R, self.R)+self.R)/self.res], order=1)
        if np.all(ins): return v
        return np.where(ins, v, self.func(x, y))
    def z(self, x, y): return float(self.sample(np.array([x]), np.array([y]))[0])
    def grade_street(self, pts, width, zs, blend=7.0):
        """把街道走廊压到给定纵坡上，两侧在 blend 米内过渡。"""
        D, T = dist_polyline(self.X, self.Y, pts, True)
        i = np.clip(T.astype(int), 0, len(zs)-2); f = T-i; z = np.array(zs, float)
        target = z[i]*(1-f)+z[i+1]*f
        w = 1-smooth(width/2+.5, width/2+blend, D)
        self.H = self.H*(1-w)+target*w
    def flatten_mask(self, mask, z, feather=2.0):
        d = distance_transform_edt(~mask)*self.res
        w = 1-smooth(0, feather, d); self.H = self.H*(1-w)+z*w
    def level_poly(self, g, z, feather=1.6):
        """只在 g 周围的小窗口里整平, 供大量门前地面使用"""
        from shapely import contains_xy
        x0, y0, x1, y1 = g.bounds; m = feather+2*self.res; i0, j0 = (max(0, int((v-m+self.R)/self.res)) for v in (y0, x0)); i1, j1 = (int((v+m+self.R)/self.res)+2 for v in (y1, x1))
        n = self.H.shape[0]; ax = np.linspace(-self.R, self.R, n); X, Y = np.meshgrid(ax[j0:j1], ax[i0:i1]); k = contains_xy(g, X, Y)
        if not k.any(): return
        w = 1-smooth(0, feather, distance_transform_edt(~k)*self.res); self.H[i0:i1, j0:j1] = self.H[i0:i1, j0:j1]*(1-w)+z*w
    def blur_mask(self, mask, sigma):
        b = gaussian_filter(self.H, sigma/self.res); w = gaussian_filter(mask.astype(float), 1.5)
        self.H = self.H*(1-w)+b*w

GER_R = dict(ger_white=2.85, ger_felt=2.45, ger_small=1.90)
def flatten_gers(items, X, Y, H):
    """毡帐占地整平到帐心高程, 1.3 m 内过渡, 免得地面从帐内地毯穿出"""
    H = H.copy()
    for i in items:
        R = GER_R.get(i[0])
        if not R: continue
        R *= i[5]; m = (np.abs(X-i[1]) < R+2.2) & (np.abs(Y-i[2]) < R+2.2)
        if not m.any(): continue
        w = 1-smooth(R+.45, R+1.75, np.hypot(X[m]-i[1], Y[m]-i[2])); H[m] = H[m]*(1-w)+i[3]*w
    return H
