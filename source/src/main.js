import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { U, LAYER, clamp, lerp, smooth, ease, b2t, patch } from './shared.js';
import { Sky, sunAt } from './sky.js'; import { Land } from './land.js'; import { Tower, exteriorMaterials } from './tower.js'; import { Arrival } from './arrival.js'; import { Interior } from './interior.js'; import { Planar, Post } from './render.js';
import { RES, ARRIVAL } from './data.js'; import { UI } from './ui.js'; import { hub } from './hub.js';

const base = import.meta.env.BASE_URL + 'assets/', Q = new URLSearchParams(location.search), $ = s => document.querySelector(s);
const canvas = $('#gl'), renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false, depth: false });
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; renderer.toneMapping = THREE.NoToneMapping; renderer.info.autoReset = false; renderer.debug.checkShaderErrors = Q.has('debug');
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(36, 1, 1.2, 14000); cam.layers.enable(LAYER.FAR); cam.layers.enable(LAYER.ROOM); scene.add(cam);

// ------------------------------------------------------------------ loading
let done = 0, total = 34; const bar = $('#bar'), step = () => { done++; bar.style.transform = `scaleX(${clamp(done / total)})`; };
const TL = new THREE.TextureLoader(), GL = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), imgs = {}, clones = {};
const raw = n => TL.loadAsync(`${base}tex/${n}.webp`).then(t => { if (/^terrain/.test(n)) t.flipY = false; return t; }), gltf = n => GL.loadAsync(base + n), json = n => fetch(base + n).then(r => r.json());
/** tiling texture by name; loads in the background and is shared between finishes */
function tex(n, s = 1) {
  const k = n + '@' + s; if (clones[k]) return clones[k]; const t = clones[k] = new THREE.Texture(); t.flipY = false; if (s) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(s, s); } t.anisotropy = 8; t.colorSpace = /_(n|r)$/.test(n) ? THREE.NoColorSpace : THREE.SRGBColorSpace;
  (imgs[n] ??= new THREE.ImageLoader().loadAsync(`${base}tex/${n}.webp`)).then(i => { t.image = i; t.needsUpdate = true; }, () => console.warn('texture missing', n)); return t;
}
const T = {}; const need = 'terrain_a terrain_b terrain_c clouds leafy_grass_d sparse_grass_d sand_01_d clean_asphalt_d walnut_veneer_d'.split(' '), species = 'shade olive spread airy palm'.split(' ');
const load = [...need.map(n => raw(n).then(t => { T[n] = t; step(); })), ...species.flatMap(s => ['c', 'n'].map(k => raw(`imp_${s}_${k}`).then(t => { T[`imp_${s}_${k}`] = t; step(); })))];
const models = {}; for (const s of species) load.push(gltf(`tree_${s}.glb`).then(g => { models[s] = g.scene; step(); }));
let gExt, gCar, jExt, jTer, jTree; load.push(gltf('exterior.glb').then(g => { gExt = g; step(); }), gltf('car.glb').then(g => { gCar = g; step(); }), gltf('prop_chair.glb').then(g => { models.chair = g.scene; }), gltf('prop_plant.glb').then(g => { models.plant = g.scene; }), json('exterior.json').then(j => jExt = j), json('terrain.json').then(j => jTer = j), json('trees.json').then(j => jTree = j));

// ------------------------------------------------------------------ state
const S = { mode: 'intro', hour: 16, res: null, tower: 'B', room: null, spot: null, hover: null, top: { A: 17, B: 20 }, q: 2, dpr: 1, fly: null, drag: false, live: false };
const rig = { type: 'orbit', t: new THREE.Vector3(0, 46, 0), r: 205, az: .10, el: .10, gaz: .10, gel: .10, gr: 205, fov: 36, spin: 0, lim: {} };
let sky, land, tower, arrival, inside, post, planar, ui, dirty = 9, shadowDirty = true, W = 1, H = 1, orbitR = 206;
const tmp = new THREE.Vector3(), tmpQ = new THREE.Quaternion(), look = new THREE.Matrix4(), UP = new THREE.Vector3(0, 1, 0);

function pose(r, P = { p: new THREE.Vector3(), q: new THREE.Quaternion(), fov: 40 }) {
  if (r.type === 'orbit') { P.p.set(Math.sin(r.az) * Math.cos(r.el), Math.sin(r.el), Math.cos(r.az) * Math.cos(r.el)).multiplyScalar(r.r).add(r.t); if (r.off) P.p.y = Math.max(P.p.y, 1.2); look.lookAt(P.p, r.t, UP); P.q.setFromRotationMatrix(look); }
  else { P.p.copy(r.eye); P.q.setFromEuler(new THREE.Euler(r.el, r.az, 0, 'YXZ')); }
  P.fov = r.fov; return P;
}
const aspectFov = f => { const a = W / H; if (a > 1.45) return f; const h = 2 * Math.atan(Math.tan(f * Math.PI / 360) * 1.45); return Math.min(84, 2 * Math.atan(Math.tan(h / 2) / Math.max(a, .62)) * 180 / Math.PI); };
const applyRig = r => { Object.assign(rig, { gaz: r.az, gel: r.el, gr: r.r ?? rig.gr, lim: {}, spin: 0, off: false, t: rig.t }, r); };
function fly(to, dur, { mid = null, end = null, cut = false } = {}) {
  const a = { p: cam.position.clone(), q: cam.quaternion.clone(), fov: S.fovBase ?? rig.fov }; applyRig(to); const b = pose(rig); if (cut || S.cut || Q.has('nofly')) { S.fly = null; end?.(); lodNow(); return Promise.resolve(); }
  return new Promise(ok => { S.fly = { a, b, t: 0, dur, mid, done: false, end: () => { end?.(); ok(); } }; });
}
function lodNow() { pose(rig, tmpP); cam.position.copy(tmpP.p); land?.lod(cam.position, lodQ(), true); }
const tmpP = { p: new THREE.Vector3(), q: new THREE.Quaternion(), fov: 40 }, lodQ = () => S.q > 1 ? 1 : S.q > 0 ? .7 : .45;
/** keep a flight outside the towers by travelling around their axis instead of through it */
function arcPos(a, b, k, out) {
  const ra = Math.hypot(a.x, a.z), rb = Math.hypot(b.x, b.z); if (ra < 34 || rb < 34) return out.lerpVectors(a, b, k); let ta = Math.atan2(a.x, a.z), tb = Math.atan2(b.x, b.z), d = tb - ta; d = Math.atan2(Math.sin(d), Math.cos(d)); const r = lerp(ra, rb, k), t = ta + d * k; return out.set(Math.sin(t) * r, lerp(a.y, b.y, k), Math.cos(t) * r);
}

// ------------------------------------------------------------------ light and time
function setHour(h, quick) {
  S.hour = clamp(h, 5, 24); sky.set(S.hour); shadowDirty = true; dirty = Math.max(dirty, 1); const n = sky.night, y = sky.sun.y, day = smooth(-.05, .3, y); U.uBakeLamp.value = lerp(.72, 1.15, smooth(.32, -.06, y)); U.uBakeSky.value.copy(U.uSkyAvg.value).multiplyScalar(lerp(1.2, 3.9, day)); U.uBakeSun.value.copy(U.uSunCol.value).multiplyScalar(.13 * (sky.moon ? 0 : 1));
  arrival?.tick(n); ui?.time(S.hour, S.live); if (!quick) S.probe = 2; else S.probe = Math.max(S.probe || 0, 1);
}
function exposure() {
  const y = sky.sun.y, d = smooth(-.10, .22, y), dusk = smooth(-.16, 0, y) * smooth(.24, .02, y); const o = lerp(2.0, .98, d) - dusk * .25, i = lerp(1.2, 1.28, d), f = lerp(1.35, .86, d);
  return S.mode === 'room' ? i : S.mode === 'floor' ? f : S.mode === 'arrival' ? o * .98 : o;
}
function fitShadow() {
  if (S.mode === 'room' || S.mode === 'floor') sky.fit(tmp.copy(inside.group.position).setY(inside.group.position.y + 1), S.mode === 'room' ? 19 : 58, 170); else if (S.mode === 'arrival') sky.fit(tmp.set(8, 6, 46), 78, 260); else sky.fit(tmp.set(0, 26, 8), 132, 330); shadowDirty = false;
}

// ------------------------------------------------------------------ views
const resOf = id => RES.find(r => r.id === id), center = r => new THREE.Vector3(jExt.towers[r.tower].x, tower.floorY(r.level), 0);
const homeRig = () => ({ type: 'orbit', t: new THREE.Vector3(0, W / H < 1 ? 40 : 46.5, 0), r: orbitR, az: .07, el: W / H < 1 ? -.02 : -.075, fov: 33, spin: 0, lim: { el: [-.19, 1.1], r: [105, 420] }, off: true });
function restore() { tower.setTop('A', 17); tower.setTop('B', 20); S.top = { A: 17, B: 20 }; inside.hide(); shadowDirty = true; tower.hover(null, 0, 0); }
function mode(m) { S.mode = m; document.body.dataset.mode = m; post.room(m === 'room' || m === 'floor'); arrival.use(m === 'arrival'); shadowDirty = true; }
async function goTower(dur = 2.6) {
  hub.nav('#/'); if (S.mode === 'room') ghost(); S.room = null; S.spot = null; const was = S.mode; mode('tower'); ui.view('tower', S); if (was === 'floor' || was === 'room') restore(); await fly(homeRig(), dur, { cut: was === 'room' && false });
}
const openRig = r => ({ type: 'orbit', t: center(r).add(new THREE.Vector3(W / H < 1 ? 0 : r.tower === 'B' ? -1.6 : -2.2, W / H < 1 ? -11 : .2, .6)), r: W / H < 1 ? 46 : 37, az: r.tower === 'B' ? .13 : -.13, el: .90, fov: 37, spin: .012, lim: { el: [.42, 1.42], r: [22, 70] } });
async function goFloor(id) {
  const r = resOf(id); if (S.busy) return; hub.nav(`#/view/${r.slug}`); S.busy = true; try {
    if (S.mode === 'room') ghost(); ui.pick(r); const fresh = !inside.plans[r.plan]; ui.wait(fresh); const P = await inside.load(r.plan); ui.wait(false); restoreOther(r); S.res = r; S.room = null; mode('floor'); ui.view('floor', S, P.info);
    const from = S.top[r.tower]; inside.show(r.plan, center(r), r.tower === 'A', false); U.uOpen.value = 1; tower.setTop(r.tower, r.level, r.level, true); S.top[r.tower] = r.level; lift(r, from); S.probe = 2;
    await fly(openRig(r), 2.3);
  } finally { S.busy = false; }
}
function restoreOther(r) { for (const t of ['A', 'B']) { const n = jExt.towers[t].n; if (t !== r.tower && S.top[t] !== n) { tower.setTop(t, n); S.top[t] = n; } } }
/** the furnished floor rises into place while the floors above are taken away */
function lift(r) { S.lift = { t: 0 }; }
async function goRoom(rid, { cut = false } = {}) {
  const r = S.res, P = inside.plans[r.plan], q = P.info.rooms.find(x => x.id === rid); if (!q) return; hub.nav(`#/view/${r.slug}/${q.id}`); const was = S.mode; if (was === 'room') ghost(); S.room = q; const s = r.tower === 'A' ? -1 : 1, c = center(r), eye = b2t(...q.eye), at = b2t(...q.look); eye.x *= s; at.x *= s; eye.add(c); at.add(c); const d = at.clone().sub(eye), az = Math.atan2(-d.x, -d.z), el = Math.atan2(d.y, Math.hypot(d.x, d.z));
  const to = { type: 'look', eye, az, el, fov: q.fov * .66, lim: { el: [-.75, .6] } }; ui.view('room', S, P.info);
  const settle = () => { mode('room'); inside.show(r.plan, c, r.tower === 'A', true); tower.setTop(r.tower, jExt.towers[r.tower].n, r.level); S.top[r.tower] = jExt.towers[r.tower].n; U.uOpen.value = 0; S.probe = 3; };
  if (was === 'room') { settle(); const back = d.clone().setY(0).normalize().multiplyScalar(-.9); cam.position.copy(eye).add(back); cam.quaternion.setFromEuler(new THREE.Euler(el, az + .10, 0, 'YXZ')); return fly(to, 1.6); }
  let once = false; return fly(to, 2.2, { mid: k => { if (k > .80 && !once) { once = true; ghost(); settle(); } }, end: () => { if (!once) settle(); } });
}
async function goArrival(id = 'entrance') {
  hub.nav(`#/arrival/${id}`);
  const a = ARRIVAL.find(x => x.id === id), was = S.mode; if (was === 'floor' || was === 'room') { if (was === 'room') ghost(); restore(); } S.spot = a; S.room = null; const eye = new THREE.Vector3(...a.eye), at = new THREE.Vector3(...a.at), d = at.clone().sub(eye); mode('arrival'); ui.view('arrival', S);
  await fly({ type: 'look', eye, az: Math.atan2(-d.x, -d.z), el: Math.atan2(d.y, Math.hypot(d.x, d.z)), fov: a.fov * .82, lim: { el: [-.35, .75] } }, was === 'arrival' ? 2.4 : 3.2);
}
/** dissolve from the last frame, used where a straight flight would pass through a wall */
function ghost() { const g = $('#ghost'); render(0); g.width = canvas.width; g.height = canvas.height; g.getContext('2d').drawImage(canvas, 0, 0); g.style.transition = 'none'; g.style.opacity = 1; g.getBoundingClientRect(); requestAnimationFrame(() => { g.style.transition = 'opacity .9s cubic-bezier(.4,0,.2,1)'; g.style.opacity = 0; }); }

// ------------------------------------------------------------------ live thumbnails for cards and the enquiry window
function snap(w, h, setup, undo) {
  const k = { p: cam.position.clone(), q: cam.quaternion.clone(), f: cam.fov, a: cam.aspect, m: S.mode }; setup(); cam.aspect = W / H; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); land.lod(cam.position, lodQ(), true); fitShadow(); render(0); const c = document.createElement('canvas'); c.width = w; c.height = h; const s = Math.max(w / canvas.width, h / canvas.height), sw = w / s, sh = h / s; c.getContext('2d').drawImage(canvas, (canvas.width - sw) / 2, (canvas.height - sh) / 2, sw, sh, 0, 0, w, h);
  S.mode = k.m; undo?.(); cam.position.copy(k.p); cam.quaternion.copy(k.q); cam.fov = k.f; cam.aspect = k.a; cam.updateProjectionMatrix(); land.lod(cam.position, lodQ(), true); shadowDirty = true; render(0); return c.toDataURL('image/jpeg', .86);
}
const thumbs = {};
function arrivalThumbs() { if (S.mode !== 'arrival') return; for (const a of ARRIVAL) thumbs[a.id] ??= snap(168, 120, () => { cam.position.set(...a.eye); cam.lookAt(...a.at); cam.fov = 46; }); return thumbs; }

// ------------------------------------------------------------------ input
const ptr = { x: 0, y: 0, id: null, px: 0, py: 0, moved: 0, pinch: 0, over: false, n: new Map() };
canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture(e.pointerId); ptr.n.set(e.pointerId, [e.clientX, e.clientY]); if (ptr.n.size === 1) { ptr.moved = 0; ptr.px = e.clientX; ptr.py = e.clientY; S.drag = true; document.body.classList.add('drag'); } rig.spin = 0; ui.closeList(); });
canvas.addEventListener('pointermove', e => {
  ptr.x = e.clientX; ptr.y = e.clientY; ptr.over = true; if (!ptr.n.has(e.pointerId)) return; ptr.n.set(e.pointerId, [e.clientX, e.clientY]);
  if (ptr.n.size === 2) { const [a, b] = [...ptr.n.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (ptr.pinch) zoom((ptr.pinch - d) * 3); ptr.pinch = d; ptr.moved = 99; return; }
  const dx = e.clientX - ptr.px, dy = e.clientY - ptr.py; ptr.px = e.clientX; ptr.py = e.clientY; ptr.moved += Math.abs(dx) + Math.abs(dy); if (S.fly) return; const k = rig.type === 'orbit' ? -.0052 : .0036 * rig.fov / 50; rig.gaz += dx * k; rig.gel += dy * (rig.type === 'orbit' ? .004 : k); limit();
});
const up = e => { ptr.n.delete(e.pointerId); ptr.pinch = 0; if (!ptr.n.size) { S.drag = false; document.body.classList.remove('drag'); if (ptr.moved < 7 && e.type === 'pointerup') click(e); } if (e.pointerType !== 'mouse') ptr.over = false; }; canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up); canvas.addEventListener('pointerleave', () => { ptr.over = false; });
canvas.addEventListener('wheel', e => { e.preventDefault(); zoom(e.deltaY); }, { passive: false });
function zoom(d) { if (S.fly) return; if (rig.type === 'orbit') { rig.gr *= Math.exp(d * .0009); limit(); } else rig.gfov = clamp((rig.gfov ?? rig.fov) * Math.exp(d * .0006), 26, 66); }
function limit() { const L = rig.lim; if (L.el) rig.gel = clamp(rig.gel, ...L.el); if (L.r) rig.gr = clamp(rig.gr, ...L.r); }
function pickFloor(x, y) {
  const ray = new THREE.Raycaster(); ray.setFromCamera(new THREE.Vector2(x / W * 2 - 1, 1 - y / H * 2), cam); let best = null; const o = ray.ray.origin, d = ray.ray.direction;
  for (const t of ['A', 'B']) { const n = jExt.towers[t].n, cx = jExt.towers[t].x; const bx = new THREE.Box3(new THREE.Vector3(cx - 13.4, tower.floorY(1), -11), new THREE.Vector3(cx + 13.4, tower.floorY(n + 1), 11)), p = ray.ray.intersectBox(bx, new THREE.Vector3()); if (p) { const ds = p.distanceTo(o); if (!best || ds < best.ds) best = { ds, t, k: clamp(Math.floor((p.y - jExt.z0) / jExt.floorH) + 1, 1, n) }; } }
  return best && RES.find(r => r.tower === best.t && r.level === best.k);
}
function click(e) { if (S.fly || S.mode !== 'tower') return; const r = pickFloor(e.clientX, e.clientY); if (r) { if (e.pointerType !== 'mouse' && S.hover !== r) { S.hover = r; return; } goFloor(r.id); } }
addEventListener('keydown', e => { if (S.paused || e.target.closest('input,select,textarea,dialog')) return; if (e.key === 'ArrowLeft') turn(-1); if (e.key === 'ArrowRight') turn(1); if (e.key === 'Escape') { if (S.mode === 'room') goFloor(S.res.id); else if (S.mode !== 'tower') goTower(); } });
function turn(s) { if (rig.type === 'look') rig.gaz -= s * .62; else rig.gaz += s * .5; rig.spin = 0; }

// ------------------------------------------------------------------ frame
function resize() {
  W = innerWidth; H = innerHeight; S.dpr = Math.min(devicePixelRatio || 1, S.q > 1 ? 1.5 : S.q > 0 ? 1.1 : .8) * (S.scale || 1); renderer.setPixelRatio(S.dpr); renderer.setSize(W, H, false); post.size(W, H); const w = W * S.dpr, h = H * S.dpr; planar.size(w * (S.q > 1 ? .5 : .34), h * (S.q > 1 ? .5 : .34)); cam.aspect = W / H; orbitR = W / H < 1 ? 214 : 206; if (land?.lampMat) land.lampMat.uniforms.uPx.value = h; if (rig.type === 'orbit' && S.mode === 'tower') rig.gr = Math.max(rig.gr, orbitR * .9);
}
let odd = 0;
function reflect() {
  if (inside.cur?.mirror) inside.cur.mirror.skip = S.q < 2 && (odd & 1);
  if (S.q === 1 && (odd++ & 1) && S.rm === S.mode) { if (S.mode === 'room') U.uPlanarOn.value = 1; return; } S.rm = S.mode;
  if (S.q < 1) { U.uPlanarOn.value = 0; land.waterMat.uniforms.uUse.value = arrival.water.uniforms.uUse.value = 0; return; }
  land.waterMat.uniforms.uUse.value = 0; arrival.water.uniforms.uUse.value = 0; const all = [LAYER.ALL, LAYER.FAR, LAYER.ROOM];
  if (S.mode === 'room') { const y = inside.group.position.y; planar.render(scene, cam, y, [LAYER.FAR, LAYER.ROOM], [land.lake, ...(inside.cur?.mirror ? [inside.cur.mirror] : [])]); }
  else if (S.mode === 'arrival') { planar.render(scene, cam, arrival.waterY, all, [arrival.discs[0], land.lake, arrival.blades, ...arrival.sprays.slice(0, 0)]); arrival.water.uniforms.uUse.value = U.uPlanarOn.value; U.uPlanarOn.value = 0; }
  else if (S.q > 1 && (S.mode === 'tower' || S.mode === 'intro')) { planar.render(scene, cam, land.waterY, [LAYER.FAR], [land.lake]); land.waterMat.uniforms.uUse.value = U.uPlanarOn.value; U.uPlanarOn.value = 0; }
}
function render(dt) {
  if (shadowDirty && (!S.fly || S.mode !== 'tower')) fitShadow(); const near = S.mode === 'room' ? .08 : S.mode === 'arrival' ? .25 : 1.2; if (cam.near !== near) cam.near = near; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); post.exposure = S.ex ?? exposure(); renderer.info.reset(); reflect(); post.render(dt);
}
let last = performance.now(), acc = 0, frames = 0, slow = 0, slowest = 0; S.fps = 0;
function tick(now) {
  requestAnimationFrame(tick); const dt = Math.min(.05, (now - last) / 1000), real = now - last; last = now; if (document.hidden || S.paused) return; U.uTime.value += dt;
  if (S.lift) { S.lift.t += dt / 1.1; const k = 1 - Math.pow(1 - clamp(S.lift.t), 3); inside.group.position.y = center(S.res).y - (1 - k) * .0; if (S.lift.t >= 1) S.lift = null; }
  if (S.play) { S.play += dt; setHour(S.hour + dt * .62, true); if (S.hour >= 23.9) { S.play = 0; ui.playing(false); } } else if (S.live) { const d = new Date(), h = d.getHours() + d.getMinutes() / 60 + d.getSeconds() / 3600; if (Math.abs(h - S.hour) > .02) setHour(h < 5 ? h + 24 > 24 ? 24 : h : h); }
  if (S.fly) {
    const f = S.fly; f.t += dt / f.dur; const k = ease(clamp(f.t)); f.mid?.(k); arcPos(f.a.p, f.b.p, k, cam.position); cam.quaternion.slerpQuaternions(f.a.q, f.b.q, k); S.fovBase = lerp(f.a.fov, f.b.fov, k); if (f.t >= 1) { S.fly = null; f.end(); }
  } else {
    rig.gaz += rig.spin * dt; const k = 1 - Math.exp(-dt * 7); rig.az += (rig.gaz - rig.az) * k; rig.el += (rig.gel - rig.el) * k; if (rig.type === 'orbit') rig.r += (rig.gr - rig.r) * k; if (rig.gfov) rig.fov += (rig.gfov - rig.fov) * k; pose(rig, tmpP); cam.position.copy(tmpP.p); cam.quaternion.copy(tmpP.q); S.fovBase = tmpP.fov;
    if (rig.type === 'look' && !S.drag) { cam.position.y += Math.sin(now * .0006) * .006; }
  }
  cam.fov = aspectFov(S.fovBase); if (S.mode === 'tower' || S.mode === 'arrival' || S.mode === 'intro') cam.position.y = Math.max(cam.position.y, S.mode === 'tower' ? 7 : 1.1); land.lod(cam.position, lodQ()); inside.tick(U.uTime.value);
  // hover
  if (S.mode === 'tower' && !S.fly) { let r = S.listHover || null; if (!r && ptr.over && !S.drag) r = pickFloor(ptr.x, ptr.y); if (r !== S.hover && (ptr.over || S.listHover || !matchMedia('(pointer:coarse)').matches)) S.hover = r; canvas.style.cursor = r ? 'pointer' : ''; S.hk = lerp(S.hk || 0, S.hover ? 1 : 0, 1 - Math.exp(-dt * 9)); if (S.hover) S.hLast = S.hover; if (S.hLast) tower.hover(S.hLast.tower, S.hLast.level, S.hk); ui.card(S.hover, S.hover && project(center(S.hover).add(new THREE.Vector3(S.hover.tower === 'B' ? 14.5 : -14.5, 1.8, 6)))); } else { canvas.style.cursor = ''; ui.card(null); if (S.hk) { S.hk = 0; tower.hover(null, 0, 0); } }
  if (S.mode === 'room' && !S.fly) ui.spots(roomSpots(), ((-rig.az * 180 / Math.PI) % 360 + 360) % 360); else if (S.mode === 'arrival' && !S.fly) ui.spots(ARRIVAL.filter(a => a !== S.spot).map(a => ({ id: a.id, name: a.name, ...project(a.id === 'fountain' ? new THREE.Vector3(0, 4.6, 58) : a.id === 'entrance' ? new THREE.Vector3(2, 4.6, 19) : new THREE.Vector3(41, 6.6, 30)) }))); else ui.spots([]);
  if (S.mode === 'room' && S.probe && (S.probe > 1 || now - (S.pt || 0) > 220)) { S.pt = now; S.probe--; if (shadowDirty) fitShadow(); const e = rig.eye.clone(); inside.probe(e.lerp(tmp.copy(inside.group.position).setY(e.y), .25)); }
  else if (S.mode === 'floor' && S.probe) { S.probe = 0; for (const m of inside.cur.mats) if (m.isMeshStandardMaterial) { m.envMap = sky.env.texture; m.envMapIntensity = .45; } }
  render(dt);
  // frame rate, with an automatic step down when the machine cannot keep up
  acc += real; frames++; slowest = Math.max(slowest, real); if (acc > 1000) { S.fps = frames * 1000 / acc; S.worst = slowest; acc = 0; frames = 0; slowest = 0; const fpsEl = $('#fps'); if (fpsEl) fpsEl.textContent = `${S.fps.toFixed(0)} fps  q${S.q} x${S.dpr.toFixed(2)}  ${renderer.info.render.calls} calls  ${(renderer.info.render.triangles / 1e6).toFixed(2)}M tris`; if (!S.lock && document.hasFocus() && !S.fly && S.mode !== 'intro') { slow = S.fps < 34 ? slow + 1 : 0; if (slow >= 3) { slow = 0; if ((S.scale || 1) > .72) S.scale = (S.scale || 1) * .84; else if (S.q > 0) { S.q--; S.scale = 1; post.quality(S.q); } resize(); land.lod(cam.position, lodQ(), true); } } }
}
const project = p => { const v = p.project(cam); return { x: (v.x * .5 + .5) * W, y: (.5 - v.y * .5) * H, on: v.z < 1 && Math.abs(v.x) < .96 && Math.abs(v.y) < .9 }; };
function roomSpots() { const s = S.res.tower === 'A' ? -1 : 1, c = center(S.res), here = b2t(...S.room.eye); return inside.cur.info.rooms.filter(r => r !== S.room).map(r => { const p = b2t(...r.eye), d = p.distanceTo(here); p.y = 1.35; p.x *= s; return { id: r.id, name: r.name, d, ...project(p.add(c)) }; }); }

// ------------------------------------------------------------------ start
export const ready = (async () => {
  { if (Q.has('q')) { S.q = +Q.get('q'); S.lock = true; }
    const gi = renderer.getContext().getExtension('WEBGL_debug_renderer_info'), gpu = S.gpu = gi ? renderer.getContext().getParameter(gi.UNMASKED_RENDERER_WEBGL) : ''; const phone = matchMedia('(pointer:coarse)').matches && Math.min(screen.width, screen.height) < 820; if (!Q.has('q')) { if (/swiftshader|software|basic render/i.test(gpu)) S.q = 0; else if (phone || /intel(?!.*arc)|uhd|iris|mali|adreno/i.test(gpu)) S.q = 1; }
    await Promise.all(load);
    for (const n of ['terrain_a', 'terrain_b', 'terrain_c']) { T[n].colorSpace = THREE.NoColorSpace; T[n].anisotropy = 4; } T.terrain_c.wrapS = T.terrain_c.wrapT = THREE.RepeatWrapping; T.clouds.colorSpace = THREE.NoColorSpace; T.clouds.wrapS = THREE.RepeatWrapping; T.clouds.anisotropy = 4;
    for (const n of ['leafy_grass_d', 'sparse_grass_d', 'sand_01_d', 'clean_asphalt_d', 'walnut_veneer_d']) { T[n].wrapS = T[n].wrapT = THREE.RepeatWrapping; T[n].anisotropy = 8; T[n].colorSpace = THREE.SRGBColorSpace; } for (const s of species) for (const k of 'cn') { T[`imp_${s}_${k}`].colorSpace = THREE.NoColorSpace; T[`imp_${s}_${k}`].generateMipmaps = true; }
    // small tiling noise used by water, clouds, fire and ground
    { const n = 256, d = new Uint8Array(n * n * 4), F = (x, y, f, s) => { const X = x / n * f, Y = y / n * f, i = Math.floor(X), j = Math.floor(Y), a = X - i, b = Y - j, h = (p, q) => { const v = Math.sin(((p % f + f) % f) * 127.1 + ((q % f + f) % f) * 311.7 + s * 74.7) * 43758.5453; return v - Math.floor(v); }, u = a * a * (3 - 2 * a), w = b * b * (3 - 2 * b); return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - w) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * w; }; for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) for (let c = 0; c < 3; c++) { let v = 0, a = .5, f = 4; for (let o = 0; o < 5; o++) { v += a * F(x, y, f, c * 9 + o); a *= .5; f *= 2; } d[(y * n + x) * 4 + c] = v / .97 * 255; d[(y * n + x) * 4 + 3] = 255; } const t = new THREE.DataTexture(d, n, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; U.uNoise.value = t; }
    sky = new Sky(renderer, scene, T); if (Q.has('date')) sky.date = new Date(Q.get('date') + 'T12:00'); land = new Land(scene, T, jTer); post = new Post(renderer, scene, cam); planar = new Planar(renderer); post.quality(S.q);
    const mats = exteriorMaterials(T, tex); arrival = new Arrival(scene, jExt, { tex }, land); land.trees(models, T, jTree, jExt.trees, (x, z) => arrival.road(x, z) || (Math.abs(x) < 62 && z > -34 && z < 34)); tower = new Tower(scene, gExt, jExt, mats, T, land.shrubGeometry()); land.city(); arrival.props(gCar, models);
    const lamps = []; for (const L of [jTer.avenue, jTer.road2]) for (let i = 0; i < L.length - 1; i++) { const [a, b] = [L[i], L[i + 1]], dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz), n = Math.max(1, Math.round(l / 24)); for (let k = 0; k < n; k++) for (const s of [-1, 1]) lamps.push([a[0] + dx * k / n - dz / l * 9.6 * s, 6.5, a[1] + dz * k / n + dx / l * 9.6 * s]); } for (const [x, y] of jExt.bollards) lamps.push([x, .85, -y]); land.lamps(lamps);
    inside = new Interior(renderer, scene, { tex, raw, gltf, base, cam }); ui = new UI({ S, goTower, goFloor, goRoom, goArrival, turn, setHour: h => { S.live = false; S.play = 0; ui.playing(false); setHour(h, true); }, settle: () => { S.probe = 2; }, play: () => { S.live = false; S.play = S.play ? 0 : 1; if (S.play && S.hour > 23) setHour(6); ui.playing(!!S.play); }, now: () => { S.play = 0; ui.playing(false); S.live = !S.live; ui.time(S.hour, S.live); }, arrivalThumbs, center, finish: f => inside.finish(f) }); hub.ui = ui; inside.scheme = hub.finish;
    // the page opens in late-afternoon light, wherever that falls on today's date
    let h0 = 12.5; { const v = new THREE.Vector3(); while (h0 < 18 && sunAt(h0, sky.date, v).y > .40) h0 += 1 / 12; } S.h0 = h0; resize(); addEventListener('resize', resize); setHour(Q.has('t') ? +Q.get('t') : h0);
    Object.assign(rig, { type: 'orbit', t: new THREE.Vector3(0, 44, 0), r: 330, az: -2.35, el: .30, gaz: -2.35, gel: .30, gr: 330, fov: 33 }); pose(rig, tmpP); cam.position.copy(tmpP.p); cam.quaternion.copy(tmpP.q); S.fovBase = 33; mode('intro'); land.lod(cam.position, lodQ(), true); shadowDirty = true; fitShadow(); await inside.warm(scene); render(0); step();
    document.body.classList.add('ready'); window.__app = { S, rig, cam, scene, renderer, goTower, goFloor, goRoom, goArrival, setHour, resOf, tower, land, inside, arrival, sky, U, post, render, resize, RES };
    requestAnimationFrame(t => { last = t; tick(t); }); mode('tower'); ui.view('tower', S); const direct = /^#\/(view|arrival)/.test(location.hash) || S.paused; S.cut = direct; const opening = fly(homeRig(), 6.2); S.cut = false; if (direct) await opening;
    const idle = window.requestIdleCallback || (f => setTimeout(f, 600)); idle(async () => { if (!Q.has('nopre')) { await inside.load('residence'); await inside.load('penthouse'); } });
    return Object.assign(window.__app, { pause: () => { S.paused = true; }, resume: () => { if (S.paused) { S.paused = false; last = performance.now(); resize(); } }, finish: f => { inside.finish(f); S.probe = 2; }, cutTo: v => { S.cut = v; } });
  }
})();
