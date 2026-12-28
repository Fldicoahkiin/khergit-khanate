"""演示片配乐: 全部由程序合成(低音嗡鸣、呼麦泛音、马头琴、弹拨、手鼓、风声), 不含任何采样或他人作品。
python3 music.py 输出.wav 总秒数 [段落起点秒,逗号分隔]"""
import sys, wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, lfilter
SR = 48000; out, DUR = sys.argv[1], float(sys.argv[2]); marks = [float(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else [0, .33*DUR, .5*DUR, .66*DUR, .8*DUR, .9*DUR]
N = int(DUR*SR); R = np.random.RandomState(7); t = np.arange(N)/SR; L = np.zeros((N, 2)); WET = np.zeros((N, 2))
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def add(x, at, g, pan=0., wet=.3):
    i = int(at*SR); n = min(len(x), N-i)
    if n <= 0 or i < 0: return
    a = np.array([np.cos((pan+1)*np.pi/4), np.sin((pan+1)*np.pi/4)])*g; L[i:i+n] += x[:n, None]*a*(1-wet*.5); WET[i:i+n] += x[:n, None]*a*wet
def env(n, a, r): e = np.ones(n); k = int(a*SR); q = int(r*SR); e[:k] = np.linspace(0, 1, k)**.7; e[-q:] *= np.linspace(1, 0, q)**1.5; return e
F = lambda n: 440*2**((n-69)/12)            # D 羽调: D F G A C
SC = [38, 41, 43, 45, 48, 50, 53, 55, 57, 60, 62, 65, 67, 69, 72, 74]
sec = lambda s: next((i for i in range(len(marks)-1, -1, -1) if s >= marks[i]), 0)
# 风
w = bp(R.randn(N), 180, 900)*(.5+.5*np.sin(2*np.pi*.07*t+1)*np.sin(2*np.pi*.031*t)); g = np.interp(t, [0, 3, 12, 20, DUR-10, DUR], [.0, .5, .32, .10, .10, .35]); add(w*g, 0, .30, -.2, .2)
# 低音嗡鸣 + 呼麦泛音
ph = 2*np.pi*np.cumsum(F(38)*(1+.0022*np.sin(2*np.pi*4.6*t)+.001*np.sin(2*np.pi*.21*t)))/SR; saw = sum(np.sin(k*ph)/k**.9 for k in range(1, 34)); dr = lp(saw, 520)*np.interp(t, [0, 5, 14, DUR-6, DUR], [0, .8, .62, .62, 0]); add(dr, 0, .085, 0, .35); add(lp(sum(np.sin(k*ph*1.4983)/k for k in range(1, 14)), 700)*np.interp(t, [0, 10, 16, DUR-6, DUR], [0, 0, .5, .5, 0]), 0, .05, .3, .35)
H = [6, 8, 9, 8, 6, 9, 10, 12, 10, 9, 8, 6]; kh = np.zeros(N); st = 0
for blk in ((1.5, 13.5), (marks[min(3, len(marks)-1)]-1, marks[min(3, len(marks)-1)]+11), (DUR-13, DUR-1.5)):
    a, b = (int(max(0, q)*SR) for q in blk); n = b-a; tt = np.arange(n)/SR; k = np.interp(tt, np.linspace(0, n/SR, len(H)), H); k = np.round(k); k = lp(k, 9); f0 = F(38); car = sum(np.sin(q*ph[a:b])*np.exp(-((q-k)/.42)**2) for q in range(5, 14)); add(car*env(n, 1.2, 2.), a/SR, .13, .15, .6); add(bp(saw[a:b], 300, 700)*env(n, 1., 2.), a/SR, .05, -.1, .4)
# 马头琴
def bow(f, d, vib=1.):
    n = int(d*SR); tt = np.arange(n)/SR; fr = f*(1+.0065*vib*np.sin(2*np.pi*5.4*tt)*np.clip(tt/.35, 0, 1)); fr[:int(.05*SR)] *= np.linspace(.965, 1, int(.05*SR)); p = 2*np.pi*np.cumsum(fr)/SR; x = sum(np.sin(k*p+.3*k)/k**1.05 for k in range(1, 22)); x = .55*bp(x, 260, 620)+.75*bp(x, 900, 1700)+.35*lp(x, 420)+.02*bp(R.randn(n), 1500, 5000); return x*env(n, .09, min(.35, d*.4))
def melody(at, M, g=.16, octv=0, pan=-.2, beat=.6):
    for i, d in M:
        if i is not None: add(bow(F(SC[i]+12*octv), d*beat*1.04), at, g, pan, .45)
        at += d*beat
A = [(8, 3), (10, 1), (9, 2), (8, 2), (7, 3), (6, 1), (5, 4)]; B = [(10, 2), (11, 1), (12, 1), (13, 3), (12, 1), (11, 2), (10, 2), (8, 4)]; C_ = [(13, 3), (14, 1), (15, 4), (13, 2), (12, 2), (10, 4)]; beat = 60/104
# 弹拨(Karplus-Strong)
def pluck(f, d=1.4, br=.55):
    n = int(d*SR); P = SR/f; p = int(P); x = np.zeros(n); x[:p] = lp(R.uniform(-1, 1, p), 5200*br+900); b = np.zeros(p+2); b[0] = 1; a = np.zeros(p+2); a[0] = 1; a[p] = -.5*.996; a[p+1] = -.5*.996; y = lfilter([1], a, x); return y*np.exp(-np.arange(n)/SR*1.7)
RF = [[5, 8, 7, 8, 5, 8], [5, 9, 8, 9, 5, 9], [4, 7, 6, 7, 4, 7], [5, 8, 7, 10, 8, 7]]
# 手鼓
def dum(): n = int(.55*SR); tt = np.arange(n)/SR; return np.sin(2*np.pi*(58*tt+26*(1-np.exp(-tt*26))/26*1.9))*np.exp(-tt*8.5)+.18*lp(R.randn(n), 900)*np.exp(-tt*42)
def tek(): n = int(.16*SR); tt = np.arange(n)/SR; return bp(R.randn(n), 900, 4200)*np.exp(-tt*46)*.8+np.sin(2*np.pi*310*tt)*np.exp(-tt*50)*.35
def big(): n = int(2.2*SR); tt = np.arange(n)/SR; return np.sin(2*np.pi*(41*tt+2.2*(1-np.exp(-tt*14))))*np.exp(-tt*2.4)+.25*lp(R.randn(n), 500)*np.exp(-tt*16)
s0 = marks[1]*.36 if marks[1] > 20 else 7.; bt = s0; i = 0; e8 = beat/3
while bt < DUR-7:
    k = sec(bt); quiet = k == len(marks)-1; lv = .55 if bt < s0+8 else .8 if k == 0 else (.95, 1., 1., .85, .7, .6)[min(k, 5)]
    for q, v in ((0, 1.), (2, .55), (3, .75), (5, .5)): add(dum() if q in (0, 3) else tek(), bt+q*e8+R.normal(0, .004), (.50 if q in (0, 3) else .13)*v*lv, .1 if q in (0, 3) else .35, .18)      # 马蹄律动
    r = RF[(i//4) % 4]
    for q in range(6):
        if R.rand() < .9: add(pluck(F(SC[r[q]]), 1.2, .45+.2*(q % 3 == 0)), bt+q*e8+R.normal(0, .005), .15*lv*(1.15 if q % 3 == 0 else .8), .45 if q % 2 else .25, .22)
    bt += 2*beat; i += 1
for k, m in enumerate(marks): add(big(), m, .62, 0, .4) if m < DUR-3 else None
seq = [A, B, C_, B]; at = s0+8*beat; j = 0
while at < DUR-14: M = seq[j % 4]; melody(at, M, .15 if j else .12, 0, -.25, beat); (melody(at, M, .06, -1, .3, beat) if j % 4 in (2, 3) else None); at += (sum(d for _, d in M)+(2 if j % 2 else 0))*beat; j += 1
melody(DUR-12, [(8, 3), (7, 2), (6, 2), (5, 9)], .16, 0, -.1, .72)
# 混响与母带
n = int(2.8*SR); ir = np.stack([R.randn(n)*np.exp(-np.arange(n)/SR*2.3) for _ in range(2)], 1); ir[:int(.012*SR)] = 0; ir = np.stack([lp(ir[:, c], 5200) for c in (0, 1)], 1); rv = np.stack([fftconvolve(WET[:, c], ir[:, c])[:N] for c in (0, 1)], 1); rv *= .9*np.sqrt((WET**2).mean())/np.sqrt((rv**2).mean()+1e-12); X = L+rv*1.25
X = np.stack([sosfilt(butter(2, 28, 'high', fs=SR, output='sos'), X[:, c]) for c in (0, 1)], 1); X /= np.percentile(np.abs(X), 99.7); X = np.tanh(X*1.05)*.86; fd = np.ones(N); fd[:int(.6*SR)] = np.linspace(0, 1, int(.6*SR)); fd[-int(3.5*SR):] = np.linspace(1, 0, int(3.5*SR))**1.4; X *= fd[:, None]
f = wave.open(out, 'wb'); f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(X, -1, 1)*32767).astype('<i2').tobytes()); f.close(); print('MUSIC', DUR, 's 峰值', round(float(np.abs(X).max()), 2), '响度rms', round(float(np.sqrt((X**2).mean())), 3))
