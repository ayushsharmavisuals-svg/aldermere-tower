"""Reduce Poly Haven trees to web LODs and render impostor atlases.
blender -b --factory-startup -P trees.py -- <raw> <out> <species>"""
import bpy,sys,os,math,json,numpy as np
from mathutils import Vector
raw,out,sp=sys.argv[sys.argv.index('--')+1:]
rng=np.random.default_rng(7)
CFG={ # id: (asset, height m, leaf keep L0, leaf keep L1, leaf grow L0,L1, bark tris L0,L1)
 'shade':('jacaranda_tree',13.0,15000,2300,1.35,2.6,9000,700),
 'olive':('island_tree_01',8.5,13000,1900,1.5,3.0,9000,700),
 'spread':('island_tree_02',8.0,12000,1800,1.45,2.9,9000,700),
 'airy':('tree_small_02',10.5,11000,1800,1.45,2.8,7000,600),
 'palm':(None,10.5,0,0,0,0,0,0)}
asset,H,k0,k1,g0,g1,b0,b1=CFG[sp]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene

def mat_leaf(name,img):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=img
    nt.links.new(t.outputs[0],b.inputs['Base Color']); nt.links.new(t.outputs[1],b.inputs['Alpha']); b.inputs['Roughness'].default_value=.75
    return m
def mat_bark(name,img):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=img; nt.links.new(t.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.9
    return m
def mesh(name,co,faces,uv,mat,normals=None):
    me=bpy.data.meshes.new(name); me.from_pydata(co.tolist(),[],faces.tolist()); 
    ul=me.uv_layers.new(name='UVMap'); idx=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',idx); ul.data.foreach_set('uv',uv[idx].astype(np.float32).ravel())
    me.materials.append(mat); me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool)); me.update()
    if normals is not None: me.normals_split_custom_set_from_vertices(normals.tolist())
    o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); return o

if asset:
    bpy.ops.import_scene.gltf(filepath=f'{raw}/models/{asset}/{asset}.gltf')
    o=[o for o in sc.objects if o.type=='MESH'][0]; me=o.data
    nf=len(me.polygons); mi=np.empty(nf,np.int32); me.polygons.foreach_get('material_index',mi)
    tri=np.empty(nf*3,np.int32); me.loops.foreach_get('vertex_index',tri); tri=tri.reshape(-1,3)
    co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3).astype(np.float64)
    M=np.array(o.matrix_world); co=co@M[:3,:3].T+M[:3,3]
    uvl=np.empty(nf*6,np.float32); me.uv_layers[0].data.foreach_get('uv',uvl); uvl=uvl.reshape(-1,3,2).astype(np.float64)
    S=H/co[:,2].max(); co*=S
    lm=[i for i,m in enumerate(me.materials) if 'leaves' in m.name][0]
    leafimg=[n.image for n in me.materials[lm].node_tree.nodes if n.type=='TEX_IMAGE' and 'diff' in n.image.name][0]
    trunk=[m for m in me.materials if 'leaves' not in m.name and 'branch' not in m.name][0]
    barkimg=[n.image for n in trunk.node_tree.nodes if n.type=='TEX_IMAGE' and 'diff' in n.image.name][0]
    # --- leaves: connected islands -> one oriented card each
    f=tri[mi==lm]; fuv=uvl[mi==lm]
    key=np.round(co/S*20000).astype(np.int64); _,inv=np.unique(key[:,0]*73856093^key[:,1]*19349663^key[:,2]*83492791,return_inverse=True)
    g=inv[f]; lab=np.arange(inv.max()+1)
    for it in range(400):
        a=lab[g].min(1); new=lab.copy()
        for c in range(3): np.minimum.at(new,g[:,c],a)
        new=new[new]
        if (new==lab).all(): break
        lab=new
    u,fl=np.unique(lab[g[:,0]],return_inverse=True); n=len(u)
    I=np.repeat(fl,3); P=co[f].reshape(-1,3); U=fuv.reshape(-1,2)
    cnt=np.bincount(I,minlength=n).astype(float)
    mean=lambda x: np.stack([np.bincount(I,x[:,c],n)/cnt for c in range(x.shape[1])],1)
    Pm=mean(P); Um=mean(U); dU=U-Um[I]; dP=P-Pm[I]
    C=np.zeros((n,2,2)); X=np.zeros((n,2,3))
    for i in range(2):
        for j in range(2): C[:,i,j]=np.bincount(I,dU[:,i]*dU[:,j],n)
        for j in range(3): X[:,i,j]=np.bincount(I,dU[:,i]*dP[:,j],n)
    C[:,0,0]+=1e-12; C[:,1,1]+=1e-12
    J=np.linalg.solve(C,X)            # dPos/dUV
    lo=np.full((n,2),1e9); hi=-lo
    for c in range(2): np.minimum.at(lo[:,c],I,U[:,c]); np.maximum.at(hi[:,c],I,U[:,c])
    ctr=np.array([0,0,(Pm[:,2].min()*.55+Pm[:,2].max()*.45)]); ext=np.abs(Pm-ctr).max(0)
    def cards(keep,grow):
        sel=rng.permutation(n)[:min(keep,n)]
        cs=np.array([[0,0],[1,0],[1,1],[0,1]],float)
        uv=lo[sel][:,None]+(hi-lo)[sel][:,None]*cs[None]
        d=uv-Um[sel][:,None]
        pos=Pm[sel][:,None]+np.einsum('nki,nij->nkj',d,J[sel])*grow
        v=pos.reshape(-1,3); N=(Pm[sel]-ctr)/ext; N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
        fn=np.cross(pos[:,1]-pos[:,0],pos[:,3]-pos[:,0]); fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-9
        fn*=np.sign((fn*N).sum(1,keepdims=True)+1e-9); N=.7*N+.3*fn+np.array([0,0,.12]); N/=np.linalg.norm(N,axis=1,keepdims=True)
        return v,np.arange(len(v)).reshape(-1,4),uv.reshape(-1,2),np.repeat(N,4,0)
    ml=mat_leaf('leaf_'+sp,leafimg); mb=mat_bark('bark_'+sp,barkimg)
    L0=mesh('L0_leaf',*cards(k0,g0)[:3],ml,None); L1=None
    bpy.data.objects.remove(L0)
    def mk(nm,k,gr):
        v,fa,uv,N=cards(k,gr); return mesh(nm,v,fa,uv,ml,N)
    L0=mk('L0_leaf',k0,g0); L1=mk('L1_leaf',k1,g1)
    # --- bark
    bf=tri[mi!=lm]; bu=uvl[mi!=lm]
    # drop the thinnest twigs first: keep largest islands via coarse vertex usage
    v,ix=np.unique(bf,return_inverse=True); ix=ix.reshape(-1,3)
    vu=np.zeros((len(v),2)); vu[ix.ravel()]=bu.reshape(-1,2)
    bl=np.arange(inv.max()+1); bg=inv[bf]
    for it in range(600):
        a=bl[bg].min(1); nw=bl.copy()
        for c in range(3): np.minimum.at(nw,bg[:,c],a)
        nw=nw[nw]
        if (nw==bl).all(): break
        bl=nw
    _,bi=np.unique(bl[bg[:,0]],return_inverse=True); nb=bi.max()+1
    bL=np.full((nb,3),1e9); bH=-bL; q=co[bf].reshape(-1,3); qi=np.repeat(bi,3)
    for c in range(3): np.minimum.at(bL[:,c],qi,q[:,c]); np.maximum.at(bH[:,c],qi,q[:,c])
    order=np.argsort(-np.linalg.norm(bH-bL,axis=1)); rank=np.empty(nb,int); rank[order]=np.arange(nb)
    for nm,t,kp in(('L0_bark',b0,260 if sp=='shade' else 700),('L1_bark',b1,40)):
        ii=ix[rank[bi]<kp]; vv,jx=np.unique(ii,return_inverse=True); c=mesh(nm,co[v][vv],jx.reshape(-1,3),vu[vv],mb)
        if sp=='shade':    # this trunk is many loose shells: fuse it, then lay simple bark UVs
            r=c.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=.05 if nm=='L0_bark' else .10; bpy.context.view_layer.objects.active=c; bpy.ops.object.modifier_apply(modifier='r')
            if not c.data.uv_layers: c.data.uv_layers.new(name='UVMap')
            for p in c.data.polygons:
                p.use_smooth=True; k=0 if abs(p.normal.y)>abs(p.normal.x) else 1
                for li in p.loop_indices: q=c.data.vertices[c.data.loops[li].vertex_index].co; c.data.uv_layers[0].data[li].uv=(q[k]*.8,q.z*.4)
            ii=np.zeros(sum(len(p.vertices)-2 for p in c.data.polygons)); print('remeshed',len(ii))
        w=c.modifiers.new('w','WELD'); w.merge_threshold=.002; bpy.context.view_layer.objects.active=c; bpy.ops.object.modifier_apply(modifier='w'); m=c.modifiers.new('d','DECIMATE'); m.ratio=min(1,t/len(ii)); bpy.context.view_layer.objects.active=c; c.select_set(True)
        bpy.ops.object.modifier_apply(modifier='d'); c.select_set(False)
    bpy.data.objects.remove(o)
else:
    # date palm, built from scratch
    W,Hh=256,1024; import random; random.seed(3)
    A=np.zeros((Hh,W,4),np.float32); A[...,0]=.16; A[...,1]=.22; A[...,2]=.07
    yy=np.arange(Hh)[:,None]; xx=np.arange(W)[None]
    def seg(x0,y0,x1,y1,w0,w1,col):
        L=math.hypot(x1-x0,y1-y0); tx,ty=(x1-x0)/L,(y1-y0)/L
        r=int(max(w0,w1))+2; X0,X1=max(0,int(min(x0,x1))-r),min(W,int(max(x0,x1))+r); Y0,Y1=max(0,int(min(y0,y1))-r),min(Hh,int(max(y0,y1))+r)
        a=(xx[:,X0:X1]-x0)*tx+(yy[Y0:Y1]-y0)*ty; b=abs(-(xx[:,X0:X1]-x0)*ty+(yy[Y0:Y1]-y0)*tx); t=np.clip(a/L,0,1)
        k=(a>0)&(a<L)&(b<w0+(w1-w0)*t); A[Y0:Y1,X0:X1][k]=np.array(list(col)+[1])
    for i in range(74):
        t=i/73; y=60+t*930; ln=(118*math.sin(math.pi*min(1,(t*.86+.14)))**.6)
        for sd in(-1,1):
            c=random.uniform(.75,1.15); ang=math.radians(random.uniform(38,52)+t*22)
            seg(128,y,128+sd*ln*math.cos(ang-.25),min(1020,y+ln*math.sin(ang)*.9),4.2,.6,(.17*c,.25*c,.075*c))
    seg(128,0,128,1000,5,1.5,(.30,.30,.13))
    img=bpy.data.images.new('palm_frond',W,Hh,alpha=True); img.pixels.foreach_set((np.dstack([np.power(A[...,:3],1/2.2),A[...,3]])).ravel()); img.filepath_raw=f'{out}/palm_frond.png'; img.file_format='PNG'; img.save(); img.pack()
    bark=bpy.data.images.load(f'{raw}/tex/palm_tree_bark_Diffuse.jpg')
    ml=mat_leaf('leaf_palm',img); mb=mat_bark('bark_palm',bark)
    def fronds(n,seg_):
        V=[];F=[];UV=[];N=[]
        th=H-2.2
        for i in range(n):
            az=i*2.39996; t=i/n; el=math.radians(82-118*t**.85); L=3.6+.5*math.sin(i*7.1); w=.62
            p=np.array([0,0,th+.25*(1-t)]); d=el; pts=[]
            for s_ in range(seg_+1):
                pts.append((p.copy(),d)); p=p+np.array([math.cos(az)*math.cos(d),math.sin(az)*math.cos(d),math.sin(d)])*L/seg_; d-=(1.25-.45*t)/seg_
            sidev=np.array([-math.sin(az),math.cos(az),0])
            for sd in(-1,1):
                b=len(V)
                for s_,(q,d_) in enumerate(pts):
                    up=np.array([-math.cos(az)*math.sin(d_),-math.sin(az)*math.sin(d_),math.cos(d_)])
                    V.append(q); V.append(q+sidev*sd*w*.86+up*w*.42); UV+= [(.5,s_/seg_),(.5+sd*.5,s_/seg_)]
                    nn=up+np.array([math.cos(az),math.sin(az),0])*.35; N+=[nn/np.linalg.norm(nn)]*2
                for s_ in range(seg_): a=b+2*s_; F.append((a,a+1,a+3,a+2) if sd>0 else (a+1,a,a+2,a+3))
        return np.array(V),np.array(F),np.array(UV),np.array(N)
    def trunk(ns,nr):
        V=[];UV=[];F=[]
        for j in range(nr+1):
            t=j/nr; r=.30-.07*t+(.16*math.exp(-t*14)); r*=1+.05*(j%2)
            for i in range(ns+1): a=2*math.pi*i/ns; V.append((r*math.cos(a)+.12*math.sin(t*2),r*math.sin(a),t*(H-2.1)-.1)); UV.append((i/ns*1.5,t*6))
        for j in range(nr):
            for i in range(ns): a=j*(ns+1)+i; F.append((a,a+1,a+ns+2,a+ns+1))
        return np.array(V),np.array(F),np.array(UV)
    for nm,n_,sg,ns,nr in(('L0',54,8,14,26),('L1',30,4,6,4)):
        v,fa,uv,N=fronds(n_,sg); mesh(nm+'_leaf',v,fa,uv,ml,N); v,fa,uv=trunk(ns,nr); mesh(nm+'_bark',v,fa,uv,mb)
for ob in sc.objects: print('LOD',sp,ob.name,sum(len(p.vertices)-2 for p in ob.data.polygons))
for ob in sc.objects: ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=f'{out}/{sp}.glb',export_format='GLB',use_selection=True,export_image_format='AUTO',export_tangents=False)
# --- impostor atlas
sc.render.engine='BLENDER_EEVEE'; sc.eevee.taa_render_samples=16; sc.render.film_transparent=True
sc.view_settings.view_transform='Raw'; sc.render.image_settings.color_mode='RGBA'
for ob in sc.objects: ob.hide_render=ob.name.startswith('L1')
R=256; sc.render.resolution_x=sc.render.resolution_y=R
allv=np.concatenate([np.array([v.co[:] for v in ob.data.vertices]) for ob in sc.objects if not ob.hide_render])
rad=float(np.sqrt((allv[:,:2]**2).sum(1)).max()); H=max(H,float(allv[:,2].max())); size=max(2*rad,H*1.04)*1.02
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=size; cam.data.clip_end=500
def setmode(mode):
    for m in(ml,mb):
        nt=m.node_tree; ou=next(x for x in nt.nodes if x.type=='OUTPUT_MATERIAL'); t=next(x for x in nt.nodes if x.type=='TEX_IMAGE')
        if t.image: t.image.colorspace_settings.name='Non-Color'
        em=nt.nodes.new('ShaderNodeEmission')
        if mode=='col': nt.links.new(t.outputs[0],em.inputs[0])
        else:
            ge=nt.nodes.new('ShaderNodeNewGeometry'); vm=nt.nodes.new('ShaderNodeVectorMath'); vm.operation='MULTIPLY_ADD'; vm.inputs[1].default_value=(.5,.5,.5); vm.inputs[2].default_value=(.5,.5,.5)
            nm=nt.nodes.new('ShaderNodeVectorMath'); nm.operation='SCALE'; bf_=nt.nodes.new('ShaderNodeMath'); bf_.operation='MULTIPLY_ADD'; bf_.inputs[1].default_value=-2; bf_.inputs[2].default_value=1
            nt.links.new(ge.outputs['Backfacing'],bf_.inputs[0]); nt.links.new(ge.outputs['Normal'],nm.inputs[0]); nt.links.new(bf_.outputs[0],nm.inputs['Scale'])
            nt.links.new(nm.outputs[0],vm.inputs[0]); nt.links.new(vm.outputs[0],em.inputs[0])
        if m is ml:
            tr=nt.nodes.new('ShaderNodeBsdfTransparent'); mx=nt.nodes.new('ShaderNodeMixShader'); th=nt.nodes.new('ShaderNodeMath'); th.operation='GREATER_THAN'; th.inputs[1].default_value=.4
            nt.links.new(t.outputs[1],th.inputs[0]); nt.links.new(th.outputs[0],mx.inputs[0]); nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(em.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],ou.inputs[0])
        else: nt.links.new(em.outputs[0],ou.inputs[0])
els=[4,32,62]
for mode in('col','nrm'):
    setmode(mode); atlas=np.zeros((3*R,8*R,4),np.float32)
    for e,el in enumerate(els):
        for k in range(8):
            a=k*math.pi/4; E=math.radians(el); d=Vector((math.cos(a)*math.cos(E),math.sin(a)*math.cos(E),math.sin(E)))
            cam.location=Vector((0,0,H/2))+d*100; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
            fp=f'{out}/_{sp}.png'; sc.render.filepath=fp; bpy.ops.render.render(write_still=True)
            im=bpy.data.images.load(fp,check_existing=False); im.colorspace_settings.name='Non-Color'; px=np.empty(R*R*4,np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im)
            atlas[e*R:(e+1)*R,k*R:(k+1)*R]=px.reshape(R,R,4)
    im=bpy.data.images.new('a',8*R,3*R,alpha=True); im.colorspace_settings.name='Non-Color'; im.pixels.foreach_set(atlas.ravel()); im.filepath_raw=f'{out}/{sp}_{mode}.png'; im.file_format='PNG'; im.save()
os.remove(f'{out}/_{sp}.png')
json.dump({'height':H,'size':size,'elev':els},open(f'{out}/{sp}.json','w')); print('DONE',sp,size)
