"""Exterior model: towers, podium, arrival court. blender -b --factory-startup -P tower.py -- <outdir>
Axes here: x east, y north, z up. The arrival court is on the south side (negative y)."""
import bpy,sys,os,math,json,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from kit import *
out=sys.argv[-1]; bpy.ops.wm.read_factory_settings(use_empty=True)
rng=np.random.default_rng(4)
TX=15.5; Z0=10.0; NB,NA=20,17; ZF=lambda k:Z0+(k-1)*FLOOR_H
J=dict(towers=dict(B=dict(x=TX,n=NB),A=dict(x=-TX,n=NA)),z0=Z0,floorH=FLOOR_H,shrubs=[],trees=[],bushes=[],bollards=[],cars=[],hedges=[])
m=MB(); g=resample(rrect(HX,HY,RC,24),.6)

def balcony(phi,amp=.32,base=1.75):
    a=np.arctan2(g[:,1]/HY,g[:,0]/HX); o=base+amp*np.sin(3*a+phi)+.12*np.sin(5*a+phi*2)
    w=np.clip((-g[:,0]-9.8)/2.0,0,1)*np.clip((6.8-np.abs(g[:,1]))/2.2,0,1); w=w*w*(3-2*w)      # tuck in beside the lift core
    return o*(1-w)+.35*w
def ring(key,oi,zi,oo,zo,up=True,smooth=False):
    a,b=offset(g,oi),offset(g,oo); n=len(g); V=np.vstack([np.c_[a,np.broadcast_to(zi,n)],np.c_[b,np.broadcast_to(zo,n)]])
    F=[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]; m.add(key,V,F if up else [f[::-1] for f in F],None,smooth)
def band(key,o,z0,z1,smooth=True):
    P=offset(g,o); m.sweep(key,P,[(0,z0),(0,z1)],True,False,smooth)
# ---------------------------------------------------------------- typical floors
for v in range(3):
    k=f'mod{v}__'; o=balcony(v*2.1+.4)
    ring(k+'slab_top',-.15,-.03,o-.10,-.03)
    ring(k+'soffit',-.5,-.44,o-.30,-.44,False)
    # soft-edged fascia
    pro=[(-.30,-.44),(-.05,-.46),(.0,-.40),(.02,-.15),(.0,.08),(-.05,.13),(-.16,.13),(-.17,-.03)]
    P=offset(g,o); m.sweep(k+'fascia',P,pro,True,False,True)
    m.sweep(k+'led',offset(g,o-.33),[(-.03,-.452),(.03,-.452)],True,False,False)
    m.sweep(k+'rail_glass',offset(g,o-.12),[(0,.10),(0,1.10)],True,False,False)
    m.sweep(k+'metal_dark',offset(g,o-.12),[(-.025,1.09),(.025,1.09),(.025,1.13),(-.025,1.13)],True,True,False)
    # glass line: one flat pane per bay
    B=resample(rrect(HX,HY,RC,24),1.5); nb=len(B); V=[];UV=[];F=[]
    for i in range(nb):
        p,q=B[i],B[(i+1)%nb]; b=len(V); V+=[(p[0],p[1],0),(q[0],q[1],0),(q[0],q[1],3.36),(p[0],p[1],3.36)]; UV+=[(i,0),(i+1,0),(i+1,1),(i,1)]; F.append((b,b+1,b+2,b+3))
        d=(q-B[i-1]); a=math.degrees(math.atan2(d[1],d[0]))
        with m.at(p[0],p[1],0,a): m.box(k+'metal_bronze',-.035,-.10,0,.035,.06,3.36,skip='tb')
    m.add(k+'facade',V,F,UV)
    m.sweep(k+'metal_bronze',B,[(-.05,3.30),(.05,3.30),(.05,3.40),(-.05,3.40)],True,True,False); m.sweep(k+'metal_bronze',B,[(-.05,0),(.05,0),(.05,.07),(-.05,.07)],True,True,False)
    # balcony planters and loungers
    sh=[]
    n=len(g); r=np.random.default_rng(20+v)
    for i in r.choice([i for i in range(n) if o[i]>1.5],7,replace=False):
        c=offset(g,o-.48)[i]; nn=normals2(g)[i]; a=math.degrees(math.atan2(nn[1],nn[0]))+90; L=r.uniform(.7,1.25)
        with m.at(c[0],c[1],-.03,a): m.box(k+'planter',-L,-.2,0,L,.2,.48)
        for t in np.arange(-L+.25,L,.42): sh.append([round(c[0]+math.cos(math.radians(a))*t,2),round(c[1]+math.sin(math.radians(a))*t,2),.45,round(r.uniform(.55,1.0),2)])
    for i in r.choice([i for i in range(n) if o[i]>1.6],3,replace=False):
        c=offset(g,o-1.0)[i]; nn=normals2(g)[i]; a=math.degrees(math.atan2(nn[1],nn[0]))+90
        with m.at(c[0],c[1],-.03,a):
            m.box(k+'cushion',-.9,-.3,.25,.55,.3,.38,.03);
            with m.at(.75,0,.52): m.push(Matrix.Rotation(math.radians(-50),4,'Y')); m.rbox(k+'cushion',.62,.6,.1,.03,2); m.stack.pop()
            m.box(k+'metal_dark',-.9,-.28,.12,1.0,.28,.24)
    J['shrubs'].append(sh)
# ---------------------------------------------------------------- lift core between the towers
s='static__'; ZA,ZB=ZF(NA+1),ZF(NB+1); cz=ZA+4.2
c='coreseg__'      # one storey, repeated so the core can be cut at the opened floor
m.box(c+'core',-2.55,.2,0,2.55,6.6,FLOOR_H)
for x in np.arange(-2.5,2.51,.5):
    for y,sg in((.2,-1),(6.6,1)): m.box(c+'core_fin',x-.05,y,0,x+.05,y+sg*.28,FLOOR_H,skip='tb')
m.box(s+'core',-2.55,.2,9,2.55,6.6,Z0)
# extra upper part of the core that serves tower B only
m.box('topB__core',.4,.2,ZF(NA+2),3.6,6.2,ZB+2.6,skip='b')
for y in np.arange(.3,6.2,.5): m.box('topB__core_fin',.4,y-.05,ZF(NA+2),.14,y+.05,ZB+2.8)
# ---------------------------------------------------------------- tower B crown
s='topB__'
with m.at(TX,0,ZB):
    o=balcony(1.2,.1,1.5); ring(s+'paving',-12,0,o-.1,0) if False else m.poly(s+'paving',offset(g,o-.1),0); ring(s+'soffit',-.5,-.44,o-.3,-.44,False)
    m.sweep(s+'fascia',offset(g,o),[(-.30,-.44),(-.05,-.46),(0,-.40),(.02,-.1),(0,.3),(-.05,.35),(-.16,.35),(-.17,0)],True,False,True); m.sweep(s+'led',offset(g,o-.33),[(-.03,-.452),(.03,-.452)],True,False,False)
    C=resample(offset(rrect(HX,HY,RC,24),.7),.62); N=normals2(C)
    for p,nn in zip(C,N):
        with m.at(p[0],p[1],0,math.degrees(math.atan2(nn[1],nn[0]))): m.box(s+'crown',-.16,-.035,.1,.16,.035,5.3)
    for z in(.35,5.1): m.sweep(s+'crown',C,[(-.22,z),(.22,z),(.22,z+.22),(-.22,z+.22)],True,True,False)
    m.sweep(s+'led',C,[(-.27,5.06),(-.23,5.06)],True,False,False)
    m.prism(s+'core',rrect(8,5.6,3.5,8),0,3.3,bot=False,topkey=s+'roof'); m.box(s+'roof',-5,-3,3.3,-1,2,4.4); m.box(s+'roof',1.5,-2,3.3,5,3,4.0)
# ---------------------------------------------------------------- tower A roof garden
s='topA__'
with m.at(-TX,0,ZA):
    o=balcony(2.0,.15,1.6); fl=g*np.array([-1,1]);
    P=offset(g,o-.1); m.poly(s+'deck',P,0); ring(s+'soffit',-.5,-.44,o-.3,-.44,False)
    m.sweep(s+'fascia',offset(g,o),[(-.30,-.44),(-.05,-.46),(0,-.40),(.02,-.1),(0,.3),(-.05,.35),(-.16,.35),(-.17,0)],True,False,True); m.sweep(s+'led',offset(g,o-.33),[(-.03,-.452),(.03,-.452)],True,False,False)
    m.sweep(s+'rail_glass',offset(g,o-.12),[(0,.3),(0,1.3)],True,False,False); m.sweep(s+'metal_dark',offset(g,o-.12),[(-.025,1.29),(.025,1.29),(.025,1.33),(-.025,1.33)],True,True,False)
    # plunge pool
    PO=rrect(4.6,1.9,.5,5)+np.array([-3.4,-4.6]); PI=rrect(4.2,1.5,.35,5)+np.array([-3.4,-4.6]); m.prism(s+'stone_trim',PO,0,.5,top=False,bot=False); m.poly(s+'stone_trim',PO,.5,True,[PI[::-1]]); m.sweep(s+'pool_tile',PI[::-1],[(0,.5),(0,.05)],True,False,False); m.poly(s+'pool_tile',PI,.06)
    J['roofPool']=dict(c=[-TX-3.4,-4.6],z=round(ZA+.4,2),hx=4.2,hy=1.5)
    for i in range(4):
        with m.at(-7.2+i*2.2,-1.6,0,90): m.box(s+'cushion',-1.0,-.33,.28,.5,.33,.42,.04); m.box(s+'metal_dark',-1.0,-.3,.12,.95,.3,.27); m.at(.72,0,.55); m.push(Matrix.Rotation(math.radians(-48),4,'Y')); m.rbox(s+'cushion',.62,.66,.12,.04,2); m.stack.pop(); m.stack.pop()
    for x in(1.8,6.6):
        for y in(2.2,6.2): m.box(s+'timber',x-.09,y-.09,0,x+.09,y+.09,2.7)
    for y in(2.2,6.2): m.box(s+'timber',1.5,y-.06,2.7,6.9,y+.06,2.92)
    for x in np.arange(1.7,6.8,.32): m.box(s+'timber',x-.03,1.7,2.92,x+.03,6.7,3.08)
    m.rbox;
    with m.at(4.2,4.9,.36): m.rbox(s+'cushion',3.6,.9,.45,.12,3,.02,6)
    with m.at(4.2,3.4,.2): m.rbox(s+'stone_trim',1.5,.8,.35,.05,3)
    for x,y,r,k,sc in((-7.8,5.2,.95,1,.62),(-2.2,6.4,.95,2,.6),(8.2,-3.6,.95,1,.6),(5.0,-6.4,.8,1,.5)):
        with m.at(x,y,0): m.lathe(s+'planter',[(r*.8,0),(r,.75),(r-.08,.75),(r-.1,.6),(0,.6)],28)
        J['trees'].append([-TX+x,y,round(ZA+.6,2),k,sc])
    for x in np.arange(-6,7,.9): J['bushes'].append([-TX+x,8.9,round(ZA+.3,2),1.0])
    m.box(s+'planter',-6.6,8.5,0,7.0,9.4,.5)
s='static__'
# ---------------------------------------------------------------- podium
PZ=9.5; pod=resample(rrect(47,21.5,9,24)+np.array([1.5,2.0]),.55); inset=lambda d:offset(pod,-d)
m.poly(s+'paving',inset(.4),PZ); m.sweep(s+'bronze',pod,[(-.45,PZ-.75),(.12,PZ-.75),(.12,PZ+.32),(-.45,PZ+.32)],True,True,False)
m.sweep(s+'rail_glass',inset(.6),[(0,PZ+.1),(0,PZ+1.25)],True,False,False); m.sweep(s+'metal_dark',inset(.6),[(-.025,PZ+1.24),(.025,PZ+1.24),(.025,PZ+1.29),(-.025,PZ+1.29)],True,True,False)
YF=-19.5; front=lambda p:p[1]<YF+.02 and -38<p[0]<18.5
N=normals2(pod)
for i,(p,nn) in enumerate(zip(pod,N)):            # slatted envelope everywhere except the glazed front
    if front(p): continue
    with m.at(p[0],p[1],0,math.degrees(math.atan2(nn[1],nn[0]))): m.box(s+'slat',-.42,-.075,.25,.05,.075,PZ-.75,skip='tb')
wall=[p for p in inset(.75)]
keep=[i for i in range(len(pod)) if not front(pod[i])]; br=[j for j in range(1,len(keep)) if keep[j]!=keep[j-1]+1]; keep=keep[br[0]:]+keep[:br[0]] if br else keep
m.sweep(s+'core',inset(.5)[keep],[(0,0),(0,PZ-.7)],False,False,False)
# glazed front, two tiers left of the lobby, double height lobby in the centre
def glazing(x0,x1,y,z0,z1,step,key='shop_glass',d=.16):
    m.box(s+key,x0,y-.01,z0,x1,y+.01,z1,skip='tbwes' if False else 'tbwe'); n=int(round((x1-x0)/step))
    for i in range(n+1): x=x0+(x1-x0)*i/n; m.box(s+'metal_bronze',x-.045,y-d,z0,x+.045,y+.05,z1,skip='tb')
glazing(-38,-13,YF,.15,4.0,2.5); glazing(-38,-13,YF,5.0,PZ-.75,2.5); m.box(s+'bronze',-38.3,YF-2.6,4.0,-13,YF+.2,4.75,.03); m.box(s+'metal_dark',-38,YF-.12,0,-13,YF+.1,.15)
m.box(s+'soffit_wood',-38.1,YF-2.45,3.985,-13.1,YF-.2,3.999)
YL=-16.5; glazing(-13,18.5,YL,.12,PZ-.75,2.1,'lobby_glass',.2)
for z in(3.3,): m.box(s+'metal_bronze',-13,YL-.12,z,18.5,YL+.04,z+.12)
m.box(s+'stone_wall',-13.3,YF-.1,0,-12.9,YL,PZ-.75); m.box(s+'stone_wall',18.4,YF-.6,0,19.1,YL,PZ-.75)
m.box(s+'soffit_wood',-13,YF,PZ-.8,18.5,YL,PZ-.76)
# lobby interior
m.box(s+'lobby_floor',-37.8,YL+.05,.02,18.4,2,.04,skip='bnsew'); m.box(s+'lobby_floor',-37.8,YF+.05,.02,-13,YL+.05,.04,skip='bnsew'); m.box(s+'lobby_ceiling',-37.8,YF,PZ-.82,18.4,2,PZ-.8,skip='tnsew'); m.box(s+'lobby_wall',-37.8,1.8,0,18.4,2,PZ,skip='tbnew'); m.box(s+'lobby_wall',18.3,YL,0,18.42,2,PZ,skip='tbnse'); m.box(s+'lobby_wall',-37.9,YF,0,-37.8,2,PZ,skip='tbnsw'); m.box(s+'lobby_ceiling',-37.8,YF+.1,4.02,-13.4,2,4.7,skip='')
m.box(s+'onyx_panel',-5,1.6,.4,9,1.79,7.2); m.box(s+'onyx_panel',-35,1.6,.3,-26,1.79,3.4); m.box(s+'onyx_panel',-22,1.6,.3,-16,1.79,3.4)
m.box(s+'lobby_desk',-1.6,-3.2,0,5.6,-2.2,1.12,.05); m.box(s+'onyx_panel',-1.4,-3.24,.12,5.4,-3.2,.95)
for x in(-10,-3.2,7.2,14.5): m.prism(s+'stone_wall',circle(x,-9.5,.55,20),0,PZ-.8,False,False,smooth=True)
for i in range(120):
    a=rng.uniform(0,6.28); r=2.6*math.sqrt(rng.random()); x,y=2+r*1.5*math.cos(a),-10+r*math.sin(a); h=rng.uniform(.5,1.5); z=6.0+1.1*(r/2.6)**2+rng.uniform(-.3,.3); m.box(s+'led_warm',x-.018,y-.018,z,x+.018,y+.018,z+h,skip='tb')
J['lobbyChairs']=[[11,-12.6,200],[13.2,-11.8,120],[-7.4,-12.6,250],[-9.2,-11.4,150],[11.8,-9.6,20],[-30,-14.4,210],[-28,-13.2,110],[-21,-14.6,160]]
J['lobbyPlants']=[[16.6,-14.6,1.5],[-11.6,-14.8,1.4],[5.6,-14.8,1.0],[-24,-15.6,1.2]]
for x in range(-34,-14,5):
    m.box(s+'lobby_desk',x-.6,-9.4,0,x+.6,-8.2,.42,.05)
# revolving door
with m.at(2,YL-.35,0):
    m.lathe(s+'metal_bronze',[(1.95,3.0),(1.95,3.55),(0,3.56)],40); m.lathe(s+'metal_bronze',[(0,2.99),(1.95,3.0)],40)
    for a0 in(20,200): P=arc(0,0,1.85,a0,a0+140,16); m.sweep(s+'lobby_glass',P,[(0,0),(0,3)],False,False,True)
    for a in(25,115,205,295):
        with m.at(0,0,0,a): m.box(s+'lobby_glass',.05,-.01,.05,1.75,.01,2.95,skip='tb'); m.box(s+'metal_bronze',1.72,-.03,0,1.78,.03,3)
    m.tube(s+'metal_bronze',[(0,0,0),(0,0,3)],.05)
# entrance canopy
can=resample(rrect(15.5,8.0,2.6,10)+np.array([2,-26.2]),.5); m.sweep(s+'bronze_light',can,[(0,6.0),(.05,6.06),(.05,6.86),(0,6.92)],True,False,False); m.poly(s+'soffit_dark',can,6.02,False); m.poly(s+'roof',can,6.9)
m.sweep(s+'led',offset(can,-.22),[(-.04,6.012),(.04,6.012)],True,False,False)
J['downlights']=[]
for x in np.arange(-11,15.5,3.2):
    for y in np.arange(-32.2,-20,2.9):
        with m.at(x+2-.2,y,6.0): m.lathe(s+'led_warm',[(.0,.0),(.085,.0)][::-1],14); m.lathe(s+'metal_dark',[(.085,.005),(.12,-.004),(.12,.02)],14)
        J['downlights'].append([round(x+1.8,2),round(y,2),6.0])
for x in(-9.5,13.5): m.prism(s+'bronze',rrect(.28,.28,.05,3)+np.array([x,-31.5]),0,6.05,False,False)
# porte-cochere: soft triangular canopy on two posts, on the east side
tri=[]
for (cx,cy,r,a0,a1) in((33,-38,3.0,170,290),(50.5,-34,3.0,-70,40),(45,-22.5,2.4,40,120),(30,-22.5,2.0,120,170)):
    tri+= [(cx+r*math.cos(math.radians(a)),cy+r*math.sin(math.radians(a))) for a in np.linspace(a0,a1,14)]
tri=resample(np.array(tri),.5); m.sweep(s+'gold',tri,[(-.1,5.0),(0,5.05),(.12,5.85),(.05,5.95)],True,False,False); m.poly(s+'soffit_dark',tri,5.02,False); m.poly(s+'roof',tri,5.93); m.sweep(s+'led',offset(tri,-.25),[(-.045,5.012),(.045,5.012)],True,False,False)
for x,y in((37,-37.2),(48.5,-33)): m.prism(s+'gold',circle(x,y,.2,18),0,5.05,False,False,smooth=True)
for x in np.arange(33,51,2.6):
    for y in np.arange(-37,-23,2.6):
        with m.at(x,y,5.0): m.lathe(s+'led_warm',[(.075,0),(0,0)],12)
        J['downlights'].append([round(x,2),round(y,2),5.0])
# ---------------------------------------------------------------- roads and court
FC=(0,-58); ring_c=np.array([(FC[0]+15.5*math.cos(t),FC[1]+15.5*math.sin(t)) for t in np.linspace(0,2*math.pi,121)[:-1]])
def smooth_path(p,step=1.0):
    p=[np.array(q,float) for q in p]; p=[2*p[0]-p[1]]+p+[2*p[-1]-p[-2]]; o=[]
    for i in range(1,len(p)-2):
        for t in np.linspace(0,1,16,endpoint=False): a,b,c,d=p[i-1:i+3]; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    o.append(p[-2]); return resample(np.array(o),step,False)
roads=[(ring_c,7.4,True),(smooth_path([(-52,-31),(-34,-33.8),(-14,-35),(14,-35),(33,-31),(48,-30),(66,-37),(84,-58),(98,-84),(108,-124)]),6.6,False),
 (smooth_path([(-112,-134),(-100,-122),(-78,-106),(-52,-90),(-30,-74),(-13.5,-64)]),6.6,False),(smooth_path([(112,-126),(100,-120),(78,-106),(52,-90),(30,-74),(13.5,-64)]),6.6,False)]
def on(p,skip):
    for j,(c,w,_) in enumerate(roads):
        if j!=skip and np.min(np.hypot(c[:,0]-p[0],c[:,1]-p[1]))<w/2-.12: return True
    return False
for j,(c,w,cl) in enumerate(roads):
    z=.045+.003*j; a,b=offset(c,-w/2,cl),offset(c,w/2,cl); n=len(c); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]
    m.add(s+'asphalt',np.vstack([np.c_[a,np.full(n,z)],np.c_[b,np.full(n,z)]]),[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n if cl else n-1)])
    for sd in(-1,1):
        e=offset(c,sd*w/2,cl); ok=[not on(p,j) for p in e]; seg=[];
        idx=list(range(n))+([0] if cl else [])
        def flush():
            if len(seg)>2:
                q=e[seg];
                pr=[(0,0),(.0,.13),(.03,.16),(.24,.16),(.27,.13),(.27,0)] if sd>0 else [(-.27,0),(-.27,.13),(-.24,.16),(-.03,.16),(0,.13),(0,0)]
                m.sweep(s+'curb',q,pr,False,True,False); m.sweep(s+'paint',offset(q,-sd*.42,False),[(-.06,z+.004),(.06,z+.004)],False,False,False)
        for i in idx:
            if ok[i]: seg.append(i)
            else: flush(); seg=[]
        flush()
# forecourt paving
m.box(s+'forecourt',-38,-31.6,-.02,30,YF+3.2,.10,skip='b'); m.box(s+'forecourt',28,-26.5,-.02,52,-19,.09,skip='b')
for x in range(-36,-14,4): J['bushes']+= [[x+d,-22.6,.45,1.05] for d in(-1.2,-.4,.4,1.2)]; m.box(s+'planter',x-1.7,-23,.1,x+1.7,-22.2,.5,.03)
for x,y in((-7.5,-20.5),(11.5,-20.5),(17,-20.5)): J['lobbyPlants'].append([x,y,1.35])
# fountain
with m.at(FC[0],FC[1],0):
    m.lathe(s+'stone_trim',[(9.3,0),(9.3,.10),(8.95,.14),(8.8,.14),(8.75,.50),(8.82,.56),(8.80,.64),(8.25,.64),(8.2,.56),(8.2,.12)],96); m.lathe(s+'basin',[(8.2,.12),(0,.12)],64)
    m.lathe(s+'stone_trim',[(2.75,.12),(2.75,.85),(2.85,.92),(2.85,1.0),(2.5,1.0),(2.45,.86),(0,.86)],64); m.lathe(s+'stone_trim',[(.75,.8),(.55,1.1),(.42,1.6),(.5,1.85),(1.35,2.12),(1.62,2.32),(1.62,2.40),(1.5,2.40),(1.2,2.24),(0,2.2)],48)
    m.poly(s+'cobble',circle(0,0,11.6,72),.05,True)
J['fountain']=dict(c=list(FC),r=8.2,z=.46,tier=[2.45,.95],bowl=[1.5,2.36])
# octagonal planters with feature trees, bollards
for x,y,r,k,sc in((27,-43.5,1.7,1,.62),(-30,-43,1.7,2,.62),(56.5,-45,1.7,1,.6),(-22.5,-26.5,1.3,1,.5)):
    a=[(x+r*math.cos(math.radians(22.5+45*i)),y+r*math.sin(math.radians(22.5+45*i))) for i in range(8)]; m.prism(s+'stone_trim',a,0,.8,bot=False,topkey=s+'soil'); J['trees'].append([x,y,.75,k,sc])
for c,w in((roads[2][0],8.2),(roads[3][0],8.2)):
    for sd in(-1,1): J['bollards']+= [[round(float(p[0]),2),round(float(p[1]),2)] for i,p in enumerate(offset(c,sd*w/2,False)) if i%8==4 and not on(p,99) and np.hypot(p[0],p[1]+58)>20]
for i in range(20): a=i/20*2*math.pi; p=(FC[0]+20.2*math.cos(a),FC[1]+20.2*math.sin(a)); J['bollards']+= [] if on(p,99) else [[round(p[0],2),round(p[1],2)]]
for x,y in J['bollards']: m.lathe  # placed as instances on the web side
with m.at(0,0,0): m.lathe('bollard__metal_dark',[(.09,0),(.09,.72)],12); m.lathe('bollard__led_warm',[(.085,.72),(.085,.86)],12); m.lathe('bollard__metal_dark',[(.10,.86),(.10,.90),(0,.90)],12)
# feature trees around the court: x, y, z, kind, scale
for t in ((-34,-58,0,0,.95),(-44,-70,0,3,1.0),(-39,-48,0,1,.95),(33,-56,0,0,1.05),(41,-66,0,0,.9),(40,-50,0,2,.95),(52,-60,0,3,1.0),(60,-68,0,0,1.0),(64,-52,0,1,1.0),(72,-34,0,0,1.0),(66,-16,0,3,1.05),(62,6,0,0,1.0),(-60,-40,0,0,1.0),(-62,-18,0,3,1.0),(-58,-60,0,0,1.0),(-66,8,0,2,1.1),(-30,-96,0,1,1.0),(28,-98,0,0,1.0),(46,-108,0,3,.95),(-52,-112,0,0,.9),(6,-100,0,2,.9),(-8,-108,0,3,.9),(-14,44,0,0,1.0),(16,46,0,3,1.0),(44,42,0,1,1.1),(-44,44,0,0,1.0),(74,-78,0,1,1.0),(-78,-78,0,3,1.0),(56,-88,0,2,.9)): J['trees'].append(list(t))
for x in(-20,-14,18,24): J['trees'].append([x,-41.2 if abs(x)>16 else -41.5,0,4,.85])
for t in((-41,-24,4,.8),(-41,-29,4,.72),(24,-27.5,4,.8)): J['trees'].append([t[0],t[1],.05,t[2],t[3]])
for x,y,h in((-36,14,.8),(-30,16,.8),(36,10,.9),(40,-8,.8),(38,16,.9),(-38,-6,.8)):
    with m.at(x,y,PZ): m.lathe(s+'planter',[(1.0,0),(1.2,.7),(1.1,.7),(1.05,.6),(0,.6)],28)
    J['trees'].append([x,y,PZ+.6,1,h*.6])
for x in np.arange(-40,44,1.0): J['bushes'].append([float(x),21.6,PZ+.3,1.1]);
m.box(s+'planter',-41,21.2,PZ,45,22.2,PZ+.45)
for x in(-34,-31.6,-29.2,33,35.4,37.8):
    with m.at(x,-12,PZ,90): m.box(s+'cushion',-1.0,-.33,.28,.5,.33,.42,.04); m.box(s+'metal_dark',-1.0,-.3,.1,.95,.3,.27)
J['cars']=[[4.2,-74.9,186,0],[-14.4,-52.2,248,1],[41,-30.6,8,2],[-60,-95.0,38,1],[62,-97.5,145,0]]
obs=m.build()
json.dump(J,open(out+'/exterior.json','w'),default=lambda o: round(float(o),3) if hasattr(o,'__float__') else int(o))
print('TOWER tris',{k:sum(len(p.vertices)-2 for p in o.data.polygons) for k,o in obs.items()})
export(out+'/exterior.glb',obs.values(),export_materials='EXPORT'); bpy.ops.wm.save_as_mainfile(filepath=out+'/exterior.blend')
