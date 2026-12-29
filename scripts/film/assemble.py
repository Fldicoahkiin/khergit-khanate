"""合成成片: 片段 + 字幕 + 拆解转场 + 配乐。 python3 assemble.py 片段目录 字幕目录 输出.mp4 宽 高 [crf]"""
import sys, os, subprocess, json, math, wave
import numpy as np
from PIL import Image
CL, TT, OUT, W, H = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]); CRF = sys.argv[6] if len(sys.argv) > 6 else '17'; FPS = 24; HERE = os.path.dirname(os.path.abspath(__file__))
# (片段, [(字幕, 起, 止)], 开头, 结尾)  开头/结尾: cut 硬切 | dip 黑场渐变 | mix 与下一段叠化(12 帧)
E = [('T01', [('title', .6, 4.4), ('by', 4.7, 7.1)], 'dip', 'cut'), ('T02', [('city_tulga', .3, 3.9)], 'cut', 'cut'), ('T03', [('cap_T03', .4, 3.6)], 'cut', 'cut'), ('T04', [('cap_T04', .4, 3.4)], 'cut', 'cut'), ('T10', [('cap_T10', .4, 3.2)], 'cut', 'cut'), ('T05', [('cap_T05', .3, 3.2)], 'cut', 'cut'), ('T06', [('cap_T06', .4, 3.6)], 'cut', 'cut'), ('T07', [('cap_T07', .4, 3.6)], 'cut', 'cut'), ('T09', [('cap_T09', .3, 2.8)], 'cut', 'cut'), ('T08', [('cap_T08', .4, 3.5)], 'cut', 'dip'),
 ('N01', [('city_narra', .6, 4.6)], 'dip', 'cut'), ('N02', [('cap_N02', .3, 3.)], 'cut', 'cut'), ('N03', [('cap_N03', .3, 3.4)], 'cut', 'cut'), ('N04', [('cap_N04', .3, 2.9)], 'cut', 'cut'), ('N06', [('cap_N06', .4, 3.4)], 'cut', 'cut'), ('N05', [('cap_N05', .3, 2.9)], 'cut', 'dip'),
 ('H01', [('city_halmar', .6, 4.4)], 'dip', 'cut'), ('H02', [('cap_H02', .3, 3.4)], 'cut', 'cut'), ('H03', [('cap_H03', .3, 3.1)], 'cut', 'cut'), ('H05', [('cap_H05', .3, 2.9)], 'cut', 'dip'),
 ('I01', [('city_ichamur', .6, 4.3)], 'dip', 'cut'), ('I03', [('cap_I03', .3, 3.1)], 'cut', 'cut'), ('I02', [('cap_I02', .3, 3.4)], 'cut', 'cut'), ('I05', [('cap_I05', .3, 2.9)], 'cut', 'cut'), ('I04', [('cap_I04', .3, 3.1)], 'cut', 'dip'),
 ('BREAK', [('step_wire', .3, 1.7), ('step_clay', 2.0, 3.4), ('step_final', 3.8, 5.6)], 'dip', 'cut'), ('Z01', [('step_kit', .5, 3.6)], 'cut', 'dip'), ('STATS', [('stats', .3, 5.2)], 'dip', 'cut'), ('MAKING', [('making', .1, 6.0)], 'cut', 'dip'), ('END', [], 'dip', 'dip')]
def reader(p):
    q = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-vf', f'scale={W}:{H}:flags=lanczos:in_color_matrix=bt709', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, bufsize=W*H*3)
    while True:
        b = q.stdout.read(W*H*3)
        if len(b) < W*H*3: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
c_ = {}
def ov(n):
    if n not in c_: im = Image.open(f'{TT}/{n}.png'); im = im.resize((W, H), Image.LANCZOS) if im.size != (W, H) else im; a = np.asarray(im); ys, xs = np.nonzero(a[..., 3]); y0, y1, x0, x1 = ys.min(), ys.max()+1, xs.min(), xs.max()+1; b = a[y0:y1, x0:x1].astype(np.uint16); c_.clear(); c_[n] = (b[..., :3], b[..., 3:], y0, y1, x0, x1)
    return c_[n]
sm = lambda x: (lambda t: t*t*(3-2*t))(min(1, max(0, x)))
def brk():      # 线框 → 素模 → 成品: 同一镜头三遍, 斜线扫过
    X = np.arange(W)[None, :]+np.arange(H)[:, None]*.22; span = W+H*.22
    for i, (a, b, c) in enumerate(zip(reader(f'{CL}/H04_wire.mp4'), reader(f'{CL}/H04_clay.mp4'), reader(f'{CL}/H04.mp4'))):
        t = i/FPS; p1 = sm((t-1.55)/.95)*(span+40)-20; p2 = sm((t-3.30)/.95)*(span+40)-20; o = a.copy(); m = X < p1; o[m] = b[m]; m = X < p2; o[m] = c[m]
        for p in (p1, p2):
            if -10 < p < span+10: o[np.abs(X-p) < 3*W/3840+.6] = (255, 226, 160)
        yield o
def frames(k):
    if k == 'BREAK': yield from brk()
    elif k in ('STATS', 'MAKING'):
        z = np.asarray(Image.open(f'{TT}/stats_bg.jpg').resize((W, H), Image.LANCZOS)) if os.path.exists(f'{TT}/stats_bg.jpg') else np.zeros((H, W, 3), np.uint8)
        for i in range(dur(k)): yield z
    elif k == 'END':
        z = np.asarray(Image.open(f'{TT}/end.png').convert('RGB').resize((W, H), Image.LANCZOS))
        for i in range(round(6.*FPS)): yield z
    else: yield from reader(f'{CL}/{k}.mp4')
def dur(k): return round(5.6*FPS) if k == 'STATS' else round(6.4*FPS) if k == 'MAKING' else 6*FPS if k == 'END' else int(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', f"{CL}/{'H04' if k == 'BREAK' else k}.mp4"], capture_output=True, text=True).stdout.strip().split(',')[0])
E = [e for e in E if e[0] in ('STATS', 'MAKING', 'END') or os.path.exists(f"{CL}/{'H04_wire' if e[0] == 'BREAK' else e[0]}.mp4")]; D = [dur(e[0]) for e in E]; S = np.r_[0, np.cumsum(D)]/FPS; tot = float(S[-1]); at = {e[0]: float(S[i]) for i, e in enumerate(E)}; mk = [at.get(k) for k in ('T01', 'N01', 'H01', 'I01', 'BREAK', 'STATS')]; mk = [round(m, 2) for m in mk if m is not None]; print('TIMELINE', round(tot, 1), 's', mk, flush=True)
wav = OUT+'.wav'; subprocess.run([sys.executable, HERE+'/music.py', wav, str(round(tot, 3)), ','.join(map(str, mk))], check=True)
enc = ['-c:v', 'libx265', '-x265-params', 'log-level=error', '-preset', 'medium', '-crf', CRF, '-pix_fmt', 'yuv420p10le', '-tag:v', 'hvc1'] if H > 1200 else ['-c:v', 'libx264', '-preset', 'slow', '-crf', CRF, '-pix_fmt', 'yuv420p']
P = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-vf', 'scale=out_color_matrix=bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', *enc, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', '48000', '-c:a', 'aac', '-b:a', '320k', '-shortest', '-movflags', '+faststart', '-map_metadata', '-1', OUT], stdin=subprocess.PIPE)
for (k, O, a, b), n in zip(E, D):
    got = 0
    for i, f in enumerate(frames(k)):
        if i >= n: break
        t = i/FPS; o = f
        for nm, t0, t1 in O:
            g = min(sm((t-t0)/.55), sm((t1-t)/.45))
            if g > .004: c, al, y0, y1, x0, x1 = ov(nm); o = o.copy() if o is f else o; q = (al*int(g*256)) >> 8; R = o[y0:y1, x0:x1]; o[y0:y1, x0:x1] = ((R*(255-q)+c*q+127)//255).astype(np.uint8)
        g = min(sm((i+1)/(FPS*.7)) if a == 'dip' else 1, sm((n-i)/(FPS*.6)) if b == 'dip' else 1)
        if g < .999: o = (o*np.float32(g)).astype(np.uint8)
        P.stdin.write(o.tobytes()); got += 1
    print('SEG', k, got, '/', n, flush=True)
P.stdin.close(); P.wait(); os.remove(wav); print('FILM', OUT, round(os.path.getsize(OUT)/1e6), 'MB')
