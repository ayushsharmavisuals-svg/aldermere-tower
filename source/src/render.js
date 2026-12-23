// Planar reflections and the final image: ambient occlusion, bloom, tone and grain.
import * as THREE from 'three';
import { EffectComposer, RenderPass, EffectPass, Effect, BloomEffect, SMAAEffect } from 'postprocessing';
import { N8AOPostPass } from 'n8ao';
import { U, LAYER } from './shared.js';

export class Planar {
  constructor(r) { this.r = r; this.rt = new THREE.WebGLRenderTarget(16, 16, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, samples: 0 }); this.cam = new THREE.PerspectiveCamera(); this.cam.matrixAutoUpdate = false; this.plane = new THREE.Plane(); this.q = new THREE.Vector4(); this.cp = new THREE.Vector4(); this.S = new THREE.Matrix4(); }
  size(w, h) { this.rt.setSize(Math.max(2, w | 0), Math.max(2, h | 0)); }
  render(scene, cam, y, layers, hide) {
    if (cam.position.y < y + .02) { U.uPlanarOn.value = 0; return false; } const c = this.cam; cam.updateMatrixWorld(); c.projectionMatrix.copy(cam.projectionMatrix);
    this.S.set(1, 0, 0, 0, 0, -1, 0, 2 * y, 0, 0, 1, 0, 0, 0, 0, 1);                      // mirror in y, then flip local y to keep the winding
    c.matrixWorld.multiplyMatrices(this.S, cam.matrixWorld).multiply(new THREE.Matrix4().makeScale(1, -1, 1)); c.matrixWorldInverse.copy(c.matrixWorld).invert(); c.position.setFromMatrixPosition(c.matrixWorld); c.matrixWorldAutoUpdate = false;
        const flipP = new THREE.Matrix4().copy(c.projectionMatrix).multiply(c.matrixWorldInverse); U.uPlanarM.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(flipP); U.uPlanar.value = this.rt.texture;
    // clip everything below the plane with an oblique near plane
    const p = this.plane.set(new THREE.Vector3(0, 1, 0), -(y + .004)).clone().applyMatrix4(c.matrixWorldInverse), P = c.projectionMatrix.elements, q = this.q; this.cp.set(p.normal.x, p.normal.y, p.normal.z, p.constant);
    q.x = (Math.sign(this.cp.x) + P[8]) / P[0]; q.y = (Math.sign(this.cp.y) + P[9]) / P[5]; q.z = -1; q.w = (1 + P[10]) / P[14]; this.cp.multiplyScalar(2 / this.cp.dot(q)); P[2] = this.cp.x; P[6] = this.cp.y; P[10] = this.cp.z + 1; P[14] = this.cp.w; c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    c.layers.disableAll(); layers.forEach(l => c.layers.enable(l)); const v = hide.map(o => o.visible); hide.forEach(o => { o.visible = false; }); U.uPlanarOn.value = 0; const pt = U.uPlanar.value; U.uPlanar.value = U.uNoise.value; const t = this.r.getRenderTarget();
    this.r.setRenderTarget(this.rt); this.r.clear(); this.r.render(scene, c); this.r.setRenderTarget(t); U.uPlanar.value = pt; hide.forEach((o, i) => { o.visible = v[i]; }); U.uPlanarOn.value = 1; U.uPlanarY.value = y; return true;
  }
}

class Finish extends Effect {
  constructor() {
    super('Finish', `uniform float ex,vig,gr,tm,warm,ct; vec3 hill(vec3 v){ v=mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777)*v; vec3 a=v*(v+.0245786)-.000090537,b=v*(.983729*v+.4329510)+.238081; v=a/b; return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*v,0.,1.); }
      vec3 soft(vec3 c){ float l=dot(c,vec3(.2126,.7152,.0722)); vec3 a=hill(c*1.55); float m=max(c.r,max(c.g,c.b)); vec3 n=c/(max(m,1e-5))*(m*(1.+m/16.)/(1.+m)); return mix(a,n,.66); }
      void mainImage(const in vec4 i,const in vec2 uv,out vec4 o){ vec3 c=clamp(i.rgb,0.,60.)*ex; vec2 q=uv-.5; c*=1.-vig*smoothstep(.25,.95,length(q*vec2(1.15,1.))*1.25); c=min(soft(c),1.); float l=dot(c,vec3(.2126,.7152,.0722)); c=mix(vec3(l),c,1.10); c=mix(c,c*c*(3.-2.*c),ct); c*=mix(vec3(1.),vec3(1.025,1.,.965),warm); float n=fract(sin(dot(gl_FragCoord.xy+tm,vec2(12.9898,78.233)))*43758.5453)-.5; c*=1.+n*gr*5.; o=vec4(clamp(c,0.,1.),1.); }`,
      { uniforms: new Map([['ex', new THREE.Uniform(1)], ['vig', new THREE.Uniform(.30)], ['gr', new THREE.Uniform(.010)], ['tm', new THREE.Uniform(0)], ['warm', new THREE.Uniform(1)], ['ct', new THREE.Uniform(.16)]]) });
  }
}
export class Post {
  constructor(r, scene, cam) {
    this.r = r; this.c = new EffectComposer(r, { frameBufferType: THREE.HalfFloatType, multisampling: 4 }); this.rp = new RenderPass(scene, cam); this.ao = new N8AOPostPass(scene, cam, 2, 2);
    Object.assign(this.ao.configuration, { aoRadius: 2, distanceFalloff: 1, intensity: 2.2, gammaCorrection: false, halfRes: false, depthAwareUpsampling: true, aoSamples: 16, denoiseSamples: 8, denoiseRadius: 12, transparencyAware: false });
    this.bloom = new BloomEffect({ intensity: .5, luminanceThreshold: 1.15, luminanceSmoothing: .35, mipmapBlur: true, radius: .72 }); this.fin = new Finish(); this.c.addPass(this.rp); this.c.addPass(this.ao); this.c.addPass(new EffectPass(cam, this.bloom, this.fin)); this.smaa = new EffectPass(cam, new SMAAEffect()); this.c.addPass(this.smaa);
  }
  set exposure(v) { this.fin.uniforms.get('ex').value = v; }
  size(w, h) { this.c.setSize(w, h, false); }
  quality(q) { this.c.multisampling = q > 1 ? 4 : 0; this.ao.enabled = q > 1; }
  room(on) { this.fin.uniforms.get('ct').value = on ? .16 : .34; Object.assign(this.ao.configuration, on ? { aoRadius: .55, intensity: 1.3 } : { aoRadius: 2.4, intensity: 1.8 }); }
  render(dt) { this.fin.uniforms.get('tm').value = (performance.now() * .05) % 1000; this.c.render(dt); }
}
export { LAYER };
