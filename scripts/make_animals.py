"""用平滑并集的圆锥胶囊 SDF 雕刻草原矮马 / 双峰驼 / 肥尾羊 → marching cubes → npz。原创模型。"""
import numpy as np, os, math
from skimage.measure import marching_cubes
OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'assets/animals')
def cone(P,a,b,ra,rb,sy=1.):
    a=np.array(a,float); b=np.array(b,float); Q=P.copy(); S=np.array([1,1/sy,1]); mid=(a+b)/2*np.array([0,1,0]); Q=(P-mid)*S+mid; a=(a-mid)*S+mid; b=(b-mid)*S+mid
    ab=b-a; t=np.clip(((Q-a)@ab)/(ab@ab+1e-9),0,1); return np.linalg.norm(Q-a-t[...,None]*ab,axis=-1)-(ra+(rb-ra)*t)
def build(name,prims,res=.017,k0=.045,noise=0.):
    pts=np.array([p for q in prims for p in (q[0],q[1])]); m=max(max(q[2],q[3]) for q in prims)*.5+.17; lo=pts.min(0)-m; hi=pts.max(0)+m
    ax=[np.arange(lo[i],hi[i],res) for i in range(3)]; G=np.stack(np.meshgrid(*ax,indexing='ij'),-1); D=None; W=0; C=0
    for q in prims:
        a,b,ra,rb=q[:4]; o=q[4] if len(q)>4 else {}; d=cone(G,a,b,ra,rb,o.get('sy',1.)); k=o.get('k',k0)
        if D is None: D=d
        else: h=np.clip(.5+.5*(D-d)/k,0,1); D=D*(1-h)+d*h-k*h*(1-h)
        w=np.exp(-np.maximum(d,-.03)/.014)*(1+5*o.get('dark',0.)); W=W+w; C=C+w*o.get('dark',0.)
    if noise: s=G*9; D=D+noise*(np.sin(s[...,0]*2.1+np.sin(s[...,2]*1.7))*np.sin(s[...,1]*2.3+1)*np.sin(s[...,2]*2.0+np.sin(s[...,0])))
    v,f,n,_=marching_cubes(D,0.,spacing=(res,)*3); 
    from scipy.ndimage import map_coordinates
    dark=map_coordinates(C/W,(v/res).T,order=1); v=v+lo; v[:,2]-=v[:,2].min(); belly=np.clip(-n[:,2],0,1)*0; np.savez_compressed(f'{OUT}/{name}.npz',v=v.astype(np.float32),f=f[:,::-1].astype(np.int32),dark=dark.astype(np.float32)); print(name,len(v),len(f),'size',np.ptp(v,axis=0).round(2))
NECK={}; HEAD={}
def horse(pose='stand'):
    P=[]; A=lambda a,b,ra,rb,**o:P.append((a,b,ra,rb,o)); hd=dict(k=.03)
    A((.36,0,1.03),(-.10,0,1.00),.295,.325,sy=.84,k=.09); A((-.10,0,1.00),(-.52,0,1.09),.325,.275,sy=.86,k=.09); A((-.52,0,1.09),(-.70,0,1.10),.275,.20,sy=.9,k=.09); A((.38,0,1.24),(.02,0,1.22),.135,.12,k=.09); A((-.35,0,1.24),(-.62,0,1.20),.13,.15,k=.09); A((.46,0,1.00),(.56,0,1.08),.225,.17,k=.08)
    for s in (-1,1): A((-.55,s*.12,1.08),(-.56,s*.155,.84),.20,.145,k=.07); A((.44,s*.13,1.10),(.38,s*.15,.86),.13,.115,k=.07)
    for s in (-1,1): A((-.50,s*.20,1.00),(-.42,s*.17,.90),.07,.05,k=.09); A((.30,s*.20,1.10),(.42,s*.17,1.00),.08,.06,k=.08); A((.08,s*.23,.98),(-.25,s*.23,.98),.09,.09,k=.10)
    if pose=='graze': N=[(.44,0,1.12),(.76,0,.88),(.99,0,.60)]; H0=(1.0,0,.55); H1=(1.06,0,.36); H2=(1.12,0,.085); J0=(.96,0,.46); J1=(1.02,0,.30); ed=(-.10,0,.05); 
    elif pose=='drink': N=[(.44,0,1.14),(.80,0,1.05),(1.08,0,.90)]; H0=(1.10,0,.87); H1=(1.20,0,.74); H2=(1.32,0,.50); J0=(1.08,0,.76); J1=(1.16,0,.62); ed=(-.07,0,.08)
    elif pose=='look': N=[(.42,0,1.18),(.68,.10,1.48),(.80,.24,1.68)]; H0=(.82,.27,1.70); H1=(.90,.42,1.56); H2=(1.01,.62,1.34); J0=(.84,.31,1.58); J1=(.90,.43,1.47); ed=(-.03,-.02,.13)
    else: N=[(.42,0,1.17),(.71,0,1.47),(.87,0,1.67)]; H0=(.90,0,1.69); H1=(1.03,0,1.55); H2=(1.22,0,1.31); J0=(.93,0,1.57); J1=(1.03,0,1.46); ed=(-.035,0,.13)
    A(N[0],N[1],.215,.138,sy=.72,k=.09); A(N[1],N[2],.138,.105,sy=.74,k=.06); A(H0,H1,.10,.088,sy=.85,**hd); A(H1,H2,.088,.056,sy=.85,**hd); A(H2,tuple(np.array(H2)+(np.array(H2)-np.array(H1))*.10),.060,.050,sy=.95,dark=.8,**hd); A(J0,J1,.092,.062,sy=.7,**hd)
    hv=np.array(H2)-np.array(H0); hv/=np.linalg.norm(hv); lat=np.cross(hv,(0,0,1.)); lat=lat/np.linalg.norm(lat) if np.linalg.norm(lat)>.05 else np.array([0,1.,0])
    for s in (-1,1): b=np.array(H0)+lat*s*.055+np.array(ed)*.55; A(tuple(b),tuple(b+np.array(ed)*.8+lat*s*.012),.030,.007,k=.015,dark=.45)
    wk=pose=='walk'; off={(1,1):(.16,.02),(1,-1):(-.14,.0),(-1,1):(-.13,0),(-1,-1):(.15,.02)} if wk else {(1,1):(.03,0),(1,-1):(-.03,0),(-1,1):(-.05,0),(-1,-1):(.04,0)}
    for s in (-1,1):
        o,l=off[(1,s)]; y=s*.135; k=.38+o*.45; f=.385+o; A((.40,y,.92),(.37+o*.1,y,.74),.115,.082,k=.05); A((.37+o*.1,y,.74),(k,y,.47),.082,.052,k=.03); A((k,y,.49),(k+.004,y,.44),.056,.050,k=.02,dark=.6); A((k,y,.45),(f,y,.15),.042,.033,k=.02,dark=.9); A((f,y,.16),(f+.01,y,.12),.043,.041,k=.02,dark=1); A((f+.01,y,.12),(f+.045,y,.045),.036,.046,k=.02,dark=1); A((f+.045,y,.05),(f+.055,y,.02),.050,.060,k=.012,dark=1)
        o,l=off[(-1,s)]; y=s*.14; h=-.73+o*.6; f=-.70+o; A((-.55,y,.88),(-.53+o*.2,y,.74),.15,.115,k=.06); A((-.53+o*.2,y,.76),(h,y,.52),.112,.055,k=.04); A((h-.025,y,.545),(h,y,.48),.045,.05,k=.02,dark=.5); A((h,y,.50),(f,y,.16),.045,.036,k=.02,dark=.9); A((f,y,.17),(f+.01,y,.13),.045,.043,k=.02,dark=1); A((f+.01,y,.13),(f+.045,y,.045),.038,.047,k=.02,dark=1); A((f+.045,y,.05),(f+.055,y,.02),.050,.060,k=.012,dark=1)
    hr=dict(k=.02,dark=1.); A((-.80,0,1.22),(-.93,0,1.02),.045,.062,**hr); A((-.93,0,1.02),(-.95,.01,.62),.062,.068,**hr); A((-.95,.01,.62),(-.91,.03,.36),.068,.012,**hr); A((-.93,-.03,1.0),(-.97,-.04,.50),.04,.015,**hr)
    n0,n1,n2=map(np.array,N); 
    H0a=np.array(H0); NECK[pose]=[tuple(map(float,q)) for q in N]; HEAD[pose]=[tuple(map(float,H0)),tuple(map(float,H1)),tuple(map(float,H2)),tuple(map(float,lat)),tuple(map(float,ed))]
    return P
JOBS=[('horse_'+p,horse(p)) for p in ('stand','graze','look','walk','drink')]
def camel(sit=False):
    P=[]; z=-.86 if sit else 0; A=lambda a,b,ra,rb,**o:P.append(((a[0],a[1],a[2]+z),(b[0],b[1],b[2]+z),ra,rb,o)); B=lambda a,b,ra,rb,**o:P.append((a,b,ra,rb,o))
    A((.50,0,1.38),(-.15,0,1.32),.36,.40,sy=.82,k=.1); A((-.15,0,1.32),(-.78,0,1.42),.40,.29,sy=.85,k=.1); A((.34,0,1.66),(.30,0,1.98),.25,.13,sy=.72,k=.1,dark=.25); A((-.42,0,1.68),(-.46,0,1.99),.26,.13,sy=.72,k=.1,dark=.25); A((.30,0,1.98),(.27,0,2.10),.135,.07,k=.05,dark=.8); A((-.46,0,1.99),(-.50,0,2.11),.135,.07,k=.05,dark=.8)
    A((.62,0,1.34),(.98,0,1.18),.26,.17,sy=.8,k=.09,dark=.25); A((.98,0,1.18),(1.28,0,1.42),.17,.13,sy=.85,k=.08,dark=.45); A((1.28,0,1.42),(1.36,0,1.86),.13,.10,sy=.9,k=.06); A((1.34,0,1.88),(1.52,0,1.92),.125,.095,k=.04); A((1.52,0,1.91),(1.76,0,1.80),.095,.07,sy=.9,k=.03); A((1.30,0,1.98),(1.24,0,2.04),.08,.05,k=.03,dark=.8)
    for i in range(6): t=i/5; A((.95+.28*t,0,1.05+.18*t),(.96+.28*t,0,.86+.2*t),.07,.02,k=.05,dark=.7)
    for s in (-1,1): A((1.36,s*.08,1.98),(1.33,s*.11,2.05),.025,.012,k=.015,dark=.5)
    for s in (-1,1):
        if sit: B((.50,s*.20,.45),(.80,s*.22,.16),.14,.10,k=.07); B((.80,s*.22,.13),(.30,s*.22,.09),.085,.06,k=.04); B((-.62,s*.20,.50),(-.25,s*.30,.22),.21,.12,k=.08); B((-.25,s*.31,.14),(-.80,s*.30,.09),.09,.06,k=.04); B((-.8,s*.3,.08),(-.62,s*.3,.05),.06,.07,k=.03)
        else:
            A((.50,s*.17,1.20),(.48,s*.17,.95),.17,.12,k=.07); A((.48,s*.17,.95),(.52,s*.17,.62),.12,.075,k=.04,dark=.35); A((.52,s*.17,.64),(.52,s*.17,.57),.085,.075,k=.02); A((.52,s*.17,.58),(.52,s*.17,.12),.055,.045,k=.02); A((.53,s*.17,.08),(.62,s*.17,.05),.065,.075,k=.03)
            A((-.68,s*.17,1.28),(-.62,s*.18,.98),.23,.13,k=.08); A((-.62,s*.18,.98),(-.82,s*.17,.66),.12,.068,k=.05); A((-.82,s*.17,.66),(-.76,s*.17,.12),.058,.046,k=.02); A((-.75,s*.17,.08),(-.66,s*.17,.05),.065,.075,k=.03)
    A((-1.02,0,1.48),(-1.12,0,1.05),.04,.03,k=.03,dark=.4); A((-1.12,0,1.05),(-1.12,0,.95),.05,.03,k=.02,dark=.9); return P
JOBS+=[('camel_stand',camel(),.024,.06,.006),('camel_sit',camel(True),.024,.06,.006)]
def sheep(gz=True):
    P=[]; A=lambda a,b,ra,rb,**o:P.append((a,b,ra,rb,o)); A((.25,0,.55),(-.28,0,.55),.215,.235,sy=.86,k=.07); A((-.42,0,.52),(-.48,0,.42),.13,.11,k=.05); h=(.42,0,.62)
    n=(.52,0,.42) if gz else (.52,0,.80); A(h,n,.13,.085,k=.05); e=(.62,0,.22) if gz else (.70,0,.76); A(n,e,.075,.042,k=.02,dark=1.)
    for s in (-1,1): A((n[0],s*.05,n[2]+.03),(n[0]-.03,s*.14,n[2]+.01),.022,.014,k=.015,dark=1.); [A((x,s*.11,.36),(x+.01,s*.11,.04),.042,.026,k=.02,dark=.9) for x in (.22,-.28)]; [A((x+.01,s*.11,.04),(x+.03,s*.11,.02),.03,.032,k=.01,dark=1.) for x in (.22,-.28)]
    return P
JOBS+=[('sheep_graze',sheep(),.016,.05,.014),('sheep_stand',sheep(False),.016,.05,.014)]
import json; json.dump(dict(neck=NECK,head=HEAD),open(OUT+'/horse_rig.json','w'))
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(3) as p: p.starmap(build,JOBS)
