// Parkland, lake, trees with three levels of detail, and the distant city.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { U, patch, place, GLSL_SKY, LAYER, clamp, smooth, rnd } from './shared.js';
const EXT = 3000, WATER_Y = -1.1;

function readTexture(img) { const c = document.createElement('canvas'); c.width = img.width; c.height = img.height; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0); return x.getImageData(0, 0, c.width, c.height); }
const noise2 = (x, z) => Math.sin(x * .011 + Math.sin(z * .007) * 1.7) * Math.cos(z * .013 + Math.sin(x * .005) * 1.3) * .6 + Math.sin(x * .031 + z * .017) * Math.cos(z * .027 - x * .009) * .28;

export class Land {
  constructor(scene, tex, data) {
    this.scene = scene; this.mask = readTexture(tex.terrain_a.image); this.maskB = readTexture(tex.terrain_b.image); this.group = new THREE.Group(); scene.add(this.group);
    this.terrain(tex); this.water(tex); this.data = data;
  }
  sd(m, ch, x, z) { const W = m.width, u = clamp(((x + EXT / 2) / EXT * W) | 0, 0, W - 1), v = clamp(((z + EXT / 2) / EXT * W) | 0, 0, W - 1); return (m.data[(v * W + u) * 4 + ch] - 128) / 127 * 40; }
  height(x, z) {
    const r = Math.hypot(x, z), inb = Math.abs(x) < EXT / 2 - 4 && Math.abs(z) < EXT / 2 - 4, w = inb ? this.sd(this.mask, 0, x, z) : 40, road = inb ? this.sd(this.mask, 1, x, z) : 40, b = inb ? this.sd(this.maskB, 1, x, z) / 2 : 20;
    const flat = smooth(75, 190, Math.max(Math.abs(x) * .95, Math.abs(z - 25) * .8, r * .75)), rd = smooth(1, 26, road); let h = (noise2(x, z) * 2.6 + .9) * flat * rd + smooth(1300, 5000, r) * 22 * (.5 + .5 * noise2(x * .1, z * .1));
    h = h * smooth(4, 30, w) - (1 - smooth(-7, 5, w)) * 3.2; if (b < 1.2) h -= .75 * smooth(1.2, -2.5, b); return h;
  }
  terrain(tex) {
    // dense near the centre, coarse outside
    const n = 330, V = [], I = [], map = t => { const a = Math.abs(t); return Math.sign(t) * (a < .8 ? a / .8 * a / .8 * 900 + a * 750 : 1500 + Math.pow((a - .8) / .2, 2) * 9500); };
    for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) { const x = map(i / n * 2 - 1), z = map(j / n * 2 - 1); V.push(x, this.height(x, z), z); }
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const a = j * (n + 1) + i; I.push(a, a + n + 1, a + 1, a + 1, a + n + 1, a + n + 2); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(V, 3)); g.setIndex(I); g.computeVertexNormals();
    const m = patch(new THREE.MeshStandardMaterial({ roughness: .95, metalness: 0, envMapIntensity: .9 }), {
      uniforms: { tA: { value: tex.terrain_a }, tB: { value: tex.terrain_b }, tC: { value: tex.terrain_c }, tG: { value: tex.leafy_grass_d }, tG2: { value: tex.sparse_grass_d }, tS: { value: tex.sand_01_d }, tR: { value: tex.clean_asphalt_d } },
      head: 'uniform sampler2D tA,tB,tC,tG,tG2,tS,tR; float gR=.95; vec3 gA=vec3(0.);',
      color: /* glsl */`{ vec2 p=vWP.xz; vec2 q=p/${EXT}.+.5; float inb=step(abs(q.x-.5),.499)*step(abs(q.y-.5),.499); vec3 A=texture2D(tA,q).rgb*2.-1.0039, B=texture2D(tB,q).rgb*2.-1.0039, C=texture2D(tC,q).rgb; if(inb<.5){ A=vec3(1.); B=vec3(1.); C=vec3(0.,texture2D(uNoise,p/2600.).rg); }
        float dW=A.r*40., dR=A.g*40., dP=A.b*10., dF=B.r*40., dB=B.g*20., dG=B.b*40.; float fw=max(length(fwidth(p)),.02); float ds=length(vWP-cameraPosition);
        vec3 n1=texture2D(uNoise,p/61.).rgb, n2=texture2D(uNoise,p/390.).rgb, n3=texture2D(uNoise,p/9.3).rgb;
        vec3 g1=texture2D(tG,p/2.3).rgb, g2=texture2D(tG2,p/3.7).rgb, g3=texture2D(tG,p/17.+.3).rgb; vec3 gr=mix(mix(g1,g3,.35+.4*smoothstep(20.,160.,ds)),g2,smoothstep(.50,.72,n1.r+.10*n3.g)*.55);
        float l=dot(gr,vec3(.33)); vec3 rough=mix(vec3(.125,.140,.036),vec3(.190,.190,.062),n2.g)*(.45+l*2.7)*(.80+.45*n1.g); vec3 lawn=mix(vec3(.135,.185,.034),vec3(.170,.215,.046),n1.r)*(.60+l*2.0);
        float st=sin(dot(p,normalize(vec2(.8,.6)))*.42)*sin(dot(p,normalize(vec2(-.6,.8)))*.42); lawn*=1.+.10*smoothstep(-.25,.25,st)*exp(-fw*1.6);
        float near=smoothstep(125.,60.,max(abs(p.x)*.9,abs(p.y-28.)*.95)); vec3 c=mix(rough,lawn,max(smoothstep(2.5,-2.5,dF+n1.g*4.-2.),near)); c=mix(c,vec3(.120,.215,.055)*(.75+l),smoothstep(.6,-.6,dG));
        c=mix(c,rough*vec3(.62,.60,.55),smoothstep(.45,.75,C.g)*.40*(1.-near));
        vec3 sand=texture2D(tS,p/4.).rgb; sand=mix(vec3(.62,.54,.40),vec3(.70,.62,.48),n3.r)*(.6+sand.g*.9); c=mix(c,c*.55,smoothstep(1.,0.,abs(dB))*.8); c=mix(c,sand,smoothstep(.25,-.25,dB)); c=mix(c,vec3(.44,.38,.29)*(.8+.4*n3.r),smoothstep(fw*.7,-fw*.7,dP));
        vec3 as=vec3(.060,.060,.064)*(.72+texture2D(tR,p/6.).g*1.2+n1.r*.18); float rk=smoothstep(fw*.6,-fw*.6,dR); c=mix(c,vec3(.36,.34,.31),smoothstep(fw*.6,-fw*.6,dR-1.9)*(1.-rk)); c=mix(c,as,rk);
        float mid=smoothstep(.12+fw*.5,.12,abs(dR+8.5))*0.; c=mix(c,vec3(.5),(smoothstep(.09+fw*.5,.09-fw*.2,abs(dR+.55)))*rk*.8);
        vec3 bank=vec3(.10,.095,.055); c=mix(c,bank,smoothstep(3.,-1.5,dW)*(1.-rk)); float far=smoothstep(1350.,2100.,length(p)); c=mix(c,mix(vec3(.085,.105,.045),vec3(.055,.075,.032),smoothstep(.45,.6,n2.r)),far);
        diffuseColor.rgb=c; gR=mix(.95,.78,rk); float sh=0.; vec2 sd=normalize(uSunDir.xz+1e-5)/max(uSunDir.y/length(uSunDir.xz+1e-5),.16); for(int i=1;i<=4;i++) sh=max(sh,texture2D(tC,q+sd*float(i)*2.3/${EXT}.,0.).r*(1.-.12*float(i))); float outS=smoothstep(105.,150.,max(abs(p.x),abs(p.y))); gA=vec3(1.-.80*sh*outS*inb, 1.-.45*texture2D(tC,q).r*outS*inb,0.); }`,
      rough: 'roughnessFactor=gR;',
      maps: 'reflectedLight.directDiffuse*=gA.x; irradiance*=gA.y; iblIrradiance*=gA.y;',
    });
    const t = new THREE.Mesh(g, m); t.receiveShadow = true; t.layers.enable(LAYER.FAR); t.layers.enable(LAYER.ROOM); t.frustumCulled = false; this.group.add(t); this.ground = t;
  }
  water(tex) {
    this.waterMat = new THREE.ShaderMaterial({
      uniforms: { ...U, uDeep: { value: new THREE.Color(.012, .034, .040) }, uUse: { value: 0 } }, vertexShader: 'varying vec3 w; void main(){ vec4 p=modelMatrix*vec4(position,1.); w=p.xyz; gl_Position=projectionMatrix*viewMatrix*p; }',
      fragmentShader: `varying vec3 w; uniform float uTime,uHaze,uUse,uNight; uniform vec3 uDeep,uSunDir,uSunCol,uSkyAvg; uniform sampler2D uNoise,uPlanar; uniform mat4 uPlanarM; ${GLSL_SKY}
      vec2 nn(vec2 p,float s){ float e=.004; float a=texture2D(uNoise,p).b,b=texture2D(uNoise,p+vec2(e,0.)).b,c=texture2D(uNoise,p+vec2(0.,e)).b; return vec2(a-b,a-c)*s; }
      void main(){ vec3 v=w-cameraPosition; float d=length(v); v/=d; vec2 q=w.xz; vec2 n=nn(q/22.+uTime*vec2(.006,.003),9.)+nn(q/7.-uTime*vec2(.011,-.008),5.)+nn(q/95.+uTime*.002,14.); n*=mix(.28,.055,smoothstep(60.,900.,d)); vec3 N=normalize(vec3(n.x,1.,n.y)); vec3 R=reflect(v,N); R.y=abs(R.y);
        float F=.02+.98*pow(1.-max(dot(-v,N),0.),5.); vec3 r=skyAt(normalize(vec3(R.x,max(R.y,.03),R.z))); if(uUse>.5){ vec4 pc=uPlanarM*vec4(w,1.); r=textureLod(uPlanar,pc.xy/pc.w+n*vec2(.12,.22),1.).rgb; }
        vec3 c=mix(uDeep*(uSkyAvg*4.+uSunCol*.35*max(uSunDir.y,0.)),r,F); c+=uSunCol*pow(max(dot(R,uSunDir),0.),900.)*9.; float f=1.-exp(-uHaze*d); c=mix(c,skyAt(normalize(vec3(v.x,.035,v.z))),f); gl_FragColor=vec4(c,1.); }` });
    const m = new THREE.Mesh(new THREE.PlaneGeometry(EXT - 8, EXT - 8).rotateX(-Math.PI / 2), this.waterMat); m.position.y = WATER_Y; this.group.add(m); this.lake = m; this.waterY = WATER_Y;
  }

  // ---------------------------------------------------------------- trees
  trees(models, tex, info, extra, avoid) {
    const names = ['shade', 'olive', 'spread', 'airy', 'palm'], R = rnd(5); this.kinds = names.map(n => ({ n, list: [] })); this.models = models;
    for (const [x, z, k, s, a] of this.data.trees) { if (avoid(x, z)) continue; const y = this.height(x, z) - .15; if (this.sd(this.mask, 0, x, z) < 4) continue; this.kinds[k].list.push({ x, y, z, s, a }); }
    for (const [bx, by, bz, k, s] of extra) this.kinds[k].list.push({ x: bx, y: bz, z: -by, s, a: R() * 6.28, keep: true });
    this.sets = [];
    const o = new THREE.Object3D(), tint = { shade: [4.2, 4.3, 2.3], olive: [2.7, 2.9, 1.7], spread: [2.5, 2.8, 1.6], airy: [4.0, 4.0, 2.2], palm: [.85, .88, .60] };
    this.kinds.forEach((K, ki) => {
      const n = K.list.length; if (!n) return; const src = models[K.n], meshes = {}; src.updateMatrixWorld(true); src.traverse(c => { if (c.isMesh) { c.userData.g = place(c.geometry, c.matrixWorld); meshes[c.name] = c; } }); const t = tint[K.n], set = { K, n }; K.tint = t; const tm = t.map(x => (x * (K.n === 'palm' ? .9 : .60)).toFixed(3));
      const leaf = map => patch(new THREE.MeshStandardMaterial({ map, alphaTest: .42, side: THREE.DoubleSide, roughness: .8, metalness: 0, envMapIntensity: .75 }), {
        vert: 'float sw=smoothstep(0.,9.,position.y); vec4 wo=instanceMatrix*vec4(0.,0.,0.,1.); transformed.xz+=sw*.05*vec2(sin(uTime*1.3+position.y*.8+wo.x),cos(uTime*1.1+position.x*.7+wo.z)); transformed+=.012*sin(uTime*5.+position.x*7.+position.z*5.+wo.x)*vec3(1.);',
        head: 'vec3 gT=vec3(0.);', color: `diffuseColor.rgb*=vec3(${tm.join(',')}); diffuseColor.rgb=pow(diffuseColor.rgb,vec3(.92));`,
        normal: 'normal=normalize(vNormal);', maps: 'reflectedLight.directDiffuse+=gSun*diffuseColor.rgb*vec3(1.05,1.12,.45)*.30*pow(max(dot(normalize(vWP-cameraPosition),uSunDir),0.),2.)*RECIPROCAL_PI*3.;' });
      const bark = map => patch(new THREE.MeshStandardMaterial({ map, roughness: .95, envMapIntensity: .8 }), {});
      K.leafMat = leaf(meshes.L0_leaf.material.map); K.barkMat = bark(meshes.L0_bark.material.map); K.depth = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: meshes.L0_leaf.material.map, alphaTest: .45, side: THREE.DoubleSide });
      for (const L of [0, 1]) for (const p of ['leaf', 'bark']) {
        const cap = L ? Math.min(n, 460) : Math.min(n, 60), im = new THREE.InstancedMesh(meshes[`L${L}_${p}`].userData.g, p === 'leaf' ? K.leafMat : K.barkMat, cap); im.count = 0; im.frustumCulled = false; im.receiveShadow = p === 'bark' || L === 0; im.castShadow = true; if (p === 'leaf') im.customDepthMaterial = K.depth;
        im.layers.enable(LAYER.ROOM); im.userData.cap = cap; set[`L${L}_${p}`] = im; this.group.add(im); }
      // impostors for everything further away
      const inf = info[K.n], g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-.5, -.5, 0, .5, -.5, 0, .5, .5, 0, -.5, .5, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
      const A = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4), B = new THREE.InstancedBufferAttribute(new Float32Array(n), 1); A.setUsage(THREE.DynamicDrawUsage); B.setUsage(THREE.DynamicDrawUsage); g.setAttribute('iA', A); g.setAttribute('iB', B); g.instanceCount = 0;
      const im = new THREE.Mesh(g, new THREE.ShaderMaterial({
        uniforms: { ...U, tC: { value: tex[`imp_${K.n}_c`] }, tN: { value: tex[`imp_${K.n}_n`] }, uSize: { value: inf.size }, uH: { value: inf.height }, uTint: { value: new THREE.Vector3(...t) } }, side: THREE.DoubleSide,
        vertexShader: `attribute vec4 iA; attribute float iB; uniform float uSize,uH; varying vec2 vU; varying vec3 vC; varying vec3 w; varying float vR,vJ,vHh;
          void main(){ vec3 c=iA.xyz+vec3(0.,uH*.5*iA.w,0.); vec3 tv=cameraPosition-c; vec3 f=normalize(tv); vec3 r=normalize(cross(vec3(0.,1.,0.),f)); vec3 u=cross(f,r); vec3 p=c+(r*position.x+u*position.y)*uSize*iA.w; w=p; vHh=(p.y-iA.y)/(uH*iA.w); gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
            float az=atan(-f.z,f.x)-iB; float k=mod(az/6.2831853*8.+16.,8.); float el=degrees(asin(clamp(f.y,-1.,1.))); float row=el<18.?0.:(el<47.?1.:2.); vC=vec3(floor(k),mod(floor(k)+1.,8.),row); vJ=smoothstep(.25,.75,fract(k)); vU=position.xy+.5; vR=iB; }`,
        fragmentShader: `varying vec2 vU; varying vec3 vC; varying vec3 w; varying float vR,vJ,vHh; uniform sampler2D tC,tN,uNoise; uniform vec3 uSunDir,uSunCol,uSkyAvg,uTint; uniform float uHaze,uNight,uTime,uCloudShade; ${GLSL_SKY}
          vec4 at(sampler2D t,float c){ vec2 dx=dFdx(vU)/vec2(8.,3.),dy=dFdy(vU)/vec2(8.,3.); return textureGrad(t,(vec2(c,vC.z)+clamp(vU,.01,.99))/vec2(8.,3.),dx*.7,dy*.7); }
          void main(){ float dth=fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584)))); float c=dth<vJ?vC.y:vC.x; vec4 a=at(tC,c); if(a.a<.38) discard; vec3 n=at(tN,c).xyz*2.-1.; n=vec3(n.x,n.z,-n.y); float cs=cos(vR),sn=sin(vR); n=normalize(vec3(cs*n.x+sn*n.z,n.y,-sn*n.x+cs*n.z)); vec3 v=normalize(w-cameraPosition);
            vec3 al=pow(pow(a.rgb,vec3(2.2))*uTint,vec3(.92)); float hv=fract(vR*7.13); al*=mix(vec3(.80,.86,.74),vec3(1.16,1.08,1.),hv); float ao=mix(.55,1.15,smoothstep(.12,.9,vHh))*(.75+.25*n.y); float nl=max(dot(n,uSunDir),0.); float wr=max(dot(n,uSunDir)*.6+.4,0.); vec2 cq=w.xz/1500.+uTime*vec2(.0011,.0005); float cs2=1.-uCloudShade*smoothstep(.50,.66,texture2D(uNoise,cq).r);
            vec3 L=uSunCol*cs2*mix(wr*.55,nl,.62)*ao/3.14159+uSkyAvg*ao*(.72+.28*n.y); L+=uSunCol*cs2*.22*pow(max(dot(v,uSunDir),0.),3.)*vec3(1.05,1.1,.5); vec3 o=al*L; float d=length(w-cameraPosition); vec3 hc=skyAt(normalize(vec3(v.x,max(.035,v.y*.5),v.z))); o=mix(o,hc,1.-exp(-uHaze*d)); gl_FragColor=vec4(o,1.); }` }));
      im.frustumCulled = false; im.layers.enable(LAYER.FAR); im.layers.enable(LAYER.ROOM); this.group.add(im); set.imp = im; set.A = A; set.B = B; this.sets.push(set);
    });
    this.o = o; this.lodPos = new THREE.Vector3(1e9, 0, 0);
  }
  /** choose detail per tree from the camera position; cheap enough to run whenever the camera has moved a few metres */
  lod(p, q = 1, force = false) {
    if (!force && p.distanceTo(this.lodPos) < 6) return false; this.lodPos.copy(p); const o = this.o, d0 = 62 * q, d1 = 210 * q;
    for (const s of this.sets) {
      const L = s.K.list, near = []; for (const t of L) { t.d = Math.hypot(t.x - p.x, (t.y - p.y) * .9, t.z - p.z); if (t.d < d1 || t.keep) near.push(t); } near.sort((a, b) => a.d - b.d); for (const t of L) t.l = 2;
      let c0 = 0, c1 = 0; const pal = s.K.n === 'palm'; for (const t of near) { if (t.d < d0 * (pal ? 1.6 : 1) && c0 < s.L0_leaf.userData.cap) { t.l = 0; put(s.L0_leaf, s.L0_bark, c0++, t); } else if ((t.d < d1 || t.keep) && c1 < s.L1_leaf.userData.cap) { t.l = 1; put(s.L1_leaf, s.L1_bark, c1++, t); } }
      let k = 0; for (const t of L) if (t.l === 2) { s.A.setXYZW(k, t.x, t.y, t.z, t.s); s.B.setX(k, t.a); k++; } s.imp.geometry.instanceCount = k; s.A.needsUpdate = s.B.needsUpdate = true;
      for (const [m, c] of [[s.L0_leaf, c0], [s.L0_bark, c0], [s.L1_leaf, c1], [s.L1_bark, c1]]) { m.count = c; m.visible = c > 0; m.instanceMatrix.needsUpdate = true; }
    }
    function put(a, b, i, t) { o.position.set(t.x, t.y, t.z); o.rotation.set(0, t.a, 0); o.scale.setScalar(t.s); o.updateMatrix(); a.setMatrixAt(i, o.matrix); b.setMatrixAt(i, o.matrix); } return true;
  }
  /** small shrubs cut out of the olive canopy */
  shrubGeometry() {
    let m; this.models.olive.traverse(c => { if (c.name === 'L0_leaf') m = c; }); const g0 = m.userData.g, g = g0.index ? g0.toNonIndexed() : g0, P = g.attributes.position, N = g.attributes.normal, T = g.attributes.uv, c = new THREE.Vector3(.9, 5.4, .4), p = [], n = [], u = [], v = new THREE.Vector3(); m.updateWorldMatrix(true, false);
    const pick = []; for (let i = 0; i < P.count; i += 6) { v.fromBufferAttribute(P, i); pick.push([v.distanceTo(c), i]); } pick.sort((a, b) => a[0] - b[0]);
    for (const [, i] of pick.slice(0, 90)) for (let k = 0; k < 6; k++) { v.fromBufferAttribute(P, i + k).sub(c); p.push(v.x * .42, v.y * .42 + .22, v.z * .42); const q = v.clone().normalize().multiplyScalar(.8).add(new THREE.Vector3(0, .5, 0)).normalize(); n.push(q.x, q.y, q.z); u.push(T.getX(i + k), T.getY(i + k)); }
    const o = new THREE.BufferGeometry(); o.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); o.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); o.setAttribute('uv', new THREE.Float32BufferAttribute(u, 2)); return { geometry: o, material: this.kinds[1].leafMat, depth: this.kinds[1].depth };
  }

  // ---------------------------------------------------------------- city
  city() {
    const R = rnd(21), box = (w, h, d, y = 0, x = 0, z = 0) => new THREE.BoxGeometry(w, h, d).translate(x, y + h / 2, z), cyl = (r0, r1, h, y, n = 20) => new THREE.CylinderGeometry(r1, r0, h, n).translate(0, y + h / 2, 0), M = l => mergeGeometries(l.map(g => { const q = g.toNonIndexed(); q.deleteAttribute('uv'); q.computeVertexNormals(); return q; }));
    const types = [
      M([box(1, 1, 1), box(.5, .03, .5, 1)]), M([box(1, .62, 1), box(.78, .24, .78, .62), box(.5, .14, .5, .86), box(.05, .12, .05, 1)]), M([box(1, .9, .62), box(.62, 1, .5), box(.7, .05, .3, .95)]),
      M([box(.92, .5, .92), box(.76, .22, .76, .5), box(.58, .14, .58, .72), box(.38, .09, .38, .86), cyl(.10, .02, .22, .95, 8)]), M([cyl(.5, .5, .93, 0, 28), cyl(.40, .34, .07, .93, 28)]), M([box(.48, 1, .9, 0, -.27), box(.48, .86, .9, 0, .27), box(.2, .9, .5)]), M([cyl(.62, .40, .97, 0, 4), cyl(.16, .03, .16, .97, 6)]), M([box(1, .16, 1), box(.8, .84, .8, .16), box(.84, .02, .84, .98)])];
    this.cityMat = patch(new THREE.MeshStandardMaterial({ roughness: .55, metalness: 0, envMapIntensity: .8 }), {
      shade: false, vertHead: 'attribute vec3 aTone; varying vec3 vTone; varying vec3 vWN; varying vec3 vSc;', vert: 'vTone=aTone; vWN=normalize(mat3(instanceMatrix)*normal); vSc=vec3(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz),length(instanceMatrix[2].xyz));',
      head: 'varying vec3 vTone,vWN,vSc; float gG=0.; float hs(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); } vec3 gW=vec3(0.);',
      color: `{ vec3 t=normalize(cross(vec3(0.,1.,0.),vWN+vec3(1e-4))); vec2 g=vec2(dot(vWP,t)/3.4+vTone.z*7.,vWP.y/3.9); vec2 id=floor(g),f=fract(g); vec2 w=fwidth(g); float aa=clamp(1.3-max(w.x,w.y)*1.1,0.,1.); float side=step(abs(vWN.y),.5);
        float win=smoothstep(.08,.16,f.x)*smoothstep(.92,.84,f.x)*smoothstep(.16,.26,f.y)*smoothstep(.94,.86,f.y); float band=mix(.62,win,aa)*side; gG=band; vec3 fac=mix(vec3(.22,.23,.26),vec3(.36,.30,.27),vTone.x); vec3 gl=mix(vec3(.07,.10,.14),vec3(.13,.16,.20),vTone.y); diffuseColor.rgb=mix(fac,gl,band*mix(.55,.95,vTone.y));
        vec2 c2=floor(g/vec2(1.6,1.)); float on=step(1.-(.14+.26*vTone.y),hs(c2+vTone.xy*91.)); vec2 cl=floor(g/vec2(3.,2.)); float on2=step(.66,hs(cl+vTone.yx*57.)); vec3 wc=mix(vec3(1.,.70,.40),vec3(.85,.90,1.),step(.80,hs(c2*1.7+3.))); gW=side*wc*mix(on2*.75,on*win*1.7,aa)*(.35+.65*hs(cl)); }`,
      rough: 'roughnessFactor=mix(.8,.22,gG);', emit: 'totalEmissiveRadiance+=gW*mix(vec3(1.),vec3(1.15,.75,.95),vTone.z*.6)*uNight*.34;' });
    const per = types.map(() => []); const N = 520;
    for (let i = 0; i < N; i++) {
      const u = i / N, back = R(), a = (R() * 2 - 1) * 1.02 + .02, dist = 1750 + back * 1500, dens = .5 + .5 * Math.sin(a * 5.1 + 1.2) * Math.cos(a * 2.3), k = (R() * types.length) | 0; let h = 55 + 125 * Math.pow(R(), 1.4) * (.55 + dens * .8) + back * 45; if (R() < .10) h *= 1.6; if (R() < .02) h = 330 + R() * 90;
      const w = 26 + R() * 30 + h * .03; per[h > 320 ? 3 : k].push([Math.sin(a) * dist, -Math.cos(a) * dist, w, h, w * (.75 + R() * .5), (R() - .5) * .9, R(), R(), R()]);
    }
    for (let i = 0; i < 200; i++) { const a = 1.02 + R() * 4.25, d = 3300 + R() * 1500, h = 25 + 70 * R() * R(), w = 30 + R() * 40; per[(R() * 3) | 0].push([Math.sin(a) * d, -Math.cos(a) * d, w, h, w, R(), R(), R(), R()]); }
    const o = new THREE.Object3D(); per.forEach((L, k) => { const g = types[k].clone(), T = new Float32Array(L.length * 3), m = new THREE.InstancedMesh(g, this.cityMat, L.length); L.forEach(([x, z, w, h, d, r, a, b, c], i) => { o.position.set(x, -6, z); o.scale.set(w, h, d); o.rotation.set(0, r, 0); o.updateMatrix(); m.setMatrixAt(i, o.matrix); T.set([a, b, c], i * 3); }); g.setAttribute('aTone', new THREE.InstancedBufferAttribute(T, 3)); m.frustumCulled = false; m.layers.enable(LAYER.FAR); m.layers.enable(LAYER.ROOM); this.group.add(m); });
  }

  // ---------------------------------------------------------------- road lamps, traffic
  lamps(points) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(points.flat(), 3));
    this.lampMat = new THREE.ShaderMaterial({ uniforms: { uNight: U.uNight, uPx: { value: 1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: 'uniform float uPx; varying float k; void main(){ vec4 p=modelViewMatrix*vec4(position,1.); gl_Position=projectionMatrix*p; float s=uPx*1.5/-p.z; k=min(1.,s/2.2); gl_PointSize=max(s,2.2); }', fragmentShader: 'uniform float uNight; varying float k; void main(){ float r=length(gl_PointCoord-.5)*2.; float a=pow(max(1.-r,0.),2.4); gl_FragColor=vec4(vec3(1.,.80,.52)*a*3.4*k*uNight,1.); }' });
    const p = new THREE.Points(g, this.lampMat); p.frustumCulled = false; p.layers.enable(LAYER.FAR); p.layers.enable(LAYER.ROOM); this.group.add(p);
  }
}
