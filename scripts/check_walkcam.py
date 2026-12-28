"""检查漫游相机, 用真实网格, 不用包围盒近似:
一、穿过: 镜头路径有没有穿过墙、毡帐、门、树干、立柱、人;
二、过近: 离实体小于 NEAR 会被近裁剪面切开, 画面出现大黑块;
三、朝向跳变: 四元数换号会让某一帧朝向错乱;
四、脚下: 视线到脚下的落差应在 1.25~2.15 m, 否则是踩在货摊、井台上或悬空。
blender -b <City>.blend -P check_walkcam.py"""
import bpy, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from walk_geom import Geom
t0 = time.time(); sc = bpy.context.scene; act = bpy.data.objects['CAM_00_漫游'].animation_data.action; G = Geom(sc)
SOFT = ('kilim', 'banner', 'carpet')                                    # 布幔, 掠过不算穿模
NEAR = .22                                                             # 近裁剪面 .08 m, 24 mm 镜头四角约 .1 m, 再留余量
F = np.arange(sc.frame_start, sc.frame_end+1)
curve = lambda path, n: np.array([[c.evaluate(f) for c in [act.fcurves.find(path, index=i) for i in range(n)]] for f in F])
P, R = curve('location', 3), curve('rotation_quaternion', 4)

def merge(rows, gap):
    g = []                                                             # 同一物体的连续帧并成一处: [首帧, 名称, 末帧, 最小距离, 位置]
    for f, nm, r, l in rows:
        e = next((e for e in g if e[1] == nm and f-e[2] <= gap), None)
        if e: e[2] = f; e[3] = min(e[3], r)
        else: g.append([f, nm, f, r, l])
    return g
at = lambda p: [round(float(v), 1) for v in p]
hits, near, foot = [], [], []
for k, f in enumerate(F.tolist()):
    if k and np.abs(P[k]-P[k-1]).max() > 1e-4:
        hits += [(f, G.name(i), 0, at(P[k])) for i in G.near_ids(P[k-1], P[k]) if not G.name(i).startswith(SOFT) and G.crosses(i, P[k-1], P[k])]
    for i in G.near_ids(P[k], P[k], NEAR):
        r = G.closest(i, P[k])[1]
        if r < NEAR: near.append((f, G.name(i), round(r, 2), at(P[k])))
    if k % 3 == 0 and not 1.25 < (g := G.ground(P[k]))[0] < 2.15: foot.append((f, g[1], round(g[0], 2), at(P[k])))
hits, near, foot = merge(hits, 60), merge(near, 12), merge(foot, 12)
R /= np.linalg.norm(R, axis=1)[:, None]; ang = np.degrees(2*np.arccos(np.clip(np.abs((R[1:]*R[:-1]).sum(1)), 0, 1)))
jump = [(int(F[i+1]), round(float(ang[i]))) for i in np.where(ang > 12)[0]]
print('CAMCHECK', os.path.basename(bpy.data.filepath), '帧数', len(F), '穿过', len(hits), hits, '过近', len(near), near, '朝向跳变', len(jump), jump, '脚下', len(foot), foot, round(time.time()-t0, 1), 's', flush=True)
