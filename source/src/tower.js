// The two towers: every floor is an instance, so any floor can be opened, and every window has a live parallax room behind it.
import * as THREE from 'three';
import { U, patch, place, LAYER, rnd, b2t } from './shared.js';

/** exterior finishes by material name */
export function exteriorMaterials(T, A) {
  const std = (o, p = {}) => patch(new THREE.MeshStandardMaterial(o), p), map = (n, s, o = {}) => ({ map: A(n + '_d', s), normalMap: A(n + '_n', s), roughnessMap: A(n + '_r', s), ...o });
  const rail = patch(new THREE.MeshStandardMaterial({ color: 0x0d1314, roughness: .04, transparent: true, opacity: .16, envMapIntensity: 1.5, side: THREE.DoubleSide, depthWrite: false }), { end: 'float gv=1.-abs(dot(normalize(vViewPosition),normal)); diffuseColor.a=mix(.10,.62,pow(gv,3.));' });
  const lobbyGlass = patch(new THREE.MeshStandardMaterial({ color: 0x0a0e0f, roughness: .03, transparent: true, opacity: .2, envMapIntensity: 1.5, side: THREE.DoubleSide, depthWrite: false }), { end: 'float gv=1.-abs(dot(normalize(vViewPosition),normal)); diffuseColor.a=mix(.10,.80,pow(gv,3.2));' });
  const glow = (c, day, night) => patch(new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide }), { haze: false, end: `outgoingLight*=mix(${day.toFixed(2)},${night.toFixed(2)},uNight);`, cloud: false });
  const lit = 'totalEmissiveRadiance+=diffuseColor.rgb*(uSkyAvg*.6+vec3(1.,.78,.54)*(.46+uNight*.5));';
  return {
    slab_top: std({ color: 0x9a9388, roughness: .8 }), soffit: std({ color: 0xd9d4cb, roughness: .85 }, { emit: 'totalEmissiveRadiance+=vec3(1.,.70,.42)*uNight*.10;' }), fascia: std({ color: 0xe2ddd4, roughness: .55 }), led: glow(0xffd09a, 1.3, 3.6), led_warm: glow(0xffd2a0, 2.2, 5),
    metal_dark: std({ color: 0x1b1a19, roughness: .42, metalness: .8 }), metal_bronze: std({ color: 0x4a3b2e, roughness: .38, metalness: .85 }), planter: std({ color: 0xcfc8bc, roughness: .8 }), cushion: std({ color: 0xd8d0c2, roughness: .95 }),
    core: std({ color: 0x33241c, roughness: .6, metalness: .2 }), core_fin: std({ color: 0x3d2b21, roughness: .5, metalness: .35 }), crown: std({ color: 0xa8714a, roughness: .34, metalness: .85 }, { emit: 'totalEmissiveRadiance+=vec3(1.,.55,.28)*uNight*.05;' }), roof: std({ color: 0x5a564f, roughness: .9 }),
    paving: std({ ...map('precast_stone_paving', .4), color: 0xe7e0d5 }), deck: std({ ...map('wood_floor_deck', .5), map: A('walnut_veneer_d', .5), color: 0xc8a98c }), stone_trim: std({ ...map('granite_tile_03', .01), map: null, roughnessMap: null, normalMap: null, color: 0xcfc6b6, roughness: .62 }), pool_tile: std({ color: 0x3fa9b4, roughness: .3 }), timber: std({ ...map('smoked_walnut_veneer', .4), color: 0xffffff }),
    bronze: std({ color: 0x5b3b28, roughness: .42, metalness: .6 }), bronze_light: std({ color: 0xb98d62, roughness: .36, metalness: .7 }), gold: std({ color: 0xc08a45, roughness: .28, metalness: .92 }), slat: std({ ...map('walnut_veneer', .35), color: 0xe0b08e, roughness: .85 }), soffit_wood: std({ ...map('smoked_walnut_veneer', .4), color: 0xd0b8a6 }, { emit: 'totalEmissiveRadiance+=diffuseColor.rgb*vec3(1.,.7,.45)*(.10+uNight*.35);' }),
    soffit_dark: std({ color: 0x3a2a20, roughness: .45, metalness: .3 }, { emit: 'totalEmissiveRadiance+=diffuseColor.rgb*(vec3(.42,.34,.27)+vec3(1.,.68,.42)*(.35+uNight*.9));' }), stone_wall: std({ map: A('stone_pale', .25), color: 0xf2eadf, roughness: .5 }, { emit: 'totalEmissiveRadiance+=diffuseColor.rgb*vec3(1.,.74,.48)*(.05+uNight*.22);' }), rail_glass: rail, shop_glass: lobbyGlass, lobby_glass: lobbyGlass,
    lobby_floor: std({ map: A('stone_pale', .25), roughness: .16 }, { emit: lit }), lobby_ceiling: std({ color: 0x8f7f6e, roughness: .8 }, { emit: lit }), lobby_wall: std({ ...map('walnut_veneer', .35), color: 0xf0d8c4 }, { emit: lit }), lobby_desk: std({ map: A('marble_white', .4), roughness: .25 }, { emit: lit }), onyx_panel: std({ map: A('onyx', .32), roughness: .3 }, { emit: 'totalEmissiveRadiance+=diffuseColor.rgb*(.75+uNight*.9);' }),
    asphalt: std({ ...map('clean_asphalt', .22), color: 0x8b8c92 }, { color: 'diffuseColor.rgb*=.72+.5*texture2D(uNoise,vWP.xz/23.).r;' }), curb: std({ color: 0xc9c3b8, roughness: .8 }), paint: std({ color: 0xe8e6df, roughness: .7 }), forecourt: std({ ...map('precast_stone_paving', .32), color: 0xf0e8dc }), cobble: std({ ...map('precast_stone_paving', .6), color: 0xc9beb0 }), basin: std({ color: 0x24474f, roughness: .5 }), soil: std({ color: 0x2c241c, roughness: 1 }),
  };
}

function facadeMaterial(T) {
  return patch(new THREE.MeshStandardMaterial({ color: 0x050607, roughness: .035, metalness: 0, envMapIntensity: 1.35 }), {
    uniforms: { tWood: { value: T.walnut_veneer_d }, uOpenFloor: { value: new THREE.Vector2(-1, -1) }, uHover: { value: new THREE.Vector3(-1, -1, 0) } }, shade: true,
    vertHead: 'attribute float aLevel; varying float vLv; varying vec2 vPane; varying vec3 vT,vN2,vPV;', vert: 'vLv=aLevel; vPane=vec2(uv.x,1.-uv.y); vec3 nn=normalize(normal); vec3 tt=normalize(cross(vec3(0.,1.,0.),nn)); vT=normalize(mat3(modelMatrix)*tt); vN2=normalize(mat3(modelMatrix)*nn); vPV=(modelMatrix*instanceMatrix*vec4(position,1.)).xyz-cameraPosition;',
    head: /* glsl */`varying float vLv; varying vec2 vPane; varying vec3 vT,vN2,vPV; uniform sampler2D tWood; uniform vec3 uHover; vec3 gRoom=vec3(0.);
      float hh(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
      vec3 roomView(vec3 sunv){
        const float W=4.5,H=3.36,D=6.2; vec3 v=normalize(vPV); vec3 T=vT; float sx=sign(dot(cross(vec3(0.,1.,0.),vN2),T)); vec3 d=vec3(dot(v,T),v.y,-dot(v,vN2)); d.z=max(d.z,.02); float ru=vPane.x/3.; float rid=floor(ru); vec2 id=vec2(rid,floor(vLv+.5)); float a=hh(id+.5),b=hh(id*1.7+3.1),c=hh(id*2.3+7.7); vec3 p=vec3((ru-rid)*W,vPane.y*H,0.);
        float tx=(d.x>0.?W-p.x:-p.x)/(abs(d.x)<1e-4?1e-4*sign(d.x+1e-6):d.x), ty=(d.y>0.?H-p.y:-p.y)/(abs(d.y)<1e-4?1e-4*sign(d.y+1e-6):d.y), tz=D/d.z; float t=min(tx,min(ty,tz)); bool bz=tz<=tx&&tz<=ty, bx=!bz&&tx<=ty, by=!bz&&!bx; vec3 h=p+d*t; vec3 al; vec3 n;
        vec3 wall=mix(vec3(.62,.57,.50),vec3(.30,.18,.11),step(.62,b)); if(bz){ al=wall; float r=step(abs(h.x-W*(.35+.3*c)),.8)*step(abs(h.y-1.65),.5); al=mix(al,mix(vec3(.45,.20,.08),vec3(.10,.20,.17),a),r*.9); } else if(bx) al=mix(vec3(.64,.60,.53),wall,step(.5,c)); else if(d.y>0.) al=vec3(.70,.68,.64); else al=mix(vec3(.50,.45,.38),vec3(.28,.13,.07),step(.55,c));
        // a sofa or bed and a lamp on a card partway into the room
        float ts=2.3/d.z; vec3 q=p+d*ts; float isL=0.; if(ts<t){ float sw=.9+.5*a; if(abs(q.x-W*.5)<sw&&q.y<.44+.36*step(abs(abs(q.x-W*.5)-sw+.14),.14)){ al=mix(vec3(.58,.52,.44),vec3(.40,.20,.10),step(.7,c)); h=q; } float lx=abs(q.x-W*(.5+.42*(a>.5?1.:-1.))); if(lx<.17&&abs(q.y-1.5)<.15){ isL=1.; h=q; al=vec3(.9,.85,.75);} else if(lx<.015&&q.y<1.4) al=vec3(.2,.15,.1); }
        float dep=clamp(h.z/D,0.,1.); vec3 L=uSkyAvg*vec3(1.35,1.15,.9)*mix(1.9,.42,sqrt(dep))+vec3(.10,.07,.045); vec3 ls=vec3(dot(uSunDir,T),uSunDir.y,dot(uSunDir,vN2)); if(ls.z>.03){ float s=h.z/ls.z; float ey=h.y+ls.y*s; if(ey<H-.05) L+=sunv*.30*max(ls.y,.25)*(d.y<0.&&by?1.:.5); L+=sunv*.05*(1.-dep); }
        float on=step(hh(id*3.1+1.3),.86*smoothstep(.02,.55,uNight)); vec3 warm=mix(vec3(1.,.66,.36),vec3(1.,.78,.52),c); float lv=on*(.45+.8*a); vec3 lamp=warm*lv*(.55+.55*exp(-abs(h.y-2.1)*.7))*(1.-.35*dep); vec3 o=al*L+al*lamp*1.5; o+=isL*warm*mix(.25,3.2,on*uNight); if(by&&d.y>0.&&ts>=t) o+=smoothstep(.07,.03,abs(fract(h.x/1.5)-.5)*1.5)*smoothstep(.07,.03,abs(fract(h.z/1.6)-.5)*1.6)*warm*(lv*7.+.25);
        // curtains gathered at the sides of each room
        float tc=.22/d.z; vec3 cq=p+d*tc; float gl=.30+1.25*b*step(.2,a), gr=.30+1.25*c*step(.25,b); float full=step(.86,hh(id*5.3+2.)); float cu=max(step(cq.x,gl)+step(W-gr,cq.x),full)*step(0.,cq.x)*step(cq.x,W)*step(cq.y,H); float fold=.5+.5*sin(cq.x*34.+a*9.+sin(cq.x*11.)*1.4); float fa=clamp(1.-fwidth(cq.x)*9.,0.,1.); fold=mix(.5,fold,fa);
        vec3 cc=mix(vec3(.70,.58,.44),vec3(.80,.72,.61),a)*(.62+.38*fold); vec3 co=cc*vec3(1.05,1.,.90)*(uSkyAvg*vec3(1.35,1.15,.9)*1.5+sunv*.34*max(ls.z,0.)+warm*lv*(.55+.4*fold)); float sh=full>.5?.80:.93; o=mix(o,co,min(cu,1.)*sh); return o; }`,
    end: `{ vec3 r=roomView(gSun); float gv=clamp(dot(normalize(vViewPosition),normal),0.,1.); float F=.05+.95*pow(1.-gv,5.); outgoingLight=reflectedLight.indirectSpecular*.95+reflectedLight.directSpecular*.25+r*(1.-F)*.88;
      float hv=uHover.z*step(abs(vLv-uHover.x),.5); outgoingLight+=hv*vec3(1.,.86,.64)*(.16+.26*uNight); diffuseColor.a=1.; }`,
  });
}

export class Tower {
  constructor(scene, gltf, info, mats, T, shrub) {
    this.info = info; this.group = new THREE.Group(); scene.add(this.group); this.mats = mats; this.sets = { A: [], B: [] }; const facade = this.facade = facadeMaterial(T); const parts = {}; this.statics = [];
    gltf.scene.updateMatrixWorld(true);
    gltf.scene.traverse(o => { if (!o.isMesh) return; const [grp, mat] = [o.name.split('__')[0], o.name.split('__')[1]]; if (grp.startsWith('mod')) (parts[grp] ??= []).push([mat, o]); else if (/static|top/.test(grp)) this.statics.push([mat, o, grp]); else if (grp === 'coreseg') (parts.coreseg ??= []).push([mat, o]); else if (grp === 'bollard') (parts.bollard ??= []).push([mat, o]); });
    const noShadow = /glass|led|paint/, flat = o => place(o.geometry, o.matrixWorld);
    this.tops = { A: [], B: [] }; for (const [mat, o, grp] of this.statics) { const m = new THREE.Mesh(flat(o), mats[mat] ?? mats.stone_trim); if (!mats[mat]) console.info('no finish for', mat); m.name = grp + '_' + mat; if (grp !== 'static') this.tops[grp[3]].push(m); m.castShadow = !noShadow.test(mat) && mat !== 'asphalt'; m.receiveShadow = !/led/.test(mat); if (/glass/.test(mat)) m.renderOrder = 4; m.layers.enable(LAYER.ROOM); this.group.add(m); }
    const R = rnd(8), M = new THREE.Matrix4(), mod = this.modules = Object.keys(parts).filter(k => k.startsWith('mod')).sort();
    for (const id of ['A', 'B']) {
      const t = info.towers[id], g = new THREE.Group(); g.position.x = t.x; if (id === 'A') g.scale.x = -1; this.group.add(g); this.sets[id].root = g;
      const pick = []; for (let k = 1; k <= t.n; k++) pick.push((k * 2 + (id === 'A' ? 1 : 0)) % mod.length); this.sets[id].pick = pick;
      mod.forEach((mk, v) => {
        const levels = []; for (let k = 1; k <= t.n; k++) if (pick[k - 1] === v) levels.push(k);
        const add = (geo, mat, name, cnt = 1, place = null, opt = {}) => { const im = new THREE.InstancedMesh(geo, mat, levels.length * cnt); levels.forEach((k, i) => { for (let j = 0; j < cnt; j++) { M.identity(); if (place) M.copy(place(j)); M.elements[13] += info.z0 + (k - 1) * info.floorH; im.setMatrixAt(i * cnt + j, M); } }); im.frustumCulled = false; im.castShadow = !noShadow.test(name); im.receiveShadow = !/led/.test(name); if (/glass/.test(name)) im.renderOrder = 4; im.layers.enable(LAYER.ROOM); if (opt.depth) im.customDepthMaterial = opt.depth; g.add(im); this.sets[id].push({ im, levels, cnt, name, base: im.instanceMatrix.array.slice() }); return im; };
        for (const [mat, o] of parts[mk]) { const geo = flat(o); if (mat === 'facade') geo.setAttribute('aLevel', new THREE.InstancedBufferAttribute(new Float32Array(levels.map(k => k + (id === 'A' ? 100 : 0))), 1)); add(geo, mat === 'facade' ? facade : mats[mat], mat); }
        const S = info.shrubs[v], tmp = new THREE.Object3D(); add(shrub.geometry, shrub.material, 'shrub', S.length, j => { const [x, y, z, s] = S[j]; tmp.position.set(x, z - .06, -y); tmp.rotation.y = j * 2.4; tmp.scale.setScalar(s * 1.25); tmp.updateMatrix(); return tmp.matrix; }, { depth: shrub.depth });
      });
    }
    this.core = parts.coreseg.map(([mat, o]) => { const n = info.towers.A.n + 1, im = new THREE.InstancedMesh(flat(o), mats[mat], n); for (let k = 0; k < n; k++) { M.makeTranslation(0, info.z0 + k * info.floorH, 0); im.setMatrixAt(k, M); } im.castShadow = im.receiveShadow = true; im.frustumCulled = false; im.layers.enable(LAYER.ROOM); this.group.add(im); return im; });
    // garden shrubs and bollards
    const o = new THREE.Object3D(), bs = new THREE.InstancedMesh(shrub.geometry, shrub.material, info.bushes.length); info.bushes.forEach(([x, y, z, s], i) => { o.position.set(x, z, -y); o.rotation.y = i * 1.9; o.scale.setScalar(s); o.updateMatrix(); bs.setMatrixAt(i, o.matrix); }); bs.customDepthMaterial = shrub.depth; bs.castShadow = true; bs.frustumCulled = false; this.group.add(bs);
    for (const [mat, m] of parts.bollard) { const im = new THREE.InstancedMesh(flat(m), mats[mat], info.bollards.length); info.bollards.forEach(([x, y], i) => { M.makeTranslation(x, .04, -y); im.setMatrixAt(i, M); }); im.frustumCulled = false; this.group.add(im); }
  }
  floorY(k) { return this.info.z0 + (k - 1) * this.info.floorH; }
  /** show floors 1..top on a tower; `gone` hides the glass of one floor so the furnished plan can take its place */
  setTop(id, top, gone = 0, open = false) {
    const Z = new THREE.Matrix4().makeScale(0, 0, 0), full = top >= this.info.towers[id].n && !open; for (const m of this.tops[id]) m.visible = full; if (gone || full) for (const c of this.core) c.count = full ? c.instanceMatrix.count : Math.min(top, c.instanceMatrix.count);
    for (const s of this.sets[id]) { let n = 0; for (const k of s.levels) if (k <= top) n++; s.im.count = n * s.cnt; const swap = /facade|metal_bronze/.test(s.name), i = s.levels.indexOf(gone); s.im.instanceMatrix.array.set(s.base); if (swap && i >= 0) for (let j = 0; j < s.cnt; j++) s.im.setMatrixAt(i * s.cnt + j, Z); s.im.instanceMatrix.needsUpdate = true; }
  }
  hover(id, k, amt) { const u = this.facade.userData.shader?.uniforms.uHover; if (u) u.value.set(id ? k + (id === 'A' ? 100 : 0) : -1, 0, amt); }
}
