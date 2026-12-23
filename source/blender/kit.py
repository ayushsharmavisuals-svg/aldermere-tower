"""Small modelling kit shared by the tower and interior scripts. Units are metres, Z up, UVs are in metres."""
import bpy,math,numpy as np
from mathutils import Matrix,Vector

HX,HY,RC=12.0,9.5,7.0          # glass line of every floor (half sizes, corner radius)
FLOOR_H=3.8; CEIL=3.3

def rrect(hx,hy,r,n=16):
    """rounded rectangle, counter clockwise, starts on the east side"""
    r=min(r,hx,hy); P=[]
    for cx,cy,a0 in((hx-r,hy-r,0),(-hx+r,hy-r,90),(-hx+r,-hy+r,180),(hx-r,-hy+r,270)):
        for i in range(n+1):
            a=math.radians(a0+90*i/n); P.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    out=[P[0]]
    for p in P[1:]:
        if math.dist(p,out[-1])>1e-4: out.append(p)
    if math.dist(out[0],out[-1])<1e-4: out.pop()
    return np.array(out)
def resample(P,step,closed=True):
    Q=np.vstack([P,P[:1]]) if closed else P
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; n=max(2,int(round(L[-1]/step)))
    t=np.linspace(0,L[-1],n+1)[: n if closed else n+1]
    return np.stack([np.interp(t,L,Q[:,k]) for k in range(Q.shape[1])],1)
def normals2(P,closed=True):
    d=(np.roll(P,-1,0)-np.roll(P,1,0)) if closed else np.gradient(P,axis=0)
    n=np.stack([d[:,1],-d[:,0]],1); return n/np.linalg.norm(n,axis=1,keepdims=True)
def offset(P,o,closed=True): return P+normals2(P,closed)*(np.asarray(o).reshape(-1,1) if np.ndim(o) else o)
def inside(hx,hy,r,x,y):
    qx,qy=abs(x)-hx+r,abs(y)-hy+r
    return math.hypot(max(qx,0),max(qy,0))+min(max(qx,qy),0)-r

class MB:
    """collects geometry per (group, material)"""
    def __init__(s): s.d={}; s.stack=[Matrix()]
    def push(s,m): s.stack.append(s.stack[-1]@m); return s
    def at(s,x=0,y=0,z=0,rz=0,sc=1): return s.push(Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(rz),4,'Z')@Matrix.Scale(sc,4))
    def __enter__(s): return s
    def __exit__(s,*a): s.stack.pop()
    def add(s,key,V,F,UV=None,smooth=False):
        V=np.asarray(V,float); M=np.array(s.stack[-1]); W=V@M[:3,:3].T+M[:3,3]
        g=s.d.setdefault(key,dict(v=[],f=[],uv=[],s=[],n=0))
        flip=np.linalg.det(M[:3,:3])<0
        for f in F:
            f=list(f)[::-1] if flip else list(f)
            g['f'].append([i+g['n'] for i in f]); g['s'].append(smooth)
            if UV is not None: g['uv']+= [tuple(UV[i]) for i in f]
            else:
                p=V[f]; n=np.zeros(3)
                for i in range(len(f)): a,b=p[i],p[(i+1)%len(f)]; n+=np.cross(a,b)
                k=int(np.argmax(np.abs(n))); ax=((1,2),(0,2),(0,1))[k]; q=W[f] if False else p
                g['uv']+= [(q[i][ax[0]],q[i][ax[1]]) for i in range(len(f))]
        g['v'].append(W); g['n']+=len(V)
    # ---- primitives -------------------------------------------------
    def box(s,key,x0,y0,z0,x1,y1,z1,bev=0.0,skip=''):
        x0,x1=min(x0,x1),max(x0,x1);y0,y1=min(y0,y1),max(y0,y1);z0,z1=min(z0,z1),max(z0,z1)
        if bev>0:
            with s.at((x0+x1)/2,(y0+y1)/2,(z0+z1)/2): return s.rbox(key,x1-x0,y1-y0,z1-z0,bev,2 if bev<.02 else 3,0,smooth=True)
        V=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        F={'b':(0,3,2,1),'t':(4,5,6,7),'s':(0,1,5,4),'n':(2,3,7,6),'w':(3,0,4,7),'e':(1,2,6,5)}
        s.add(key,V,[f for k,f in F.items() if k not in skip])
    def rbox(s,key,sx,sy,sz,r,seg=3,bulge=0.0,div=0,smooth=True,noise=None):
        """rounded box centred on the origin; bulge puffs the faces like an upholstered cushion"""
        h=np.array([sx,sy,sz])/2; r=min(r,h.min()*.999)
        def axis(hh):
            a=[-hh+r*(1-math.cos(math.pi/2*i/seg)) for i in range(seg+1)]; n=max(1,div)
            mid=list(np.linspace(-hh+r,hh-r,n+1))[1:-1]; return a+mid+[-q for q in a[::-1]]
        A=[axis(q) for q in h]; V=[];F=[];UV=[];idx={}
        def vid(p,uv):
            V.append(p);UV.append(uv);return len(V)-1
        for ax in range(3):
            u,v=[i for i in range(3) if i!=ax]
            for sg in(-1,1):
                nu,nv=len(A[u]),len(A[v]); base=len(V)
                for i in range(nu):
                    for j in range(nv):
                        p=np.zeros(3); p[ax]=sg*h[ax]; p[u]=A[u][i]; p[v]=A[v][j]
                        c=np.clip(p,-h+r,h-r); d=p-c; L=np.linalg.norm(d); q=c+d/L*r if L>1e-9 else p.copy()
                        if bulge:
                            k=(1-(p[u]/h[u])**2)*(1-(p[v]/h[v])**2); q[ax]+=sg*bulge*max(k,0)**.6
                        if noise is not None: q=noise(q)
                        V.append(q); UV.append((A[u][i],A[v][j]))
                for i in range(nu-1):
                    for j in range(nv-1):
                        a=base+i*nv+j; f=(a,a+nv,a+nv+1,a+1)
                        good=(sg>0)==(ax!=1); F.append(f if good else f[::-1])
        s.add(key,V,F,UV,smooth)
    def prism(s,key,P,z0,z1,top=True,bot=True,side=True,topkey=None,botkey=None,smooth=False):
        P=np.asarray(P,float); n=len(P); L=np.r_[0,np.cumsum(np.linalg.norm(np.roll(P,-1,0)-P,axis=1))]
        if side:
            Q=np.vstack([P,P[:1]]); V=np.vstack([np.c_[Q,np.full(n+1,z0)],np.c_[Q,np.full(n+1,z1)]]); UV=np.vstack([np.c_[L,np.full(n+1,z0)],np.c_[L,np.full(n+1,z1)]])
            s.add(key,V,[(i,i+1,i+n+2,i+n+1) for i in range(n)],UV,smooth)
        if top: s.poly(topkey or key,P,z1,True)
        if bot: s.poly(botkey or key,P,z0,False)
    def poly(s,key,P,z,up=True,holes=()):
        from mathutils.geometry import tessellate_polygon
        loops=[P]+list(holes); allp=np.vstack(loops); tris=tessellate_polygon([[Vector((p[0],p[1],0)) for p in l] for l in loops])
        F=[]
        for t in tris:
            a,b,c=[allp[i] for i in t]; ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
            if abs(ar)<1e-9: continue
            F.append(tuple(t) if (ar>0)==up else tuple(t)[::-1])
        s.add(key,np.c_[allp,np.full(len(allp),z)],F,allp)
    def sweep(s,key,path,prof,closed=False,pclosed=True,smooth=True,uvscale=1):
        """profile (outward, up) swept along a plan curve (x,y[,z])"""
        path=np.asarray(path,float); P=path[:,:2]; Z=path[:,2] if path.shape[1]>2 else np.zeros(len(P)); N=normals2(P,closed); prof=np.asarray(prof,float)
        n,m=len(P),len(prof); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([P,P[:1]]),axis=0),axis=1))]; pl=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([prof,prof[:1]]),axis=0),axis=1))]
        ni=n+1 if closed else n; mi=m+1 if pclosed else m; V=[];UV=[]
        for i in range(ni):
            a=i%n
            for j in range(mi):
                b=j%m; o,u=prof[b]; V.append((P[a][0]+N[a][0]*o,P[a][1]+N[a][1]*o,Z[a]+u)); UV.append((L[i]*uvscale,pl[j]*uvscale))
        F=[(i*mi+j,(i+1)*mi+j,(i+1)*mi+j+1,i*mi+j+1) for i in range(ni-1) for j in range(mi-1)]
        s.add(key,V,F,UV,smooth)
        if not closed and pclosed:
            for e in(0,ni-1):
                f=[e*mi+j for j in range(m)]; s.add(key,[V[i] for i in f],[tuple(range(m)) if e else tuple(range(m))[::-1]],[UV[i] for i in f])
    def tube(s,key,pts,r,n=8,cap=True):
        pts=[Vector(p) for p in pts]; V=[];UV=[];F=[]; L=0; up=Vector((0,0,1)); pu=None
        for i,p in enumerate(pts):
            t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
            if pu is None: a=t.cross(up if abs(t.z)<.95 else Vector((1,0,0))).normalized()
            else: a=(pu-t*pu.dot(t)).normalized()
            pu=a; b=t.cross(a); L+= (p-pts[i-1]).length if i else 0; rr=r[i] if isinstance(r,(list,tuple)) else r
            for k in range(n+1):
                q=2*math.pi*k/n; V.append(p+(a*math.cos(q)+b*math.sin(q))*rr); UV.append((q*rr,L))
        for i in range(len(pts)-1):
            for k in range(n): A=i*(n+1)+k; F.append((A,A+1,A+n+2,A+n+1))
        s.add(key,V,F,UV,True)
        if cap:
            for e in(0,len(pts)-1):
                q=[V[e*(n+1)+k] for k in range(n)]; s.add(key,q,[tuple(range(n))[::-1] if e==0 else tuple(range(n))])
    def lathe(s,key,prof,n=32,sx=1,sy=1,smooth=True):
        """profile of (radius, z) from bottom outside to top"""
        pl=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.asarray(prof,float),axis=0),axis=1))]; m=len(prof); V=[];UV=[];F=[]
        for i in range(n+1):
            a=2*math.pi*i/n
            for j,(r,z) in enumerate(prof): V.append((r*math.cos(a)*sx,r*math.sin(a)*sy,z)); UV.append((a*max(p[0] for p in prof),pl[j]))
        for i in range(n):
            for j in range(m-1):
                a=i*m+j; q=[a,a+m,a+m+1,a+1]
                if prof[j][0]<1e-6: q=[a,a+m+1,a+1]
                elif prof[j+1][0]<1e-6: q=[a,a+m,a+1]
                F.append(tuple(q))
        s.add(key,V,F,UV,smooth)
    def pillow(s,key,w,h,t,n=14,seed=0):
        """soft square cushion lying in the XY plane"""
        V=[];UV=[];F=[]; r=np.random.default_rng(seed); ph=r.uniform(0,6.28,4)
        for sg in(1,-1):
            b=len(V)
            for i in range(n+1):
                for j in range(n+1):
                    u,v=-1+2*i/n,-1+2*j/n; k=max(0,(1-abs(u)**2.6)*(1-abs(v)**2.6)); pin=1-.07*(1-abs(u))**1*abs(v)**4; pin2=1-.07*(1-abs(v))*abs(u)**4
                    z=t/2*k**.42*(1+.05*math.sin(5*u+ph[0])*math.sin(4*v+ph[1])); V.append((u*w/2*pin2,v*h/2*pin,sg*z)); UV.append((u*w/2,v*h/2))
            for i in range(n):
                for j in range(n):
                    a=b+i*(n+1)+j; f=(a,a+n+1,a+n+2,a+1); F.append(f if sg>0 else f[::-1])
        s.add(key,V,F,UV,True)
    def curtain(s,key,P,z0,z1,amp=.055,wl=.16,seed=0):
        """pleated curtain along an open plan curve"""
        P=resample(np.asarray(P,float),wl/6,False); N=normals2(P,False); r=np.random.default_rng(seed); n=len(P); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
        ph=np.cumsum(r.normal(0,.10,n)); a=1+.35*np.interp(L,np.linspace(0,L[-1]+.01,12),r.normal(0,1,12)); V=[];UV=[];F=[]; zs=[z0,z0+.35*(z1-z0),z0+.75*(z1-z0),z1]
        for j,z in enumerate(zs):
            f=[1.25,1.05,.95,.75][j]; o=amp*a*f*np.sin(L*2*math.pi/wl+ph)
            for i in range(n): V.append((P[i][0]+N[i][0]*o[i],P[i][1]+N[i][1]*o[i],z)); UV.append((L[i],z))
        for j in range(3):
            for i in range(n-1): A=j*n+i; F.append((A,A+1,A+n+1,A+n))
        s.add(key,V,F,UV,True)
    # ---- output ------------------------------------------------------
    def build(s,coll=None,prefix=''):
        obs={}
        for key,g in s.d.items():
            nm=prefix+key; me=bpy.data.meshes.new(nm); V=np.vstack(g['v']); me.from_pydata(V.tolist(),[],g['f'])
            ul=me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv',np.array(g['uv'],np.float32).ravel())
            me.polygons.foreach_set('use_smooth',g['s']); mn=key.split('__')[-1]
            m=bpy.data.materials.get(mn) or bpy.data.materials.new(mn); me.materials.append(m); me.validate(); me.update()
            o=bpy.data.objects.new(nm,me); (coll or bpy.context.scene.collection).objects.link(o); obs[key]=o
        return obs

def arc(cx,cy,r,a0,a1,n): return np.array([(cx+r*math.cos(math.radians(a0+(a1-a0)*i/n)),cy+r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)])
def circle(cx,cy,r,n=48,ry=None): return np.array([(cx+r*math.cos(2*math.pi*i/n),cy+(ry or r)*math.sin(2*math.pi*i/n)) for i in range(n)])
def outline_between(o,a0,a1,step=.12,hx=HX,hy=HY,r=RC):
    """piece of the floor outline (offset o) between two compass-style angles in degrees, measured from +x counter clockwise"""
    P=resample(offset(rrect(hx,hy,r,24),o),step); A=np.degrees(np.arctan2(P[:,1],P[:,0]))%360; a0%=360; a1%=360
    k=(A>=a0)&(A<=a1) if a0<a1 else (A>=a0)|(A<=a1); idx=np.where(k)[0]
    if a0>a1: s=np.where(np.diff(idx)>1)[0]; idx=np.r_[idx[s[0]+1:],idx[:s[0]+1]] if len(s) else idx
    return P[idx]
def export(path,obs,**kw):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',use_selection=True,export_apply=True,**kw)
