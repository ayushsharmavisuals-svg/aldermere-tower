"""Procedural stone, artwork, terrain masks and cloud map. usage: make_textures.py <raw> <out>"""
import sys,os,math,numpy as np,cv2,json
raw,out=sys.argv[1:3]; os.makedirs(out,exist_ok=True)
rng=np.random.default_rng(11)

def noise(n,f,seed,oct=5,gain=.5):
    """tileable fractal value-gradient noise in [-1,1]"""
    r=np.random.default_rng(seed); o=np.zeros((n,n),np.float32); a=1;tot=0
    y,x=np.mgrid[0:n,0:n].astype(np.float32)/n
    for k in range(oct):
        F=int(f*2**k)
        if F>n//2: break
        g=r.uniform(0,2*math.pi,(F,F)); gx,gy=np.cos(g).astype(np.float32),np.sin(g).astype(np.float32)
        X=x*F;Y=y*F;x0=X.astype(int);y0=Y.astype(int);fx=X-x0;fy=Y-y0
        def d(i,j):
            a_=(y0+j)%F;b_=(x0+i)%F; return gx[a_,b_]*(fx-i)+gy[a_,b_]*(fy-j)
        u=fx**3*(fx*(fx*6-15)+10);v=fy**3*(fy*(fy*6-15)+10)
        o+=a*1.5*((d(0,0)*(1-u)+d(1,0)*u)*(1-v)+(d(0,1)*(1-u)+d(1,1)*u)*v); tot+=a; a*=gain
    return o/tot
def warp(img,dx,dy):
    n=img.shape[0]; y,x=np.mgrid[0:n,0:n].astype(np.float32)
    return cv2.remap(img,(x+dx*n)%n,(y+dy*n)%n,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
def veins(n,f,seed,w,sharp,wamp=.09):
    b=noise(n,f,seed,4); wx,wy=noise(n,3,seed+1,5),noise(n,3,seed+2,5); b=warp(b,wx*wamp,wy*wamp)
    return np.clip(1-np.abs(b)/w,0,1)**sharp
mix=lambda a,b,t:a+(b-a)*t[...,None]
c=lambda *v:np.array(v,np.float32)
def save(name,rgb,q=92): cv2.imwrite(f'{out}/{name}.jpg',(np.clip(rgb[...,::-1],0,1)*255+.5).astype(np.uint8),[1,q])
N=1024
# pale travertine-marble floor, large format tiles come from the shader joints
b=mix(c(.80,.75,.68),c(.87,.835,.775),.5+.5*noise(N,2,1,5)); b=mix(b,c(.70,.63,.54),.34*veins(N,2,5,.10,2.2)); b=mix(b,c(.93,.90,.86),.5*veins(N,3,9,.06,2)); b+=.012*noise(N,64,12,3)[...,None]; save('stone_pale',b)
b=mix(c(.88,.86,.83),c(.94,.93,.915),.5+.5*noise(N,2,21,5)); b=mix(b,c(.52,.47,.42),.55*veins(N,2,25,.045,1.6,.14)); b=mix(b,c(.66,.60,.52),.4*veins(N,3,29,.05,1.8,.12)); save('marble_white',b)
b=mix(c(.012,.075,.058),c(.03,.15,.115),.5+.5*noise(N,3,31,6)); b=mix(b,c(.42,.60,.52),.5*veins(N,3,35,.03,1.5,.16)); b=mix(b,c(.10,.30,.23),.7*veins(N,4,39,.09,1.5,.13)); save('marble_green',b)
b=mix(c(.96,.80,.56),c(.93,.62,.33),np.clip(.5+.8*noise(N,2,41,5),0,1)); b=mix(b,c(.62,.29,.10),.75*veins(N,2,45,.05,1.4,.2)); b=mix(b,c(1,.93,.78),.7*veins(N,2,49,.10,1.5,.2)); save('onyx',b)
b=mix(c(.86,.78,.68),c(.93,.88,.81),np.clip(.5+.7*noise(N,2,61,5),0,1)); b=mix(b,c(.70,.52,.38),.42*veins(N,2,65,.035,1.5,.2)); b=mix(b,c(.96,.91,.84),.6*veins(N,2,69,.1,1.7,.2)); save('marble_rose',b)
b=mix(c(.05,.047,.045),c(.10,.095,.09),.5+.5*noise(N,3,71,6)); b=mix(b,c(.55,.50,.44),.45*veins(N,3,75,.02,1.4,.15)); save('marble_dark',b)
# rug: woven, soft pattern
y,x=np.mgrid[0:N,0:N]; w=.5+.5*np.sin(x*2*math.pi/8)*np.sin(y*2*math.pi/8); b=mix(c(.72,.67,.60),c(.80,.76,.70),w.astype(np.float32)); b*=1+.10*noise(N,8,81,4)[...,None]; save('rug_pale',b)
b=mix(c(.17,.15,.14),c(.23,.21,.19),w.astype(np.float32)); b=mix(b,c(.36,.32,.28),.35*veins(N,4,85,.05,1.5,.1)); save('rug_dark',b)

# ---- original artwork ----
def art(name,W,H,bg,strokes,seed,gold=None):
    r=np.random.default_rng(seed); S=1024; im=np.zeros((S,S,3),np.float32)+c(*bg); nn=noise(S,4,seed,6); fine=noise(S,48,seed+1,3); streak=cv2.blur(rng.normal(0,1,(S,S)).astype(np.float32),(61,1))*5
    yy,xx=np.mgrid[0:S,0:S].astype(np.float32)/S
    for col,(cx,cy,sx,sy,rot,al) in strokes:
        X=(xx-cx)*math.cos(rot)+(yy-cy)*math.sin(rot); Y=-(xx-cx)*math.sin(rot)+(yy-cy)*math.cos(rot)
        d=np.maximum(abs(X)/sx,abs(Y)/sy)+.22*nn+.10*streak; m=np.clip((1.02-d)*9,0,1)*al*np.clip(.86+.3*streak,0,1); im=mix(im,c(*col)*(1+.0),m)
    if gold:
        g=veins(S,2,seed+7,.03,1.2,.25); im=mix(im,c(*gold),g*.85)
    im*=1+.10*fine[...,None]+.07*streak[...,None]; im=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA); save(name,im)
r=np.random.default_rng(5)
pal=[(.72,.45,.28),(.42,.16,.09),(.86,.76,.63),(.60,.55,.50),(.28,.20,.17),(.80,.58,.42)]
art('art_strata',1024,512,(.70,.60,.50),[(pal[i%6],(r.uniform(.1,.9),.06+i*.041,r.uniform(.12,.42),.028,r.uniform(-.03,.03),.95)) for i in range(23)],101)
art('art_ember',512,512,(.62,.20,.04),[((.83,.36,.07),(.5,.36,.40,.17,.02,.9)),((.16,.07,.045),(.5,.70,.38,.13,-.02,.92)),((.92,.63,.28),(.48,.52,.36,.022,0,.8))],111)
art('art_forest',1024,512,(.018,.075,.062),[((.03,.13,.10),(.3,.5,.22,.36,.1,.8)),((.72,.50,.12),(.52,.48,.13,.045,.08,.95)),((.78,.58,.18),(.66,.42,.09,.03,-.1,.95)),((.62,.42,.09),(.40,.56,.08,.028,.05,.9))],121)
art('art_blush',768,512,(.86,.77,.72),[((.70,.38,.34),(.40,.45,.30,.09,.25,.75)),((.30,.17,.19),(.62,.58,.24,.05,-.2,.8)),((.93,.86,.82),(.55,.32,.32,.07,.1,.8))],131)
art('art_ink',512,640,(.84,.82,.78),[((.10,.10,.10),(.45,.46,.20,.24,.35,.85)),((.55,.54,.52),(.6,.62,.24,.10,-.3,.7))],141)

# ---- terrain mask, 3000 m square centred on the tower. x east, y south (image down) ----
T=2048; ext=3000.; yy,xx=np.mgrid[0:T,0:T].astype(np.float32); X=(xx+.5)/T*ext-ext/2; Z=(yy+.5)/T*ext-ext/2
def cr(pts,n=40,closed=False):
    p=[np.array(q,float) for q in pts]; o=[]
    if closed: p=[p[-1]]+p+[p[0],p[1]]
    else: p=[2*p[0]-p[1]]+p+[2*p[-1]-p[-2]]
    for i in range(1,len(p)-2):
        for t in np.linspace(0,1,n,endpoint=False):
            a,b_,c_,d=p[i-1:i+3]; o.append(.5*((2*b_)+(-a+c_)*t+(2*a-5*b_+4*c_-d)*t*t+(-a+3*b_-3*c_+d)*t**3))
    if not closed: o.append(p[-2])
    return np.array(o)
def px(p): return ((np.asarray(p)+ext/2)/ext*T*16).astype(np.int32)
def dist(lines,polys=()):
    m=np.full((T,T),255,np.uint8)
    for l,cl in lines: cv2.polylines(m,[px(l)],cl,0,1,cv2.LINE_8,4)
    for l in polys: cv2.fillPoly(m,[px(l)],0,cv2.LINE_8,4)
    return cv2.distanceTransform(m,cv2.DIST_L2,5)*ext/T
# river north of the tower, bay further to the east, a pond to the west
river=cr([(-1500,-420),(-1050,-330),(-640,-300),(-250,-262),(120,-285),(520,-330),(900,-300),(1500,-380)])
rw=34+16*np.sin(X/170)+9*np.sin(X/61+1); dr=dist([(river,False)]); water=dr-rw
ponds=[cr([(-330,120),(-250,90),(-205,140),(-240,205),(-320,200)],20,True),cr([(420,60),(500,30),(560,90),(520,160),(440,140)],20,True),cr([(210,560),(300,520),(380,580),(330,660),(230,640)],20,True),cr([(-620,520),(-520,470),(-430,540),(-500,640),(-600,620)],20,True)]
for q in ponds:
    d=dist([],[q]); water=np.minimum(water,d-4)
# avenue runs west-east south of the arrival court, second road going north-east
avenue=[(-1500,190),(-900,176),(-400,150),(-120,132),(120,126),(420,150),(900,235),(1500,330)]
road2=[(640,185),(690,40),(720,-180),(760,-420),(900,-760),(1100,-1500)]
drive_in=[(-120,132),(-86,121),(-60,104),(-42,88),(-26,74)]; drive_out=[(120,126),(92,117),(66,103),(44,88),(26,74)]
A=cr(avenue);R2=cr(road2);DI=cr(drive_in);DO=cr(drive_out)
road=np.minimum(dist([(A,False)])-8.5,dist([(R2,False)])-6.5)
paths=[cr([(-180,-60),(-120,-120),(-40,-150),(60,-140),(150,-90),(170,0),(130,70)]),cr([(-180,-60),(-300,-20),(-420,40),(-520,150)]),cr([(170,0),(300,-60),(430,-120),(560,-100)]),cr([(130,220),(180,330),(300,420),(330,500)]),cr([(-100,210),(-200,320),(-330,390),(-480,420)])]
path=dist([(q,False) for q in paths])-1.6
# fairways, greens, bunkers
fair=[cr(q) for q in ([(-420,-180),(-300,-120),(-190,-150),(-90,-200)],[(140,-190),(260,-140),(380,-190),(520,-210)],[(-480,280),(-330,280),(-200,250),(-90,300)],[(120,330),(240,270),(400,300),(560,380)],[(230,-20),(330,30),(360,120),(330,220)],[(-420,-20),(-480,90),(-460,220)],[(-150,430),(0,480),(130,440)],[(620,-60),(760,60),(880,40)],[(-900,-120),(-760,-60),(-620,-120)],[(-300,-480),(0,-520),(300,-500)],[(-1000,300),(-820,400),(-700,340)])]
fd=dist([(q,False) for q in fair]); fw=22+7*np.sin(X/47)+6*np.cos(Z/39); fairm=fd-fw
r=np.random.default_rng(9); bunk=np.full((T,T),1e3,np.float32); bl=[]
for q in fair:
    for e in(0.03,.97,.62):
        i=int(e*(len(q)-1)); t=q[min(i+1,len(q)-1)]-q[i-1]; nrm=np.array([-t[1],t[0]])/(np.linalg.norm(t)+1e-6)
        for s in(-1,1):
            if r.random()<.72:
                ctr=q[i]+nrm*s*r.uniform(21,31); a=r.uniform(0,6.28); rx,ry=r.uniform(7,13),r.uniform(4,7)
                u=(X-ctr[0])*math.cos(a)+(Z-ctr[1])*math.sin(a); v=-(X-ctr[0])*math.sin(a)+(Z-ctr[1])*math.cos(a)
                bunk=np.minimum(bunk,(np.sqrt((u/rx)**2+(v/ry)**2)-1+.22*np.sin(np.arctan2(v,u)*3+a))*ry); bl.append(ctr.tolist())
green=np.full((T,T),1e3,np.float32); flags=[]
for q in fair: g=q[-1]; green=np.minimum(green,np.hypot(X-g[0],Z-g[1])-13); flags.append(g.tolist())
bunk[(water<6)|(road<4)]=50
sm=lambda d,w=1.2: np.clip(.5-d/w/2,0,1)
SD=lambda d: np.clip(d/40*127+128,0,255).astype(np.uint8)   # +-40 m signed distance in 8 bit
cv2.imwrite(f'{out}/terrain_a.png',np.dstack([SD(path*4),SD(road),SD(water)]))       # R water G road B path(x4)
cv2.imwrite(f'{out}/terrain_b.png',np.dstack([SD(green),SD(bunk*2),SD(fairm)]))      # R fairway G bunker(x2) B green
# ---- tree scatter ----
wood=noise(1024,5,201,4);
def at(m,p):
    i=np.clip(((p+ext/2)/ext*m.shape[0]).astype(int),0,m.shape[0]-1); return m[i[:,1],i[:,0]]
P=r.uniform(-ext/2,ext/2,(60000,2)); rad=np.hypot(P[:,0],P[:,1])
dens=np.clip((at(wood,P)*2.4+.16),0.03,1); dens=np.where(at(dr,P)<95,np.maximum(dens,.45),dens); dens=np.where(rad>1000,np.maximum(dens*1.6,.16),dens)
ok=(at(water,P)>5)&(at(road,P)>7)&(at(fairm,P)>3)&(at(bunk,P)>5)&(at(green,P)>8)&(at(path,P)>3)&(r.random(len(P))<dens*.95)
ok&=~((abs(P[:,0])<72)&(P[:,1]>-62)&(P[:,1]<128))
P=P[ok]; keep=[]; cell={}
for p in P:
    k=(int(p[0]//6),int(p[1]//6)); near=any(np.hypot(*(p-q))<5.2 for i in(-1,0,1) for j in(-1,0,1) for q in cell.get((k[0]+i,k[1]+j),[]))
    if not near: cell.setdefault(k,[]).append(p); keep.append(p)
P=np.array(keep); kind=np.where(at(wood,P)>.12,r.choice([0,1,2,3],len(P),p=[.42,.2,.13,.25]),r.choice([0,1,2,3],len(P),p=[.3,.25,.15,.3]))
trees=[[round(float(a),1),round(float(b_),1),int(k),round(float(s),2),round(float(q),2)] for (a,b_),k,s,q in zip(P,kind,r.uniform(.72,1.25,len(P)),r.uniform(0,6.28,len(P)))]
# palms along both sides of the avenue and drives
def along(c_,gap,off,skip=None):
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c_,axis=0),axis=1))]
    for d in np.arange(gap/2,L[-1],gap):
        i=np.searchsorted(L,d)-1; t=(c_[i+1]-c_[i]); t/=np.linalg.norm(t); p=c_[i]+t*(d-L[i])
        for s in off:
            q=p+np.array([-t[1],t[0]])*s
            if skip is None or not skip(q): yield q
for q in along(A,17,(-12.5,12.5),lambda q:abs(q[0]-(-112))<16 or abs(q[0]-112)<16): trees.append([round(q[0],1),round(q[1],1),4,round(float(r.uniform(.8,1.05)),2),round(float(r.uniform(0,6.28)),2)])
for q in along(R2,20,(-10,10),lambda q:q[1]>165 or at(water,np.array([q]))[0]<4): trees.append([round(q[0],1),round(q[1],1),4,round(float(r.uniform(.8,1.05)),2),round(float(r.uniform(0,6.28)),2)])
# occupancy for the far tree shadows
occ=np.zeros((T,T),np.float32)
for a,b_,k,s,_ in trees: cv2.circle(occ,(int((a+ext/2)/ext*T),int((b_+ext/2)/ext*T)),max(1,int(round((3.0 if k==4 else 5.2)*s/ext*T))),1,-1)
cv2.imwrite(f'{out}/terrain_c.png',(np.dstack([.5+.5*noise(T,6,301,6),.5+.5*wood.repeat(2,0).repeat(2,1),cv2.GaussianBlur(occ,(0,0),.8)])*255).clip(0,255).astype(np.uint8)) # R trees G wood B noise
json.dump({'trees':trees,'avenue':A[::4].round(1).tolist(),'road2':R2[::4].round(1).tolist(),'driveIn':DI[::3].round(2).tolist(),'driveOut':DO[::3].round(2).tolist(),'flags':flags},open(f'{out}/terrain.json','w'))
print('trees',len(trees))

# ---- photographic clouds separated from the sky: R opacity, G brightness ----
h=cv2.imread(f'{raw}/hdri/kloofendal_48d_partly_cloudy_puresky.hdr',-1)[...,::-1].astype(np.float32); h2=cv2.imread(f'{raw}/hdri/qwantani_afternoon_puresky.hdr',-1)[...,::-1].astype(np.float32)
for nm,im in(('a',h),('b',h2)):
    im=im[:im.shape[0]//2+8]; L=im.mean(2); rb=im[...,0]/(im[...,2]+1e-4)
    q=[np.percentile(rb,p) for p in(2,20,50,80,98)]; print('cloud',nm,'r/b pct',np.round(q,3),'lum pct',np.round([np.percentile(L,p) for p in(2,50,98,99.9)],2))
    v=np.clip(im/(im+.6)*1.3,0,1); cv2.imwrite(f'{out}/sky_{nm}_view.jpg',cv2.resize((v[...,::-1]*255).astype(np.uint8),(1024,256)))
