"""Simulate the bedding once and store the draped meshes. blender -b --factory-startup -P cloth.py -- <out.npz>"""
import bpy,sys,math,numpy as np
out=sys.argv[-1]; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def obj(n,V,F):
    me=bpy.data.meshes.new(n); me.from_pydata(V,[],F); o=bpy.data.objects.new(n,me); sc.collection.objects.link(o); return o
def grid(n,cx,cy,w,h,nx,ny,z,jit=.004,fold=0):
    r=np.random.default_rng(3); V=[(cx-w/2+w*i/nx+r.normal(0,jit),cy-h/2+h*j/ny+r.normal(0,jit),z+r.normal(0,jit)+fold*math.sin(i*.9+j*.13)) for i in range(nx+1) for j in range(ny+1)]
    F=[(i*(ny+1)+j,(i+1)*(ny+1)+j,(i+1)*(ny+1)+j+1,i*(ny+1)+j+1) for i in range(nx) for j in range(ny)]
    o=obj(n,V,F); o.data.uv_layers.new(name='UVMap'); idx=np.empty(len(o.data.loops),np.int32); o.data.loops.foreach_get('vertex_index',idx); uv=np.array([(w*i/nx,h*j/ny) for i in range(nx+1) for j in range(ny+1)],np.float32); o.data.uv_layers[0].data.foreach_set('uv',uv[idx].ravel()); return o
def coll(x0,y0,z0,x1,y1,z1,bev):
    bpy.ops.mesh.primitive_cube_add(size=1,location=((x0+x1)/2,(y0+y1)/2,(z0+z1)/2)); o=bpy.context.object; o.scale=(x1-x0,y1-y0,z1-z0); bpy.ops.object.transform_apply(location=False,rotation=False)
    b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=4; c=o.modifiers.new('c','COLLISION'); o.collision.thickness_outer=.012; o.collision.cloth_friction=25; return o
# mattress: 1.9 wide (x), 2.1 long (y, head at +y), top at .58
coll(-.95,-1.05,.0,.95,1.05,.58,.07); coll(-3,-3,-.1,3,3,.02,.001)
d=grid('duvet',0,-.30,2.75,1.95,96,72,.66,fold=.006)
def cloth(o,mass,bend,press=0):
    m=o.modifiers.new('cl','CLOTH'); s=m.settings; s.quality=7; s.mass=mass; s.tension_stiffness=22; s.compression_stiffness=22; s.shear_stiffness=8; s.bending_stiffness=bend; s.air_damping=2
    m.collision_settings.distance_min=.012; m.collision_settings.use_self_collision=False; m.collision_settings.collision_quality=3; m.point_cache.frame_end=70; return m
cloth(d,.45,1.6); sc.frame_end=70
for f in range(1,71): sc.frame_set(f)
dg=bpy.context.evaluated_depsgraph_get()
def grab(o):
    e=o.evaluated_get(dg); me=e.to_mesh(); V=np.array([v.co[:] for v in me.vertices]); F=np.array([p.vertices[:] for p in me.polygons]); idx=[l.vertex_index for l in me.loops]; uv=np.zeros((len(V),2));
    for l,i in zip(me.uv_layers[0].data,idx): uv[i]=l.uv[:]
    return V,F,uv
D=grab(d)
# throw blanket falls on the settled duvet
me=bpy.data.meshes.new('dc'); me.from_pydata(D[0].tolist(),[],D[1].tolist()); dc=bpy.data.objects.new('dc',me); sc.collection.objects.link(dc); dc.modifiers.new('c','COLLISION'); dc.collision.thickness_outer=.012; dc.collision.cloth_friction=30
bpy.data.objects.remove(d); sc.frame_set(1)
t=grid('throw',0.05,-.72,2.5,.72,90,28,.70,fold=.004); cloth(t,.3,.7)
for f in range(1,61): sc.frame_set(f)
dg=bpy.context.evaluated_depsgraph_get(); T=grab(t)
np.savez(out,dv=D[0],df=D[1],du=D[2],tv=T[0],tf=T[1],tu=T[2]); print('CLOTH ok',D[0].min(0),D[0].max(0),T[0].min(0),T[0].max(0))
