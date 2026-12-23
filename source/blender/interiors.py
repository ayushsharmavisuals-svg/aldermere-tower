"""Two furnished floor plans with baked light transfer.
blender -b --factory-startup -P interiors.py -- <raw> <outdir> <residence|penthouse> <lightmap px> <samples>
x east, y north, z up, origin on the finished floor at the centre of the plan."""
import bpy,sys,os,math,json,time,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from kit import *
raw,out,PLAN,PX,SPP=sys.argv[sys.argv.index('--')+1:]; PX=int(PX); SPP=int(SPP)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; T0=time.time()
m=MB(); LIGHTS=[]; EXTRA=[]; OUTL=rrect(HX,HY,RC,24); J=dict(rooms=[],anchors={})
WARM=(1,.74,.50); SOFT=(1,.84,.68)
def W(x,y,z): v=m.stack[-1]@Vector((x,y,z)); return (v.x,v.y,v.z)
def point(x,y,z,w,col=WARM,r=.06): LIGHTS.append(('P',W(x,y,z),w,col,r))
def spot(x,y,z,w,col=SOFT,ang=95): LIGHTS.append(('S',W(x,y,z),w,col,ang))
def area(x,y,z,sx,sy,w,col=SOFT,up=False): LIGHTS.append(('A',W(x,y,z),w,col,(sx,sy,up)))
def clip(x0,y0,x1,y1,o=0):
    P=[tuple(p) for p in (offset(OUTL,o) if o else OUTL)]
    for ax,v,s in((0,x0,1),(0,x1,-1),(1,y0,1),(1,y1,-1)):
        Q=[]
        for i,p in enumerate(P):
            q=P[(i+1)%len(P)]; a=(p[ax]-v)*s; b=(q[ax]-v)*s
            if a>=0: Q.append(p)
            if (a>=0)!=(b>=0): t=a/(a-b); Q.append((p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t))
        P=Q
    return np.array([p for i,p in enumerate(P) if math.dist(p,P[i-1])>1e-4])
def floor(key,x0,y0,x1,y1): m.poly('L__'+key,clip(x0,y0,x1,y1),0)
def wall(x0,y0,x1,y1,t=.18,key='L__plaster',ops=(),h=CEIL):
    """axis aligned wall with door openings [(start,end,height)] measured in the running coordinate"""
    hor=abs(y1-y0)<1e-6; a,b=(x0,x1) if hor else (y0,y1); c=y0 if hor else x0; cuts=[a]
    def seg(u,v,z0,z1):
        if v-u<1e-3: return
        m.box(key,*( (u,c-t/2,z0,v,c+t/2,z1) if hor else (c-t/2,u,z0,c+t/2,v,z1) ))
    p=a
    for (o0,o1,oh) in ops:
        seg(p,o0,0,h); seg(o0,o1,oh,h); p=o1; f=.05; d=t/2+.015
        for e in(o0,o1): s_=1 if e==o0 else -1; u=(e,e+s_*f); q=(min(u),max(u)); m.box('L__walnut_dark',*((q[0],c-d,0,q[1],c+d,oh) if hor else (c-d,q[0],0,c+d,q[1],oh)))
        m.box('L__walnut_dark',*((o0,c-d,oh-f,o1,c+d,oh) if hor else (c-d,o0,oh-f,c+d,o1,oh)))
    seg(p,b,0,h)
def panels(x0,x1,y,side,z0=0,z1=CEIL,step=1.22,key='L__walnut'):
    """veneered wall panels on a wall that runs along x; side -1 faces south"""
    n=max(1,round((x1-x0)/step)); w=(x1-x0)/n
    for i in range(n): m.box(key,x0+i*w+.004,y,z0+.02,x0+(i+1)*w-.004,y+side*.03,z1-.01)
def skirting(x0,x1,y,side): m.box('L__walnut_dark',x0,y,0,x1,y+side*.015,.09)
def frame_art(img,w,h,x,y,z,side=-1,fr='brass'):
    """picture on a wall that runs along x"""
    m.box('L__'+fr,x-w/2-.02,y,z-h/2-.02,x+w/2+.02,y+side*.045,z+h/2+.02)
    yy=y+side*.047; V=[(x-w/2,yy,z-h/2),(x+w/2,yy,z-h/2),(x+w/2,yy,z+h/2),(x-w/2,yy,z+h/2)]; F=(0,1,2,3) if side<0 else (1,0,3,2)
    m.add('L__'+img,V,[F],[(0,0),(1,0),(1,1),(0,1)] if side<0 else [(1,0),(0,0),(0,1),(1,1)])
def frame_art_y(img,w,h,x,y,z,side=1):
    m.box('L__brass',x,y-w/2-.02,z-h/2-.02,x+side*.045,y+w/2+.02,z+h/2+.02); xx=x+side*.047
    V=[(xx,y-w/2,z-h/2),(xx,y+w/2,z-h/2),(xx,y+w/2,z+h/2),(xx,y-w/2,z+h/2)]; m.add('L__'+img,V,[(0,1,2,3) if side>0 else (1,0,3,2)],[(0,0),(1,0),(1,1),(0,1)] if side>0 else [(1,0),(0,0),(0,1),(1,1)])
def downlight(x,y,w=16):
    with m.at(x,y,CEIL): m.lathe('C__led_warm',[(.045,-.004),(0,-.004)],14); m.lathe('C__ceiling_trim',[(.045,-.004),(.05,-.008),(.075,-.004),(.075,.0)],14)
    spot(x,y,CEIL-.03,w)
def strip(x0,y0,x1,y1,w=.045,p=26):
    """flush light line in the ceiling"""
    d=np.array([x1-x0,y1-y0]); L=np.linalg.norm(d); n=np.array([-d[1],d[0]])/L*w/2; a,b=np.array([x0,y0]),np.array([x1,y1])
    m.add('C__led',[(*(a-n),CEIL-.003),(*(a+n),CEIL-.003),(*(b+n),CEIL-.003),(*(b-n),CEIL-.003)],[(0,1,2,3)])
    area((x0+x1)/2,(y0+y1)/2,CEIL-.01,max(abs(x1-x0),.06),max(abs(y1-y0),.06),p*L/4)
# ---- furniture -------------------------------------------------------
def round_sofa(ri,ro,a0,a1,key='boucle',h=.80,seat=.42):
    n=int((a1-a0)/1.8); A=np.linspace(a0,a1,n+1); segs=max(3,round((a1-a0)/48));
    def ph(a): f=((a-a0)/(a1-a0)*segs)%1; return 1-.035*math.exp(-(min(f,1-f)/.02)**2)
    def rr(cx,cz,w,hh,r,k=5):
        P=[]
        for sx,sz,s0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
            for i in range(k+1): t=math.radians(s0+90*i/k); P.append((cx+sx*(w/2-r)+r*math.cos(t),cz+sz*(hh/2-r)+r*math.sin(t)))
        return np.array(P)
    def body(prof,key,puff=True,i0=0,i1=None):
        AA=A[i0:i1]; V=[];UV=[];F=[]; q=len(prof); c=prof.mean(0); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([prof,prof[:1]]),axis=0),axis=1))]
        for i,a in enumerate(AA):
            k=ph(a) if puff else 1; e=min(1,math.sqrt(max(0,1-(max(0,1-min(i,len(AA)-1-i)/3.0))**2))+.02) if puff else 1
            for j in range(q+1): p=c+(prof[j%q]-c)*np.array([k*(.55+.45*e),k*(.8+.2*e)]); t=math.radians(a); V.append((p[0]*math.cos(t),p[0]*math.sin(t),p[1])); UV.append((math.radians(a)*prof[:,0].max(),L[j]))
        for i in range(len(AA)-1):
            for j in range(q): x=i*(q+1)+j; F.append((x,x+q+1,x+q+2,x+1))
        m.add('V__'+key,V,F,UV,True)
        for e in(0,len(AA)-1): cp=np.mean([V[e*(q+1)+j] for j in range(q)],0); an=math.radians(AA[e]); d_=np.array([-math.sin(an),math.cos(an),0])*(-.03 if e==0 else .03); rg=[V[e*(q+1)+j] for j in range(q)]+[tuple(cp+d_)]; tr=[(j,(j+1)%q,q) for j in range(q)]; m.add('V__'+key,rg,[f[::-1] for f in tr] if CAPF^(e==0) else tr,None,True)
    body(rr((ri+ro)/2-.02,.165,ro-ri-.10,.17,.03),'walnut_dark',False); body(rr((ri+ro-.30)/2,.335,ro-ri-.30,.21,.085),key); body(rr(ro-.17,.50,.34,h-.22,.15),key)
def cushion(x,y,z,rz,lean,w=.48,key='fabric_rust',seed=0,h=None):
    with m.at(x,y,z,rz): m.push(Matrix.Rotation(math.radians(lean),4,'X')); m.pillow('V__'+key,w,h or w,.17,12,seed); m.stack.pop()
CAPF=True
C=np.load(out+'/cloth.npz')
def bed(head='velvet_green',base='velvet_green',throw='throw_tan',accent='fabric_rust',hh=1.18,hw=2.5):
    m.rbox;
    with m.at(0,0,.19): m.rbox('V__'+base,2.06,2.2,.26,.03,3,0,4)
    with m.at(0,0,.45): m.rbox('V__linen_white',1.9,2.1,.26,.07,4,.01,5)
    m.add('V__linen_white',C['dv']+np.array([0,0,.006]),[tuple(f) for f in C['df']],C['du'],True); m.add('V__'+throw,C['tv']+np.array([0,0,.010]),[tuple(f) for f in C['tf']],C['tu'],True)
    for i,x in enumerate((-.47,.47)):
        cushion(x,.90,.80,0,68,.78,'linen_white',i,.50); cushion(x*1.02,.70,.76,0,56,.72,'linen_grey',i+3,.46)
    cushion(0,.50,.735,0,48,.60,accent,8,.34)
    n=9; w=hw/n
    for i in range(n):
        with m.at(-hw/2+w*(i+.5),1.17,.20+hh/2-.1): m.rbox('V__'+head,w-.006,.11,hh,.045,3,.012,6)
def nightstand(mat='walnut'):
    with m.at(0,0,.30): m.rbox('V__'+mat,.56,.42,.34,.02,2,0,3)
    m.box('V__brass',-.26,-.19,0,.26,.19,.03); m.box('V__marble_white',-.285,-.215,.47,.285,.215,.495); m.box('V__brass',-.12,-.222,.31,.12,-.212,.325)
def table_lamp(z,s=1,base='brass',w=9):
    with m.at(0,0,z,0,s):
        m.lathe('V__'+base,[(0,0),(.085,0),(.09,.02),(.05,.045),(.075,.10),(.105,.17),(.10,.24),(.06,.30),(.022,.33),(.016,.42),(0,.42)][::1],28); m.lathe('X__shade',[(.185,.36),(.145,.62)],32); m.lathe('X__shade_in',[(.143,.62),(.183,.36)],32); point(0,0,.49,w)
def floor_lamp(h=1.62,w=14):
    m.lathe('V__brass',[(0,0),(.15,0),(.15,.018),(.02,.03),(.012,.05),(.012,h),(0,h)],24); m.lathe('X__shade',[(.235,h-.10),(.19,h+.22)],36); m.lathe('X__shade_in',[(.188,h+.22),(.233,h-.10)],36); point(0,0,h+.06,w)
def arc_lamp(dx=1.7,h=2.15):
    m.lathe('V__marble_white',[(0,0),(.19,0),(.2,.02),(.2,.055),(.18,.07),(0,.07)],32); P=[(0,0,.07)]+[(dx/2-dx/2*math.cos(t),0,.9+(h-.9)*math.sin(t)**.8) for t in np.linspace(0,math.pi*.93,22)]; m.tube('V__metal_dark',P,.014,8)
    e=P[-1]
    with m.at(e[0],0,e[2]-.10): m.lathe('V__metal_dark',[(.0,.12),(.08,.10),(.16,.03),(.19,-.05)][::-1],28); m.lathe('X__led_warm',[(.13,-.02),(0,-.02)],20); point(0,0,-.08,12)
def dining_chair(key='leather_orange'):
    with m.at(0,-.02,.45): m.rbox('V__'+key,.50,.50,.11,.045,3,.012,5)
    with m.at(0,.235,.70): m.push(Matrix.Rotation(math.radians(-9),4,'X')); m.rbox('V__'+key,.50,.075,.46,.035,3,.012,5); m.stack.pop()
    for sx in(-1,1):
        with m.at(sx*.255,.03,.60): m.rbox('V__'+key,.055,.42,.20,.025,3,.004,4)
        for y in(-.21,.21): m.tube('V__metal_dark',[(sx*.215,y,.40),(sx*.235,y*1.08,0)],.012,6)
def stool(key='boucle'):
    m.lathe('V__brass',[(0,0),(.20,0),(.205,.012),(.03,.03),(.018,.06),(.018,.66),(0,.66)],28);
    m.tube('V__brass',[(.15*math.cos(a),.15*math.sin(a),.24) for a in np.linspace(0,6.283,25)],.008,6,False); m.lathe('V__'+key,[(0,.655),(.17,.655),(.205,.68),(.21,.72),(.19,.755),(.10,.768),(0,.77)],32)
def bottle(x,y,z,k):
    with m.at(x,y,z,0,[1,.92,1.06][k%3]): m.lathe('V__'+['bottle_green','bottle_amber','bottle_clear'][k%3],[(0,0),(.036,0),(.038,.01),(.038,.19),(.030,.225),(.014,.25),(.013,.31),(0,.31)],12)
def books(x,y,z,rz=0,n=3,seed=0):
    r=np.random.default_rng(seed)
    with m.at(x,y,z,rz):
        h=0
        for i in range(n): t=r.uniform(.022,.04); a,b=r.uniform(.26,.32)/2,r.uniform(.19,.24)/2; m.box('V__'+['book_sand','book_ink','book_rust','linen_white'][int(r.integers(4))],-a,-b,h,a,b,h+t); h+=t
def pot(r,h,key='ceramic_white'): m.lathe('V__'+key,[(0,0),(r*.80,0),(r*.86,.02),(r,h*.9),(r,h),(r-.025,h),(r-.035,h-.06),(0,h-.06)],36); m.lathe('V__soil',[(r-.03,h-.055),(0,h-.05)],24)
def pendant(x,y,z,r=.13,key='X__globe',w=7,cord=True):
    with m.at(x,y,z):
        P=[(r*math.sin(t),-r*math.cos(t)) for t in np.linspace(0,math.pi,13)]; m.lathe(key,P,24)
        if cord: m.tube('C__metal_dark',[(0,0,r),(0,0,CEIL-z)],.004,5,False)
        m.lathe('V__brass',[(.03,r-.012),(.022,r+.04),(0,r+.04)],14); point(0,0,0,w,WARM,r)
def candle(x,y,z,h=.12):
    with m.at(x,y,z): m.lathe('V__ceramic_white',[(0,0),(.028,0),(.028,h),(0,h)],12); J['anchors'].setdefault('candles',[]).append(W(0,0,h))
def rug(x0,y0,x1,y1,key='rug_pale'): m.box('L__'+key,x0,y0,0,x1,y1,.018)
def door_leaf(x,y,rz,w=.95,h=2.6):
    with m.at(x,y,0,rz): m.box('L__walnut',0,-.022,.01,w,.022,h-.02); m.box('V__brass',w-.10,-.055,1.0,w-.07,.055,1.03)
CACHE={}
def ph(name,x,y,z=0,rz=0,sc_=1,parts=None,dec=None,tint=None):
    key=(name,parts)
    if key not in CACHE:
        before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{raw}/models/{name}/{name}.gltf'); new=[o for o in bpy.data.objects if o not in before]
        ms=[o for o in new if o.type=='MESH' and (not parts or o.name.split('.')[0].endswith(parts))]; bpy.context.view_layer.update()
        for o in ms:
            M=o.matrix_world.copy(); o.parent=None; o.data=o.data.copy(); o.data.transform(M); o.matrix_world=Matrix()
            d=(dec or {}).get(o.name.split('.')[0].split('_')[-1] if not parts else '',(dec or {}).get('*'))
            if d: q=o.modifiers.new('d','DECIMATE'); q.ratio=d; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='d')
        for o in new:
            if o not in ms: bpy.data.objects.remove(o)
        bpy.ops.object.select_all(action='DESELECT');
        for o in ms: o.select_set(True)
        bpy.context.view_layer.objects.active=ms[0]
        if len(ms)>1: bpy.ops.object.join()
        o=bpy.context.view_layer.objects.active; V=np.array([v.co[:] for v in o.data.vertices]); lo,hi=V.min(0),V.max(0); o.data.transform(Matrix.Translation((-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-lo[2])))
        for a in list(o.data.color_attributes): o.data.color_attributes.remove(a)
        o.hide_render=True; CACHE[key]=o; print('PH',name,parts,len(o.data.polygons))
    o=CACHE[key].copy(); o.data=CACHE[key].data.copy(); o.hide_render=False; sc.collection.objects.link(o)
    o.data.transform(m.stack[-1]@Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(rz),4,'Z')@Matrix.Scale(sc_,4)); o.matrix_world=Matrix(); EXTRA.append(o)
def tree_in_pot(x,y,s=1.45,part='c',r=.27,h=.5,key='ceramic_white',rz=0):
    with m.at(x,y,0): pot(r,h,key)
    ph('pachira_aquatica_01',x,y,h-.06,rz,s,('bark_'+part,'leaves_'+part),{'*':.8})
def curtain(a0,a1,key='sheer',seed=0,o=-.28): m.curtain(('X__' if key=='sheer' else 'V__')+key,outline_between(o,a0,a1,.05),.02,CEIL-.01,.05 if key=='sheer' else .07,.17,seed)
def curtain_line(x0,y0,x1,y1,key='sheer',seed=0): m.curtain(('X__' if key=='sheer' else 'V__')+key,np.array([(x0,y0),(x1,y1)]),.02,CEIL-.01,.05,.17,seed)
def room(id,name,line,eye,look,fov=62,h=1.55): J['rooms'].append(dict(id=id,name=name,line=line,eye=[*eye,h],look=list(look),fov=fov))

# ---- shell shared by both plans --------------------------------------
def shell(coves):
    B=resample(OUTL,1.5)
    for i,p in enumerate(B):
        q=B[(i+1)%len(B)]; d=q-B[i-1]; a=math.degrees(math.atan2(d[1],d[0]))
        with m.at(p[0],p[1],0,a): m.box('V__metal_frame',-.035,-.10,0,.035,.075,CEIL)
        m.add('X__window',[(p[0],p[1],.06),(q[0],q[1],.06),(q[0],q[1],CEIL-.06),(p[0],p[1],CEIL-.06)],[(0,1,2,3)],[(i,0),(i+1,0),(i+1,1),(i,1)])
    m.sweep('V__metal_frame',B,[(-.05,CEIL-.07),(.05,CEIL-.07),(.05,CEIL),(-.05,CEIL)],True,True,False); m.sweep('V__metal_frame',B,[(-.05,0),(.05,0),(.05,.06),(-.05,.06)],True,True,False)
    holes=[]
    for(cx,cy,rx,ry) in coves:
        e=circle(cx,cy,rx,96,ry); holes.append(e[::-1]); m.sweep('C__ceiling',e[::-1],[(0,CEIL),(0,CEIL+.16)],True,False,True); m.poly('C__ceiling',e,CEIL+.16,False)
        m.sweep('C__led',offset(e,-.05),[(-.03,CEIL+.012),(.03,CEIL+.012)],True,False,False);
        for t in range(12): a=2*math.pi*t/12; area(cx+rx*.93*math.cos(a),cy+ry*.93*math.sin(a),CEIL-.01,.35,.35,9)
    m.poly('C__ceiling',offset(OUTL,-.02),CEIL,False,holes)
    # lift core, with its landing door on the south face
    Cc=clip(-HX,1.8,-6.2,HY,-.75); m.prism('L__walnut_dark',Cc,0,CEIL,top=False,bot=False)
    m.box('L__walnut',-9.6,1.8,0,-8.3,1.76,2.5); m.box('L__metal_dark',-8.955,1.77,0,-8.945,1.745,2.5); m.box('L__brass',-8.75,1.76,1.05,-8.72,1.70,1.35)
    strip(-11,.9,-6.4,.9,.04,18)

def residence():
    SY=-.5
    floor('stone_pale',-HX,SY,HX,HY); floor('wood_floor',-HX,-HY,-4.2,SY); floor('stone_pale',-4.2,-HY,2.6,SY); floor('wood_floor',2.6,-HY,HX,SY)
    shell([(5.0,4.3,3.2,3.2)])
    wall(-11.75,SY,11.75,SY,.2,'L__plaster',[(-6.6,-5.5,2.65),(3.05,4.2,2.65)])
    wall(-4.2,-9.35,-4.2,SY-.1); wall(2.6,-9.35,2.6,SY-.1,.18,'L__plaster',[(-4.9,-3.8,2.65)])
    panels(4.35,11.1,SY+.10,1); panels(-11.2,-6.75,SY+.10,1); m.box('L__led_line',4.35,SY+.135,CEIL-.03,11.1,SY+.10,CEIL-.015)
    strip(4.4,.0,11.0,.0,.05,30); strip(-5.2,1.1,2.2,1.1,.04,18)
    # --- living -------------------------------------------------------
    with m.at(5.0,4.3,0):
        m.lathe('L__rug_pale',[(3.05,0),(3.05,.02),(0,.02)],72); m.lathe('L__stone_dark',[(3.12,0),(3.12,.012),(3.05,.012)],72)
        round_sofa(1.35,2.42,62,385)
        for a,l,w,k,sd in((-14,62,.5,'fabric_rust',1),(0,60,.46,'linen_sand',2),(78,62,.5,'linen_sand',3),(92,60,.46,'fabric_rust',4),(150,62,.5,'fabric_rust',5),(166,60,.46,'linen_sand',6),(-40,62,.5,'linen_sand',7),(-54,60,.46,'fabric_rust',8)): cushion(1.98*math.cos(math.radians(a)),1.98*math.sin(math.radians(a)),.62,a-90,l,w,k,sd)
        m.lathe('V__stone_dark',[(0,.0),(.40,0),(.62,.10),(.70,.28),(.70,.33),(.60,.33),(.55,.26),(0,.25)],48); J['anchors']['fire']=[5.0,4.3,.27]
        rr=np.random.default_rng(2)
        for i in range(70):
            a,r=rr.uniform(0,6.28),.52*math.sqrt(rr.random())
            with m.at(r*math.cos(a),r*math.sin(a),.275,rr.uniform(0,90),rr.uniform(.6,1.1)): m.rbox('V__ember',.09,.07,.05,.022,2)
        point(0,0,.62,26,(1,.50,.20),.2)
    with m.at(7.9,-.13,0):   # console under the painting
        m.box('V__walnut_dark',-1.75,0,.10,1.75,.44,.50,.012); m.box('V__marble_white',-1.8,-.0,.50,1.8,.47,.53,.004); m.box('V__metal_dark',-1.6,.04,0,1.6,.38,.10)
        for x in(-.875,0,.875): m.box('V__metal_dark',x-.003,.436,.13,x+.003,.443,.48)
    frame_art('art_strata',2.5,1.25,7.9,SY+.13,1.75,1)
    ph('ceramic_vase_01',6.5,.12,.53,0,1.1); ph('ceramic_vase_02',9.2,.1,.53,30,1.0); ph('ceramic_vase_04',8.85,.16,.53,120,.9); books(7.5,.1,.53,10,3,1); ph('brass_vase_03',7.55,.1,.64,0,.9); ph('potted_plant_04',6.9,.12,.53,0,1.3)
    ph('mid_century_lounge_chair',9.7,5.6,0,-62); ph('mid_century_lounge_chair',10.35,3.5,0,-98)
    with m.at(9.4,4.45,0): m.lathe('V__marble_white',[(0,.43),(.24,.43),(.25,.44),(.25,.46),(0,.46)],32); m.lathe('V__brass',[(0,0),(.15,0),(.15,.012),(.016,.02),(.016,.43)],24)
    books(9.4,4.45,.46,25,2,5)
    with m.at(10.7,1.9,0,118): arc_lamp()
    m.lathe;
    with m.at(9.8,4.5,0): m.lathe('L__rug_pale',[(1.7,0),(1.7,.015),(0,.015)],56)
    tree_in_pot(7.6,7.7,1.35,'c',.27,.45); ph('potted_plant_02',10.9,1.05,0,40,1.15,None,{'dirt':.04}); tree_in_pot(1.1,8.2,1.5,'d',.28,.42,'ceramic_white',30)
    with m.at(1.75,6.2,0): m.lathe('V__stone_dark',[(0,0),(.23,0),(.19,.38),(.36,.42),(.37,.46),(0,.46)],36)
    ph('ceramic_vase_02',1.75,6.2,.46,0,1.15); ph('calathea_orbifolia_01',1.75,6.2,.74,0,1.0,('_a',))
    # --- entrance hall ------------------------------------------------
    wall(-5.75,2.3,-2.75,2.3,.22,'L__plaster')
    with m.at(-4.25,2.0,0): m.box('V__leather_orange',-.95,-.21,.40,.95,.21,.52,.03); [m.box('V__walnut',x-.03,-.18,0,x+.03,.18,.40) for x in(-.8,.8)]
    frame_art('art_ember',1.25,1.25,-4.25,2.19,1.75,-1)
    with m.at(-1.5,.55,0): m.box('L__stone_pale',-.21,-.21,0,.21,.21,1.12,.008)
    ph('marble_bust_01',-1.5,.55,1.12,150,1.25)
    frame_art('art_ink',.95,1.2,-1.5,SY+.10,1.65,1); frame_art('art_blush',1.35,.9,1.3,SY+.10,1.65,1)
    with m.at(-7.4,-.08,0): m.box('V__walnut_dark',-.7,.02,.72,.7,.36,.78,.01); [m.box('V__brass',x-.012,.05,0,x+.012,.33,.72) for x in(-.62,.62)]
    ph('ceramic_vase_03',-7.8,.1,.78,0,1.0)
    # --- kitchen and dining ------------------------------------------
    m.box('V__walnut',-5.7,2.43,.09,-2.8,3.05,2.55,.006); m.box('V__metal_dark',-5.7,2.46,0,-2.8,2.98,.09)
    for i in range(1,5): x=-5.7+i*.58; m.box('V__metal_dark',x-.003,3.05,.1,x+.003,3.053,2.54)
    m.box('V__black_gloss',-4.5,3.05,1.0,-3.98,3.06,1.45); m.box('V__black_gloss',-4.5,3.05,1.5,-3.98,3.06,1.95); m.box('V__brass',-4.47,3.06,1.39,-4.01,3.08,1.405); m.box('V__brass',-4.47,3.06,1.89,-4.01,3.08,1.905)
    m.box('L__plaster',-5.75,2.4,2.56,-2.75,3.06,CEIL)
    m.box('L__marble_green',-5.35,4.55,.86,-2.35,5.6,.92,.004); m.box('L__marble_green',-2.41,4.55,0,-2.35,5.6,.86); m.box('L__marble_green',-5.35,4.55,0,-5.29,5.6,.86); m.box('V__walnut_dark',-5.29,4.62,.08,-2.41,5.28,.86); m.box('L__led_line',-5.28,5.283,.80,-2.42,5.29,.82); area(-3.85,5.45,.8,2.8,.05,6)
    for x in(-4.85,-4.1,-3.35):
        with m.at(x-.0,5.92,0): stool('leather_tan')
    m.tube('V__brass',[(-4.4,4.75,.92),(-4.4,4.75,1.22),(-4.4,4.80,1.27),(-4.4,4.96,1.27),(-4.4,5.0,1.22)],.012,8); m.box('V__metal_dark',-4.75,4.72,.921,-4.05,5.1,.923); m.box('V__black_gloss',-3.7,4.75,.921,-3.1,5.2,.925)
    with m.at(-2.8,5.2,.92): m.lathe('V__bottle_clear',[(0,0),(.075,0),(.095,.12),(.07,.24),(.085,.30)],24)
    ph('shrub_04',-2.8,5.2,1.1,0,1.1,None,{'*':.5}); ph('wooden_bowl_02',-3.0,4.75,.92,0,2.2)
    for x in(-4.7,-3.85,-3.0): pendant(x,5.05,1.95,.12)
    with m.at(-3.1,7.75,0):
        m.lathe('L__rug_pale',[(1.75,0),(1.75,.015),(0,.015)],56); m.lathe('V__marble_white',[(0,.70),(.86,.70),(.90,.715),(.90,.735),(.88,.745),(0,.745)],56); m.lathe('V__walnut_dark',[(0,0),(.42,0),(.40,.03),(.16,.22),(.13,.45),(.30,.70),(0,.70)],36)
        for i in range(6):
            a=i*60+15
            with m.at(1.12*math.cos(math.radians(a)),1.12*math.sin(math.radians(a)),0,a-90): dining_chair('leather_tan')
        for i in range(6):
            a=math.radians(i*60+15)
            with m.at(.62*math.cos(a),.62*math.sin(a),.745): m.lathe('V__ceramic_white',[(0,.004),(.08,.004),(.13,.016),(.13,.02),(.08,.009),(0,.009)],28)
    ph('ceramic_vase_01',-3.1,7.75,.745,0,.9); ph('shrub_01',-3.1,7.75,1.05,0,.0001) if False else None
    ph('calathea_orbifolia_01',-3.1,7.75,1.0,80,1.1,('_b',))
    for a in(0,120,240): pendant(-3.1+.28*math.cos(math.radians(a)),7.75+.28*math.sin(math.radians(a)),1.95+.12*(a//120),.10,'X__globe',5)
    for x,y in((-1.2,3.6),(1.0,3.0),(1.2,6.6),(-1.2,6.4),(-5.0,7.3),(9.6,2.0),(9.8,6.6),(-3.2,1.4),(0.6,.3),(-6.0,1.2),(4.2,.7),(6.4,.7),(8.6,.7),(-4.9,3.7),(-3.4,3.7)): downlight(x,y)
    # --- master bedroom ----------------------------------------------
    panels(4.3,5.85,SY-.10,-1); panels(9.75,11.1,SY-.10,-1); m.box('L__onyx_lit',5.9,SY-.10,0,9.7,SY-.12,CEIL-.02); LIGHTS.append(('N',(7.8,SY-.16,1.65),26,(1,.62,.34),(3.7,3.0)))
    rug(5.7,-5.3,9.9,-1.9)
    with m.at(7.8,-1.95,0): bed('leather_grey','linen_grey','throw_tan','fabric_rust')
    for x in(6.15,9.45):
        with m.at(x,-1.0,0): nightstand(); table_lamp(.495)
    with m.at(7.8,-3.62,0): m.rbox; m.box('V__walnut',-.72,-.2,.06,.72,.2,.30,.01); m.box('V__velvet_green',-.76,-.23,.30,.76,.23,.46,.05)
    books(7.5,-3.62,.46,8,2,3);
    ph('modern_arm_chair_01',9.5,-6.6,0,28); ph('modern_arm_chair_01',7.6,-7.6,0,-8)
    with m.at(8.75,-7.55,0): m.lathe('V__marble_white',[(0,.45),(.23,.45),(.24,.46),(.24,.48),(0,.48)],32); m.lathe('V__metal_dark',[(0,0),(.14,0),(.14,.012),(.014,.02),(.014,.45)],24)
    ph('tea_set_01',8.75,-7.55,.48,0,.8,('teapot_01',))
    with m.at(10.35,-5.55,0): floor_lamp()
    tree_in_pot(10.85,-1.5,1.3,'c',.26,.45,'ceramic_white',70)
    with m.at(3.0,-6.9,0,90): m.box('V__walnut_dark',-1.1,-.22,.12,1.1,.22,.62,.01); m.box('V__metal_dark',-1.0,-.18,0,1.0,.18,.12)
    ph('brass_vase_01',3.0,-7.5,.62,0,.8); books(3.0,-6.5,.62,90,3,7); frame_art_y('art_blush',1.5,1.0,2.69,-6.9,1.75,1)
    strip(4.4,-.98,11.0,-.98,.05,24); curtain_line(11.3,-.75,11.62,-2.6,'sheer',3)
    for x,y in((4.2,-3.2),(4.2,-6.4),(6.6,-6.2),(9.6,-4.6),(5.6,-8.2),(8.2,-8.4)): downlight(x,y,13)
    door_leaf(4.15,SY-.12,-82);
    # --- guest suite --------------------------------------------------
    panels(-10.9,-6.75,SY-.10,-1); rug(-10.2,-5.2,-6.6,-1.7)
    with m.at(-8.5,-1.95,0): bed('velvet_green','velvet_green','throw_tan','fabric_rust')
    for x in(-10.15,-6.85):
        with m.at(x,-1.0,0): nightstand('marble_white'); table_lamp(.495,.95)
    with m.at(-10.55,-5.6,0,62): m.box('V__marble_white',-.75,-.32,.70,.75,.32,.74,.006); [m.box('V__brass',x-.015,-.28,0,x+.015,.28,.70) for x in(-.66,.66)]; m.stack[-1]; table_lamp(.74,.85); books(-.4,0,.74,12,2,9)
    with m.at(-9.75,-5.95,0,-118): dining_chair('leather_tan')
    ph('modern_arm_chair_01',-6.0,-7.3,0,-28); ph('potted_plant_02',-8.4,-8.3,0,0,1.25,None,{'dirt':.04})
    with m.at(-7.1,-7.7,0): m.lathe('V__ceramic_white',[(0,0),(.17,0),(.14,.05),(.05,.2),(.06,.32),(.25,.42),(.26,.45),(0,.45)],36)
    frame_art_y('art_forest',2.0,1.0,-4.29,-5.6,1.75,-1); strip(-10.8,-.98,-6.4,-.98,.05,20); curtain_line(-11.35,-.75,-11.66,-2.4,'sheer',5); curtain(-120+0,-114,'sheer',6)
    for x,y in((-5.4,-3.2),(-5.4,-6.0),(-8.4,-6.4),(-10.4,-4.2),(-7.6,-8.2)): downlight(x,y,13)
    door_leaf(-6.55,SY-.12,-96)
    # --- spa bath -----------------------------------------------------
    m.box('L__marble_rose',-4.11,-9.3,0,-4.08,SY-.1,CEIL); m.box('L__marble_rose',-4.1,SY-.13,0,2.5,SY-.10,CEIL); m.box('L__marble_rose',2.48,-3.7,0,2.51,SY-.1,CEIL); m.box('L__marble_rose',2.48,-9.3,0,2.51,-5.0,CEIL)
    m.box('V__walnut',-3.6,-1.16,.42,-.4,-.63,.80,.006); m.box('L__marble_rose',-3.65,-1.19,.80,-.35,-.63,.86,.004)
    for x in(-2.8,-2.0,-1.2): m.box('V__metal_dark',x-.003,-1.163,.43,x+.003,-1.158,.79)
    area(-2,-.95,.40,3,.05,8)
    for x in(-2.85,-1.15):
        with m.at(x,-.9,.86): m.lathe('V__ceramic_white',[(0,.012),(.10,.012),(.19,.05),(.225,.12),(.215,.125),(.18,.06),(.09,.024),(0,.022)][0:1]+[(.12,0),(.20,.04),(.235,.125),(.222,.128),(.185,.05),(.10,.02),(0,.018)],36,1.15,.85)
        m.tube('V__brass',[(x,-.665,1.12),(x,-.78,1.12),(x,-.80,1.10)],.011,8)
    m.box('L__led_line',-3.45,-.632,1.18,-.55,-.645,2.42); m.box('X__mirror',-3.40,-.646,1.23,-.60,-.66,2.37); LIGHTS.append(('N',(-2,-.72,1.8),18,SOFT,(2.9,1.2))); J['anchors']['mirror']=dict(c=[-2.0,-.661,1.8],w=2.8,h=1.14)
    for i in range(3): m.box('V__linen_white',-3.5,-1.1,.862+i*.05,-3.22,-.75,.906+i*.05,.02)
    ph('anthurium_botany_01',-2.0,-.88,.86,0,1.25,('01_a',)); [bottle(-1.72+i*.09,-.95,.86,i+1) for i in range(3)]
    # walk-in shower
    m.box('L__stone_dark',.55,-2.9,.0,2.48,SY-.13,.02); m.box('X__shower_glass',.55,-2.9,.02,.565,-1.5,2.4); m.box('X__shower_glass',.55,-2.9,.02,1.7,-2.885,2.4); m.box('L__marble_rose',1.95,-2.2,0,2.48,-.63,.45,.01)
    m.tube('V__brass',[(1.3,-.64,1.0),(1.3,-.70,1.0),(1.3,-.70,2.25),(1.3,-1.05,2.3)],.012,8)
    with m.at(1.3,-1.05,2.26): m.lathe('V__brass',[(0,0),(.15,0),(.15,.015),(0,.03)],32)
    # bath by the window
    with m.at(-.7,-7.35,0):
        P=[(0,.0),(.56,0),(.66,.05),(.76,.30),(.80,.56),(.82,.585),(.795,.60),(.76,.58),(.70,.32),(.60,.16),(0,.14)]; m.lathe('V__ceramic_white',P,56,1.12,.60)
        J['anchors']['tub']=[-.7,-7.35,.46,.80,.43]
    m.tube('V__brass',[(-.7,-6.65,0),(-.7,-6.65,.85),(-.7,-6.72,.90),(-.7,-6.95,.90),(-.7,-7.0,.86)],.016,8)
    with m.at(1.0,-7.6,0): m.lathe('V__walnut',[(0,0),(.19,0),(.17,.42),(.2,.45),(0,.45)],32)
    for i in range(2): m.box('V__linen_white',.85,-7.72,.452+i*.05,1.15,-7.48,.496+i*.05,.02)
    candle(1.0,-7.85,.45,.09); tree_in_pot(-3.4,-8.0,1.15,'a',.24,.42); curtain_line(-3.9,-9.2,-2.6,-9.2,'sheer',7); curtain_line(1.4,-9.2,2.4,-9.2,'sheer',8)
    rug(-2.6,-3.3,-.8,-2.2); strip(-3.6,-1.5,.3,-1.5,.04,16)
    for x,y in((-3.0,-3.6),(-1.0,-3.6),(1.5,-1.8),(-2.4,-6.0),(.8,-5.4)): downlight(x,y,13)
    room('living','Living room','Sunken-ring seating around an open fire',(-.1,.75),(6.0,5.1,1.05),80)
    room('master','Master bedroom','Backlit onyx and a corner of glass',(3.3,-5.6),(9.8,-4.4,1.1),82)
    room('kitchen','Kitchen & dining','Green marble island, table for six',(-.7,1.15),(-1.75,7.4,.9),86)
    room('guest','Guest suite','Its own desk, dressing wall and view',(-5.35,-7.5),(-9.4,-1.6,1.0),80)
    room('bath','Spa bath','Rose marble, soaking tub by the window',(-.5,-5.9),(-1.5,-.8,1.2),80)

def penthouse():
    SY=-1.0
    floor('stone_pale',-HX,SY,HX,HY); floor('wood_floor',-HX,-HY,-1.6,SY); floor('wood_floor',-1.6,-HY,4.6,SY); floor('stone_pale',4.6,-HY,HX,SY)
    shell([(3.4,4.9,3.3,3.3),(8.3,-5.0,2.5,2.5)])
    wall(-11.7,SY,4.7,SY,.2,'L__plaster',[(-7.4,-6.2,2.65)]); wall(-1.6,-9.35,-1.6,SY-.1,.18,'L__plaster',[(-3.1,-2.0,2.65)]); wall(4.6,-9.35,4.6,SY+.1)
    panels(2.6,4.7,SY+.10,1); strip(-5.6,-.35,4.4,-.35,.05,34); strip(-5.4,2.2,-.6,2.2,.045,22); strip(5.0,.6,11.2,.6,.045,22)
    # grand salon
    m.box('L__rug_dark',.4,1.9,0,6.5,7.9,.02)
    with m.at(3.4,4.9,0):
        round_sofa(1.45,2.55,-62,92,'boucle_white',.82); round_sofa(1.45,2.55,128,262,'boucle_white',.82)
        for a,k,s in((20,'fabric_rust',1),(34,'linen_sand',2),(70,'linen_sand',3),(-30,'fabric_rust',4),(170,'linen_sand',5),(184,'fabric_rust',6),(210,'linen_sand',7)): cushion(2.08*math.cos(math.radians(a)),2.08*math.sin(math.radians(a)),.62,a-90,62,.48,k,s)
        m.lathe('V__marble_dark',[(0,.30),(.62,.30),(.66,.32),(.66,.355),(0,.355)],48); m.lathe('V__brass',[(0,0),(.36,0),(.36,.02),(.30,.30),(0,.30)],36)
        with m.at(.62,-.42,0): m.lathe('V__brass',[(0,0),(.26,0),(.30,.05),(.33,.22),(.33,.24),(0,.24)],36)
        # ring chandelier
        for r,z in((1.05,2.42),(.72,2.62),(.42,2.80)):
            P=circle(0,0,r,72); m.sweep('V__brass',P,[(-.012,z),(.018,z),(.018,z+.05),(-.012,z+.05)],True,True,False); m.sweep('X__led',P,[(-.014,z+.045),(-.014,z+.005)],True,False,False)
            for t in range(6): a=t*math.pi/3; point(r*.93*math.cos(a),r*.93*math.sin(a),z,3.2)
            for t in range(3): a=t*2.094; m.tube('C__metal_dark',[(r*math.cos(a),r*math.sin(a),z+.05),(0,0,CEIL+.15)],.003,4,False)
    books(3.25,5.1,.355,20,3,2); ph('ceramic_vase_04',3.7,5.15,.355,0,.75); ph('brass_vase_03',3.3,4.55,.355,0,.9)
    # piano
    with m.at(9.2,3.9,0,205):
        o=np.array([(-.75,-.72),(.75,-.72),(.75,.15),(.70,.45),(.52,.62),(.36,.80),(.30,1.02),(.10,1.22),(-.25,1.28),(-.55,1.18),(-.72,.95),(-.75,.6)]); from itertools import chain
        P=resample(o,.12); m.prism('V__piano',P,.62,.93,smooth=False); m.box('V__piano',-.75,-.92,.62,.75,-.70,.76,.012); m.box('V__ceramic_white',-.66,-.90,.76,.66,-.74,.775)
        for i in range(36):
            if i%7 in(0,1,3,4,5): x=-.66+1.32*(i+1)/36.5; m.box('V__black_gloss',x-.009,-.84,.775,x+.009,-.74,.79)
        m.push(Matrix.Translation((-.75,0,.94))@Matrix.Rotation(math.radians(-38),4,'Y')@Matrix.Translation((.75,0,0))); m.prism('V__piano',P,0,.025); m.stack.pop(); m.tube('V__brass',[(.55,.2,.93),(.42,.2,1.72)],.012,6); m.box('V__piano',-.5,-.62,.93,.5,-.60,1.18)
        for x,y in((-.6,-.62),(.6,-.62),(-.15,1.0)): m.tube('V__piano',[(x,y,.62),(x,y,.08)],[.06,.035],10); m.lathe
        m.box('V__leather_black',-.42,-1.62,.42,.42,-1.26,.52,.03); [m.tube('V__piano',[(x,y,.42),(x,y,0)],.02,6) for x in(-.36,.36) for y in(-1.56,-1.32)]
    tree_in_pot(-.3,8.1,1.55,'c',.3,.5,'ceramic_white',10); tree_in_pot(7.6,7.6,1.35,'d',.28,.45,'ceramic_white',80); ph('potted_plant_02',10.9,1.3,0,0,1.1,None,{'dirt':.04})
    # bar
    m.box('L__walnut_dark',-6.2,2.6,0,-5.75,8.4,2.7); m.box('L__metal_dark',-5.76,2.9,.95,-5.74,8.1,2.55); m.box('L__led_line',-5.742,2.95,1.0,-5.738,8.05,1.03); m.box('L__led_line',-5.742,2.95,1.75,-5.738,8.05,1.77)
    k=0; rr=np.random.default_rng(6)
    for z in(1.03,1.42,1.80,2.18):
        m.box('V__shelf_glass',-5.74,2.95,z-.012,-5.48,8.05,z)
        for y in np.arange(3.1,8.0,.17):
            if rr.random()<.72: bottle(-5.62+rr.uniform(-.03,.03),y,z,k);
            k+=1
    m.box('V__walnut_dark',-5.75,2.8,.0,-5.35,8.2,.88); m.box('V__marble_white',-5.75,2.78,.88,-5.32,8.22,.92); LIGHTS.append(('E',(-5.45,5.5,1.7),20,WARM,(5,1.4)))
    m.box('L__onyx_lit',-3.92,3.6,.04,-3.86,7.7,1.0); m.box('L__onyx_lit',-4.35,3.58,.04,-3.9,3.64,1.0); m.box('L__marble_white',-4.45,3.5,1.02,-3.72,7.8,1.07,.006); m.box('V__walnut_dark',-4.35,3.64,0,-3.93,7.7,1.02); LIGHTS.append(('E',(-3.8,5.6,.5),12,(1,.62,.34),(4,.9)))
    for y in(4.2,5.1,6.0,6.9):
        with m.at(-3.3,y,0): stool('boucle')
    ph('shrub_04',-4.1,7.4,1.07,0,1.2,None,{'*':.5})
    # dining gallery
    with m.at(-1.1,.62,0):
        m.box('V__marble_white',-2.9,-.58,.715,2.9,.58,.755,.008); [m.box('V__brass',x-.5,-.28,0,x+.5,.28,.03) for x in(-1.7,1.7)]; [m.box('V__walnut_dark',x-.32,-.2,.03,x+.32,.2,.715,.02) for x in(-1.7,1.7)]
        for i in range(5):
            x=-2.2+i*1.1
            for s_ in(-1,1):
                with m.at(x,s_*.92,0,0 if s_>0 else 180): dining_chair('leather_orange')
                with m.at(x,s_*.36,.755): m.lathe('V__stone_dark',[(0,0),(.17,0),(.17,.005),(0,.005)],28); m.lathe('V__ceramic_white',[(0,.008),(.08,.008),(.13,.018),(.13,.022),(.08,.012),(0,.012)],28);
                with m.at(x+.24,s_*.30,.755): m.lathe('V__bottle_clear',[(.032,0),(.004,.006),(.004,.085),(.035,.12),(.038,.16),(.032,.20)],16)
        for x in(-1.7,-.55,.55,1.7): candle(x,0,.755,.16 if x in(-.55,.55) else .11)
        m.box('V__brass',-2.8,-.025,2.52,2.8,.025,2.56); [m.tube('C__metal_dark',[(x,0,2.56),(x,0,CEIL)],.006,5,False) for x in(-2.2,2.2)]
        for i in range(8): x=-2.55+i*.73; dz=[.0,.12,.04,.16,.02,.14,.05,.1][i]; pendant(x,0,2.18-dz,.105+.02*(i%3==0),'X__globe',4.5,False); m.tube('V__brass',[(x,0,2.30-dz),(x,0,2.52)],.004,5,False)
    frame_art('art_forest',2.6,1.3,-1.1,SY+.10,1.72,1); frame_art('art_blush',1.35,.95,3.65,SY+.13,1.7,1)
    for x in(-5.3,2.55): ph('potted_plant_02',x,-.35,0,x*40,1.0,None,{'dirt':.04})
    with m.at(-9,-.55,0): m.box('V__walnut_dark',-1,-.28,.7,1,.1,.76,.01); [m.box('V__brass',x-.012,-.22,0,x+.012,.06,.7) for x in(-.9,.9)]
    ph('marble_bust_01',-9.4,-.6,.76,180,.9); ph('ceramic_vase_01',-8.5,-.6,.76,0,1)
    # slatted screens between salon and spa
    for x0,x1 in((4.9,7.1),(8.7,11.45)):
        for x in np.arange(x0,x1,.115): m.box('L__walnut',x-.022,SY-.06,0,x+.022,SY+.06,CEIL-.01)
        m.box('L__walnut_dark',x0-.05,SY-.07,0,x1+.02,SY+.07,.05)
    # sky spa
    PC=(8.3,-5.0); R=1.75; e=circle(*PC,R+.16,72); ei=circle(*PC,R,72); d=clip(PC[0]-2.75,PC[1]-2.75,PC[0]+2.75,PC[1]+2.75,-.3)
    m.prism('L__deck',d,0,.5,top=False,bot=False); m.poly('L__deck',d,.5,True,[e[::-1]])
    m.sweep('L__stone_trim',ei,[(.17,.49),(.17,.55),(.14,.57),(.02,.57),(0,.55),(0,.40)],True,False,True)
    m.sweep('L__tile_aqua',ei[::-1],[(0,.44),(0,-.55)],True,False,True); m.poly('L__tile_aqua',ei,-.55); J['anchors']['pool']=[*PC,.45,R]
    for i in range(3): m.box('L__deck',6.6,-8.3+i*.0-(.32*i)+.0,0,8.6,-7.75-(.32*i),.5-.166*(i+1)+.0)
    for a in range(0,360,60): LIGHTS.append(('P',(PC[0]+1.5*math.cos(math.radians(a)),PC[1]+1.5*math.sin(math.radians(a)),-.1),9,(.55,.95,1),.08))
    tree_in_pot(10.7,-2.2,1.5,'c',.3,.52,'ceramic_white',200); ph('potted_plant_02',10.45,-3.0,.5,0,.9,None,{'dirt':.04});
    for i in range(3): m.box('V__linen_white',10.2,-6.9,.5+i*.06,10.65,-6.55,.555+i*.06,.025)
    candle(6.0,-7.3,.5,.12); candle(6.15,-7.1,.5,.08); candle(10.55,-4.0,.5,.1)
    with m.at(6.2,-8.6,0,8): pass
    # master suite
    m.box('L__onyx_lit',-1.70,-7.6,0,-1.72,-3.9,CEIL-.02); LIGHTS.append(('W',(-1.76,-5.75,1.65),24,(1,.62,.34),(3.6,3.0))); rug(-6.0,-7.9,-2.6,-3.6)
    with m.at(-3.0,-5.75,0,-90): bed('leather_grey','linen_grey','throw_tan','fabric_rust')
    for y in(-7.4,-4.1):
        with m.at(-2.05,y,0,-90): nightstand(); table_lamp(.495)
    with m.at(-4.7,-5.75,0,-90): m.box('V__walnut',-.72,-.2,.06,.72,.2,.30,.01); m.box('V__velvet_green',-.76,-.23,.30,.76,.23,.46,.05)
    ph('modern_arm_chair_01',-9.6,-6.4,0,-65); ph('modern_arm_chair_01',-8.0,-7.7,0,-25)
    with m.at(-9.2,-7.45,0): m.lathe('V__marble_white',[(0,.45),(.23,.45),(.24,.46),(.24,.48),(0,.48)],32); m.lathe('V__metal_dark',[(0,0),(.14,0),(.14,.012),(.014,.02),(.014,.45)],24)
    with m.at(-10.5,-5.0,0): floor_lamp()
    panels(-11.0,-7.55,SY-.10,-1); panels(-6.05,-1.75,SY-.10,-1); tree_in_pot(-10.5,-2.2,1.3,'c',.26,.45); curtain_line(-11.35,-1.3,-11.66,-2.9,'sheer',2); curtain(-108+0,-101,'sheer',4); strip(-10.8,-1.5,-2.0,-1.5,.05,22)
    with m.at(-4.2,-1.35,0): m.box('V__walnut_dark',-1.3,-.2,.12,1.3,.22,.6,.01); m.box('V__metal_dark',-1.2,-.16,0,1.2,.2,.12)
    ph('ceramic_vase_02',-3.4,-1.35,.6,0,1); books(-4.4,-1.35,.6,4,3,12); frame_art('art_strata',2.0,1.0,-4.2,SY-.13,1.75,-1); door_leaf(-7.35,SY-.12,-95,1.05)
    # dressing gallery
    m.box('L__walnut_dark',-1.45,-1.75,0,4.45,SY-.1,2.75);
    for i in range(1,10): x=-1.45+i*.59; m.box('L__metal_dark',x-.004,-1.76,.08,x+.004,-1.75,2.7)
    m.box('L__walnut_dark',3.9,-8.8,0,4.5,-1.9,2.75); [m.box('L__led_line',3.895,y,.3,3.899,y+.02,2.6) for y in(-7.4,-5.6,-3.8)]
    m.box('V__walnut',.4,-5.9,.0,2.3,-4.7,.86,.01); m.box('V__marble_dark',.36,-5.94,.86,2.34,-4.66,.90,.004); ph('ceramic_vase_04',1.9,-5.2,.9,0,.9); m.box('V__leather_tan',.8,-5.5,.9,1.2,-5.2,.98,.02)
    with m.at(1.4,-7.9,0): m.box('V__boucle',-.8,-.35,.10,.8,.35,.44,.08)
    curtain_line(-1.3,-9.2,.2,-9.2,'sheer',9); curtain_line(2.8,-9.2,4.2,-9.2,'sheer',10); strip(-1.2,-2.4,3.6,-2.4,.045,20)
    for x,y in((-2.2,3.2),(-2.2,5.6),(-1.6,7.2),(7.6,1.6),(9.6,6.2),(7.4,7.0),(-6.2,1.0),(-7.6,.4),(5.4,.2),(-3.6,-3.2),(-6.6,-3.4),(-8.6,-5.6),(-6.6,-7.8),(.2,-4),(2.4,-4),(.2,-7),(2.6,-7),(5.6,-3.6),(10.6,-3.4),(5.6,-7.6),(9.8,-8.0)): downlight(x,y,14)
    room('salon','Grand salon','White ring sofa, piano, full skyline',(-2.2,2.3),(4.9,4.6,1.1),82)
    room('spa','Sky spa','A round heated pool above the park',(5.3,-2.3),(9.6,-4.3,.95),80)
    room('dining','Dining gallery','Marble table for ten, onyx bar beyond',(3.3,2.7),(-2.2,-.1,1.05),76)
    room('master','Master suite','Backlit onyx, dressing gallery beyond',(-9.6,-3.1),(-2.6,-6.1,.95),78)

(residence if PLAN=='residence' else penthouse)()
# floor and ceiling slabs of the building, only used while baking
obs=m.build(); print('built',round(time.time()-T0,1))
ALB=dict(stone_pale=(.72,.67,.60),stone_dark=(.14,.13,.12),wood_floor=(.22,.095,.05),plaster=(.80,.77,.72),ceiling=(.84,.82,.79),ceiling_trim=(.7,.7,.7),walnut=(.20,.11,.065),walnut_dark=(.075,.045,.032),marble_green=(.03,.10,.08),marble_white=(.8,.78,.75),marble_rose=(.86,.79,.70),marble_dark=(.07,.07,.07),onyx_lit=(.85,.6,.35),boucle=(.62,.54,.45),boucle_white=(.80,.76,.70),linen_white=(.84,.83,.81),linen_grey=(.5,.48,.46),linen_sand=(.62,.53,.43),velvet_green=(.03,.17,.10),leather_tan=(.40,.19,.10),leather_orange=(.62,.20,.05),leather_grey=(.25,.22,.20),leather_black=(.03,.03,.03),fabric_rust=(.55,.17,.05),throw_tan=(.55,.38,.24),brass=(.75,.55,.28),metal_dark=(.05,.05,.05),metal_frame=(.06,.05,.045),rug_pale=(.70,.65,.58),rug_dark=(.16,.14,.13),ceramic_white=(.85,.84,.82),soil=(.08,.06,.04),deck=(.28,.13,.08),stone_trim=(.75,.72,.67),tile_aqua=(.35,.72,.74),black_gloss=(.02,.02,.02),piano=(.015,.02,.045),ember=(.10,.08,.07),bottle_green=(.05,.12,.06),bottle_amber=(.25,.10,.02),bottle_clear=(.6,.65,.65),book_sand=(.6,.52,.42),book_ink=(.06,.07,.10),book_rust=(.45,.16,.07),shelf_glass=(.4,.45,.45),led=(.9,.9,.9),led_warm=(.9,.9,.9),led_line=(.9,.9,.9))
ALB.update(art_strata=(.6,.45,.35),art_ember=(.6,.2,.05),art_forest=(.04,.1,.08),art_blush=(.8,.68,.62),art_ink=(.55,.53,.5))
kitm=[]
for mt in bpy.data.materials:
    if mt.name in ALB or mt.name.split('.')[0] in ALB:
        mt.use_nodes=True; b=next(n for n in mt.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(*ALB[mt.name.split('.')[0]],1); b.inputs['Roughness'].default_value=1; b.inputs['Specular IOR Level'].default_value=0; kitm.append(mt.name)
def join(names,nm):
    ob=[o for o in names]; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in ob]; bpy.context.view_layer.objects.active=ob[0]
    if len(ob)>1: bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active; o.name=nm; return o
for k,o in obs.items():      # ceiling parts keep their own material so the page can lift them off
    if k.startswith('C__'): mt=o.data.materials[0].copy(); mt.name='C_'+k[3:]; o.data.materials[0]=mt
for o in CACHE.values(): bpy.data.objects.remove(o)
for o in EXTRA:
    while len(o.data.uv_layers)>1: o.data.uv_layers.remove(o.data.uv_layers[-1])
    o.data.uv_layers[0].name='UVMap'
LM=join([o for k,o in obs.items() if k[:3] in('L__','C__')],'lightmapped'); VB=join([o for k,o in obs.items() if k[:3]=='V__']+EXTRA,'furniture'); XS=[o for k,o in obs.items() if k[:3]=='X__']
print('tris L',sum(len(p.vertices)-2 for p in LM.data.polygons),'V',sum(len(p.vertices)-2 for p in VB.data.polygons),'verts',len(VB.data.vertices))
for o in XS: o.hide_render=True
# lightmap UVs
LM.data.uv_layers.new(name='LM'); LM.data.uv_layers.active=LM.data.uv_layers['LM']; bpy.ops.object.select_all(action='DESELECT'); LM.select_set(True); bpy.context.view_layer.objects.active=LM
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(50),margin_method='FRACTION',island_margin=2.5/PX,area_weight=0,correct_aspect=True,scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
uv=np.empty(len(LM.data.loops)*2,np.float32); LM.data.uv_layers['LM'].data.foreach_get('uv',uv); print('uv range',uv.min(),uv.max(),round(time.time()-T0,1))
# surrounding building for the bake
occ=MB(); pp=offset(OUTL,1.8); occ.prism('occ__slab',pp,-.45,-.03); occ.prism('occ__slab',pp,CEIL+.2,CEIL+.6); oc=occ.build();
sm=bpy.data.materials['slab']; sm.use_nodes=True; next(n for n in sm.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value=(.7,.68,.64,1)
# bake set-up
sc.render.engine='CYCLES'; pf=bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type='OPTIX'; pf.get_devices(); [setattr(d,'use',d.type=='OPTIX') for d in pf.devices]; sc.cycles.device='GPU'
sc.cycles.samples=SPP; sc.cycles.use_adaptive_sampling=False; sc.cycles.max_bounces=7; sc.cycles.diffuse_bounces=6; sc.cycles.sample_clamp_indirect=6; sc.cycles.caustics_reflective=False; sc.cycles.caustics_refractive=False
sc.render.bake.margin=3; sc.render.bake.use_clear=True
img=bpy.data.images.new('lm',PX,PX,float_buffer=True,alpha=False); img.colorspace_settings.name='Non-Color'
for mt in LM.data.materials:
    n=mt.node_tree.nodes.new('ShaderNodeTexImage'); n.image=img; mt.node_tree.nodes.active=n; u=mt.node_tree.nodes.new('ShaderNodeUVMap'); u.uv_map='LM'; mt.node_tree.links.new(u.outputs[0],n.inputs[0])
att=VB.data.color_attributes.new('bake','FLOAT_COLOR','POINT'); VB.data.color_attributes.active_color=att; VB.data.color_attributes.render_color_index=0
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=next(n for n in nt.nodes if n.type=='BACKGROUND')
tc=nt.nodes.new('ShaderNodeTexCoord'); sx=nt.nodes.new('ShaderNodeSeparateXYZ'); cr=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'],sx.inputs[0]); nt.links.new(sx.outputs['Z'],cr.inputs[0]); nt.links.new(cr.outputs[0],bg.inputs[0])
cr.color_ramp.elements[0].position=.0; cr.color_ramp.elements[0].color=(.17,.20,.13,1); cr.color_ramp.elements[1].position=.02; cr.color_ramp.elements[1].color=(1,1,1,1)
lobs=[]
for t,p,pw,col,q in LIGHTS:
    d=bpy.data.lights.new('l',{'P':'POINT','S':'SPOT'}.get(t,'AREA')); d.energy=pw; d.color=col; o=bpy.data.objects.new('l',d); sc.collection.objects.link(o); o.location=p; lobs.append(o)
    if t=='P': d.shadow_soft_size=q
    elif t=='S': d.spot_size=math.radians(q); d.spot_blend=.9; d.shadow_soft_size=.04
    elif t=='A': d.shape='RECTANGLE'; d.size,d.size_y=q[0],q[1]
    else: d.shape='RECTANGLE'; d.size,d.size_y=q; o.rotation_euler={'N':(math.pi/2,0,0) if PLAN=='residence' else (math.pi/2,0,0),'E':(math.pi/2,0,math.pi/2),'W':(math.pi/2,0,-math.pi/2)}[t]
def sunlight(az,el):
    d=bpy.data.lights.new('sun','SUN'); d.energy=math.pi; d.angle=.02; o=bpy.data.objects.new('sun',d); sc.collection.objects.link(o); v=Vector((math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el))); o.rotation_euler=v.to_track_quat('Z','Y').to_euler(); return o
def denoise(a):
    import tempfile; f=a.astype(np.float32); mask=(f.sum(2)>0); l=np.log1p(f*4)
    acc=np.zeros_like(l); wt=np.zeros(l.shape[:2]+(1,),np.float32); R=3
    pad=np.pad(l,((R,R),(R,R),(0,0)),'edge'); pm=np.pad(mask,R)
    for i in range(-R,R+1):
        for j in range(-R,R+1):
            q=pad[R+i:R+i+PX,R+j:R+j+PX]; dd=((q-l)**2).sum(2,keepdims=True); ww=np.exp(-(i*i+j*j)/8-dd/(2*.10**2))*pm[R+i:R+i+PX,R+j:R+j+PX][...,None]; acc+=q*ww; wt+=ww
    return np.where(wt>0,np.expm1(acc/np.maximum(wt,1e-6))/4,0)
V3={}
def bake(tag,world,lamps,suns,direct):
    bg.inputs[1].default_value=world; [setattr(o,'hide_render',not lamps) for o in lobs]; s=[sunlight(*q) for q in suns]; flt={'INDIRECT'}|({'DIRECT'} if direct else set()); t=time.time()
    bpy.ops.object.select_all(action='DESELECT'); LM.select_set(True); bpy.context.view_layer.objects.active=LM; bpy.ops.object.bake(type='DIFFUSE',pass_filter=flt,target='IMAGE_TEXTURES')
    a=np.empty(PX*PX*4,np.float32); img.pixels.foreach_get(a); a=denoise(denoise(a.reshape(PX,PX,4)[...,:3]));
    e=np.cbrt(np.clip(a/3,0,1)); im=bpy.data.images.new('o',PX,PX,alpha=False); im.colorspace_settings.name='Non-Color'; im.pixels.foreach_set(np.dstack([e,np.ones((PX,PX))]).astype(np.float32).ravel()); im.filepath_raw=f'{out}/{PLAN}_{tag}.png'; im.file_format='PNG'; im.save()
    bpy.ops.object.select_all(action='DESELECT'); VB.select_set(True); bpy.context.view_layer.objects.active=VB; VB.data.color_attributes.active_color=VB.data.color_attributes['bake']; bpy.ops.object.bake(type='DIFFUSE',pass_filter=flt,target='VERTEX_COLORS')
    c=np.empty(len(VB.data.vertices)*4,np.float32); VB.data.color_attributes['bake'].data.foreach_get('color',c); V3[tag]=c.reshape(-1,4)[:,:3].mean(1)
    for o in s: bpy.data.objects.remove(o)
    print('BAKE',tag,'mean',a.mean(),'vertex',V3[tag].mean(),'sec',round(time.time()-t,1))
R_=math.radians
bake('sky',1,False,[],True)
bake('sun',0,False,[(R_(235),R_(22)),(R_(180),R_(40)),(R_(125),R_(22))],False)
bake('lamp',0,True,[],True)
# smooth the vertex light a little along edges, then pack: R sky, G sun bounce, B lamps
ed=np.empty(len(VB.data.edges)*2,np.int32); VB.data.edges.foreach_get('vertices',ed); ed=ed.reshape(-1,2); nv=len(VB.data.vertices); pk=np.ones((nv,4),np.float32)
for k,t in enumerate(('sky','sun','lamp')):
    v=V3[t]
    for _ in range(2): s=np.bincount(ed[:,0],v[ed[:,1]],nv)+np.bincount(ed[:,1],v[ed[:,0]],nv); c=np.bincount(ed.ravel(),minlength=nv); v=.5*v+.5*np.where(c>0,s/np.maximum(c,1),v)
    pk[:,k]=np.cbrt(np.clip(v/3,0,1))
VB.data.color_attributes['bake'].data.foreach_set('color',pk.ravel())
json.dump(J,open(f'{out}/{PLAN}.json','w')); [bpy.data.objects.remove(o) for o in list(oc.values())+lobs]
for mt in LM.data.materials:       # plain names only, the page supplies the finishes
    for n in [n for n in mt.node_tree.nodes if n.type in('TEX_IMAGE','UVMAP')]: mt.node_tree.nodes.remove(n)
LM.data.uv_layers.active=LM.data.uv_layers['UVMap']
export(f'{out}/{PLAN}.glb',[LM,VB]+XS,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_active_vertex_color_when_no_material=True,export_image_format='AUTO')
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{PLAN}.blend',compress=True); print('DONE',PLAN,round(time.time()-T0,1))
