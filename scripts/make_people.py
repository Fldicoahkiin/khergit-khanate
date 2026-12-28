"""草原人物(比例与生活参照): 长袍+腰带+皮帽, SDF 雕刻, 顶点色=(肤,皮毛,腰带)。原创模型。"""
import numpy as np, os, math
from make_animals import cone, OUT
from skimage.measure import marching_cubes
from scipy.ndimage import map_coordinates
def build(name, prims, res=.0135, k0=.04):
    hem=None if 'sit' in name else .15
    pts=np.array([p for q in prims for p in q[:2]]); lo=pts.min(0)-.28; hi=pts.max(0)+.28; ax=[np.arange(lo[i],hi[i],res) for i in range(3)]; G=np.stack(np.meshgrid(*ax,indexing='ij'),-1); D=None; W=0; C=np.zeros(G.shape)
    ang=np.arctan2(G[...,1],G[...,0]); fold=(.0075*np.sin(ang*9+G[...,2]*2.2)+.005*np.sin(ang*16+1.3-G[...,2]*3))*np.clip((1.0-G[...,2])/.55,0,1)
    prims=sorted(prims,key=lambda q:0 if q[4].get('fold') else 1); nr=sum(1 for q in prims if q[4].get('fold'))
    for i,(a,b,ra,rb,o) in enumerate(prims):
        d=cone(G,a,b,ra,rb,o.get('sy',1.)); d=d+fold*o.get('fold',0); k=o.get('k',k0)
        if i==nr and hem is not None: D=np.maximum(D,hem+.012*np.sin(ang*3)-G[...,2])          # 袍摆平裁
        if D is None: D=d
        else: h=np.clip(.5+.5*(D-d)/k,0,1); D=D*(1-h)+d*h-k*h*(1-h)
        w=np.exp(-np.maximum(d,-.03)/.008); W=W+w; C+=w[...,None]*np.array(o.get('c',(0,0,0)),float)
    v,f,n,_=marching_cubes(D,0.,spacing=(res,)*3); c=np.stack([map_coordinates(C[...,i]/W,(v/res).T,order=1) for i in range(3)],-1); v=v+lo; v[:,2]-=v[:,2].min(); np.savez_compressed(f'{OUT}/{name}.npz',v=v.astype(np.float32),f=f[:,::-1].astype(np.int32),dark=np.clip(c,0,1).astype(np.float32)); print(name,len(v),np.ptp(v,axis=0).round(2))
SK=(1,0,0); FU=(0,1,0); SA=(0,0,1)
def man(p='stand', hat=0):
    P=[]; A=lambda a,b,ra,rb,**o:P.append((a,b,ra,rb,o)); z=0; lean=0.
    if p=='sit':
        A((0,0,.62),(0,0,.30),.155,.22,sy=1.25,fold=1); A((0,0,.26),(.10,0,.16),.26,.24,sy=1.45,k=.08)
        for s in (-1,1): A((.05,s*.22,.17),(.38,s*.26,.13),.125,.095,k=.06); A((.38,s*.26,.12),(.36,-s*.05,.09),.09,.06,k=.04,c=FU)
        z=-.70
    else:
        st=.16 if p=='walk' else .03
        A((0,0,1.36),(0,0,1.02),.150,.155,sy=1.28); A((0,0,1.02),(0,0,.55),.150,.205,sy=1.14,fold=1.2,k=.05); A((0,0,.55),(0,0,.10),.205,.285,sy=1.10,fold=2.4,k=.03)
        for s in (-1,1): A((s*st,s*.09,.32),(s*st*1.2,s*.095,.08),.07,.055,c=FU,k=.02); A((s*st*1.2,s*.095,.05),(s*st*1.2+.13,s*.11,.035),.052,.036,c=FU,k=.02)
    Z=lambda q:(q[0],q[1],q[2]+z)
    B=lambda a,b,ra,rb,**o:A(Z(a),Z(b),ra,rb,**o)
    A(Z((0,0,1.055)),Z((0,0,1.005)),.166,.166,sy=1.24,c=SA,k=.008); A(Z((.10,.10,1.0)),Z((.15,.12,.72)),.035,.022,c=SA,k=.01); B((0,0,1.40),(0,0,1.44),.13,.10,sy=1.55,k=.06)
    B((0,0,1.46),(.012,0,1.56),.062,.058,c=SK,k=.03); B((.03,0,1.585),(.032,0,1.665),.080,.090,sy=.84,c=SK,k=.02); B((.118,0,1.585),(.112,0,1.63),.017,.010,c=SK,k=.015); [B((.10,s*.036,1.637),(.103,s*.036,1.637),.013,.013,c=FU,k=.006) for s in (-1,1)]; B((.085,0,1.545),(.08,0,1.49),.045,.02,c=FU,k=.02)
    if hat==0: B((.015,0,1.715),(.01,0,1.76),.108,.10,sy=.92,c=FU,k=.012); B((.01,0,1.775),(.0,0,1.875),.088,.020,c=(0,.55,.45),k=.012); 
    elif hat==1: B((.015,0,1.72),(.0,0,1.80),.118,.09,sy=.95,c=FU,k=.02); [B((-.01,s*.092,1.70),(-.01,s*.10,1.55),.034,.026,c=FU,k=.015) for s in (-1,1)]; B((-.07,0,1.70),(-.10,0,1.50),.06,.03,c=FU,k=.02)
    else: B((.015,0,1.71),(.01,0,1.77),.104,.10,sy=.95,c=SA,k=.02); B((.02,0,1.80),(-.02,0,1.82),.10,.09,c=SA,k=.03)
    def arm(s,e,h): sh=(0,s*.185,1.37); B(sh,e,.072,.062,k=.05); B(e,h,.062,.052,k=.03); d=np.array(h)-np.array(e); d/=np.linalg.norm(d); q=tuple(np.array(h)+d*.05); B(h,q,.036,.030,c=SK,k=.012)
    H=dict(stand=(((.02,-.25,1.12),(.10,-.24,.88)),((.02,.25,1.12),(.10,.24,.88))),fold=(((.06,-.25,1.13),(.20,-.06,1.12)),((.06,.25,1.13),(.21,.05,1.07))),talk=(((.03,-.26,1.13),(.22,-.34,1.30)),((.02,.25,1.12),(.16,.18,1.0))),walk=(((.14,-.24,1.13),(.27,-.21,.96)),((-.12,.25,1.13),(-.10,.25,.90))),sit=(((.10,-.26,1.14),(.28,-.16,1.0)),((.10,.26,1.14),(.28,.14,1.0))),guard=(((.08,-.27,1.14),(.26,-.27,1.20)),((.02,.25,1.12),(.08,.22,.92))),carry=(((.06,-.24,1.18),(.08,-.17,1.50)),((.10,.24,1.14),(.20,.12,1.05))),lead=(((.10,-.26,1.14),(.32,-.24,1.08)),((.02,.25,1.12),(.08,.24,.88))))[p]
    arm(-1,*H[0]); arm(1,*H[1]); return P
JOBS=[('man_stand',man('stand',0)),('man_stand1',man('stand',2)),('man_fold',man('fold',1)),('man_talk',man('talk',0)),('man_talk1',man('talk',2)),('man_walk',man('walk',1)),('man_walk1',man('walk',0)),('man_sit',man('sit',0)),('man_guard',man('guard',1)),('man_carry',man('carry',2))]
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(4) as q: q.starmap(build,JOBS)
