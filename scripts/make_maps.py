"""由 plan/<city>.json 绘制带中文标注的城市平面图 → docs/map_<city>.png"""
import json, os, sys, math, subprocess
from PIL import Image, ImageDraw, ImageFont
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FP = os.environ.get('CJK_FONT') or subprocess.run(['fc-match', '-f', '%{file}', ':lang=zh-cn'], capture_output=True, text=True).stdout
DC = dict(common=((205, 178, 140), '民居'), rich=((214, 165, 104), '富商'), noble=((190, 112, 84), '贵族'), shop=((226, 196, 92), '商铺'), work=((143, 126, 116), '工匠'), soldier=((143, 148, 172), '军户'))
OC = dict(plaza=(236, 222, 190), maidan=(228, 205, 178), horse=(214, 190, 150), train=(214, 190, 150), hauz=(150, 190, 196), gers=(206, 200, 160))
def draw(city):
    J = json.load(open(f'{ROOT}/plan/{city}.json')); W = np.array(J['wall'])[:, :2]; c = (W.min(0)+W.max(0))/2; ext = (W.max(0)-W.min(0))/2+22; S = 6.0; w, h = int(ext[0]*2*S), int(ext[1]*2*S); im = Image.new('RGB', (w, h), (176, 170, 122)); d = ImageDraw.Draw(im); X = lambda p: ((p[0]-c[0]+ext[0])*S, (ext[1]-p[1]+c[1])*S); f = lambda s: ImageFont.truetype(FP, s)
    d.polygon([X(p) for p in W], fill=(198, 178, 142))
    for s in J['streets']: d.line([X(p) for p in s['pts']], fill=(238, 225, 196) if s['surf'] == 'stone' else (222, 203, 168), width=int(s['w']*S), joint='curve')
    for o in J['opens']: d.polygon([X(p) for p in o['poly']], fill=OC[o['kind']])
    if J['citadel']: d.polygon([X(p) for p in J['citadel']['poly']], fill=(222, 190, 160)); d.line([X(p) for p in J['citadel']['poly']+J['citadel']['poly'][:1]], fill=(110, 66, 40), width=int(3.4*S), joint='curve')
    for hs in J['houses']:
        for r in hs['rooms']: k = .80+.035*r['h']; d.polygon([X(p) for p in r['ring']], fill=tuple(int(min(255, a*k)) for a in DC[hs['kind']][0]), outline=(98, 74, 52))
    for s in J['specials']: d.polygon([X(p) for p in s['poly']], fill=(158, 58, 44), outline=(70, 18, 10))
    d.line([X(p) for p in W], fill=(92, 60, 38), width=int(4.6*S), joint='curve')
    for t in J['towers']: x, y = X((t['x'], t['y'])); r = 22 if t['kind'] == 'square' else 14; (d.rectangle if t['kind'] == 'square' else d.ellipse)((x-r, y-r, x+r, y+r), fill=(70, 40, 26))
    for g in J['gates']: x, y = X((g['x'], g['y'])); d.ellipse((x-24, y-24, x+24, y+24), fill=(126, 96, 156), outline=(250, 245, 230), width=4)
    rt = f'{ROOT}/plan/{city}_route.json'
    if os.path.exists(rt): P = json.load(open(rt)); [d.line([X(P[i]), X(P[min(i+7, len(P)-1)])], fill=(24, 92, 140), width=7) for i in range(0, len(P)-1, 14)]
    used = []
    def label(p, s, sz, col=(40, 24, 16), bg=(250, 244, 228)):
        x, y = X(p); b = d.textbbox((0, 0), s, font=f(sz)); tw, th = b[2]-b[0], b[3]-b[1]
        for dy in (0, -th-14, th+14, -2*th-28, 2*th+28, -3*th-42, 3*th+42):
            q = (x-tw/2-8, y+dy-th/2-6, x+tw/2+8, y+dy+th/2+8)
            if not any(q[0] < u[2] and u[0] < q[2] and q[1] < u[3] and u[1] < q[3] for u in used): break
        used.append(q); d.rounded_rectangle(q, 7, fill=bg, outline=(120, 90, 60)); d.text((x-tw/2-b[0], y+dy-th/2-b[1]), s, font=f(sz), fill=col)
    for g in J['gates']: label((g['x']-(c[0]-g['x'])*-.09, g['y']-(c[1]-g['y'])*-.09-3), g['name'], 32, (255, 255, 255), (110, 82, 140))
    for o in J['opens']: q = np.array(o['poly']).mean(0); label(q, o['name'], 32 if o['kind'] == 'plaza' else 26)
    for s in J['specials']:
        if not s.get('outside'): label(s['at'], s['name'].split('(')[0], 24, (255, 246, 230), (128, 42, 32))
    big = Image.new('RGB', (w, h+190), (246, 240, 224)); big.paste(im, (0, 0)); d = ImageDraw.Draw(big); d.text((36, h+24), f"{J['cn']} {J['name']}", font=f(64), fill=(60, 34, 22)); x = 36; y = h+122
    for col, nm in list(DC.values())+[((158, 58, 44), '地标'), ((126, 96, 156), '城门'), ((70, 40, 26), '塔楼'), ((24, 92, 140), '漫游路线')]: d.rectangle((x, y+4, x+34, y+38), fill=col, outline=(80, 60, 40)); d.text((x+44, y), nm, font=f(30), fill=(60, 40, 28)); x += 44+d.textlength(nm, font=f(30))+34
    m = int(100*S); d.line((w-m-50, h+70, w-50, h+70), fill=(60, 40, 28), width=6); d.text((w-m-50, h+84), '100 m', font=f(30), fill=(60, 40, 28)); big.resize((big.width*3//4, big.height*3//4), Image.LANCZOS).save(f'{ROOT}/docs/map_{city}.png'); print(city, big.size)
for c in (sys.argv[1:] or ['tulga', 'narra', 'halmar', 'ichamur']): draw(c)
