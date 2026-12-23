// Uniforms shared by every material, plus the shader patch that adds baked light, haze, cloud shade and floor reflections.
import * as THREE from 'three';

export const U = {
  uTime: { value: 0 }, uSunDir: { value: new THREE.Vector3(0, 1, 0) }, uSunCol: { value: new THREE.Color() }, uSkyAvg: { value: new THREE.Color() },
  uSkyLUT: { value: null }, uHaze: { value: 1 / 5200 }, uNight: { value: 0 }, uNoise: { value: null }, uCloudShade: { value: .55 },
  uBakeSky: { value: new THREE.Color() }, uBakeSun: { value: new THREE.Color() }, uBakeLamp: { value: 1 }, uOpen: { value: 0 },
  uPlanar: { value: null }, uPlanarM: { value: new THREE.Matrix4() }, uPlanarOn: { value: 0 }, uPlanarY: { value: 0 },
};
export const LAYER = { ALL: 0, FAR: 2, ROOM: 3 };
export const GLSL_SKY = /* glsl */`
uniform sampler2D uSkyLUT;
vec2 skyUV(vec3 d){ float e=asin(clamp(d.y,-1.,1.))/1.5707963; return vec2(atan(d.x,-d.z)/6.2831853+.5, .5+.5*sign(e)*sqrt(abs(e))); }
vec3 skyAt(vec3 d){ return textureLod(uSkyLUT,skyUV(d),0.).rgb; }`;
const HAZE = /* glsl */`
  { vec3 hv=vWP-cameraPosition; float hd=length(hv); vec3 hdv=hv/max(hd,1e-3); float k=uHaze*hd; float up=clamp(hdv.y,-1.,1.);
    float hf=exp(-max(cameraPosition.y,0.)/900.)*(1.-exp(-hd*max(up,.0005)/420.))/max(hd*max(up,.0005)/420.,1e-4); if(up<=0.) hf=1.;
    float f=1.-exp(-k*hf); vec3 hc=skyAt(normalize(vec3(hdv.x,max(.035,up*.5),hdv.z))); gl_FragColor.rgb=mix(gl_FragColor.rgb,hc,clamp(f,0.,.94)*gl_FragColor.a+0.); }`;

let uid = 0; const sigs = {};
/** opts: bake 'L' | 'V', haze, planar (reflection strength), vert / color / rough / emit / end : extra GLSL, uniforms */
export function patch(mat, o = {}) {
  const sig = JSON.stringify(o, (k, v) => k === 'uniforms' ? Object.keys(v) : v), key = 'p' + (sigs[sig] ??= uid++);
  mat.onBeforeCompile = s => {
    for (const k in U) s.uniforms[k] = U[k];
    if (o.uniforms) Object.assign(s.uniforms, o.uniforms);
    let v = s.vertexShader, f = s.fragmentShader;
    v = v.replace('#include <common>', `#include <common>
      varying vec3 vWP; ${o.bake === 'L' ? 'attribute vec2 aLM; varying vec2 vLM;' : ''}${o.bake === 'V' ? 'attribute vec4 aBake; varying vec3 vBk;' : ''} uniform float uTime; ${o.vertHead || ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
      ${o.vert || ''}`)
      .replace('#include <project_vertex>', `#include <project_vertex>
      { vec4 wq=vec4(transformed,1.);
      #ifdef USE_INSTANCING
        wq=instanceMatrix*wq;
      #endif
      vWP=(modelMatrix*wq).xyz; } ${o.bake === 'L' ? 'vLM=aLM;' : ''}${o.bake === 'V' ? 'vBk=aBake.rgb;' : ''}`);
    f = f.replace('#include <common>', `#include <common>
      varying vec3 vWP; vec3 gSun=vec3(0.); uniform float uTime,uHaze,uNight,uCloudShade,uBakeLamp,uOpen,uPlanarOn,uPlanarY; uniform vec3 uSunDir,uSunCol,uSkyAvg,uBakeSky,uBakeSun; uniform sampler2D uNoise,uPlanar; uniform mat4 uPlanarM;
      ${GLSL_SKY}
      ${o.bake === 'L' ? 'varying vec2 vLM; uniform sampler2D lmSky,lmSun,lmLamp;' : ''}${o.bake === 'V' ? 'varying vec3 vBk;' : ''}
      float cloudShade(vec3 p){ vec2 q=(p.xz-uSunDir.xz/max(uSunDir.y,.12)*(p.y))/1500.+uTime*vec2(.0011,.0005); float c=texture2D(uNoise,q).r; return 1.-uCloudShade*smoothstep(.50,.66,c)*smoothstep(110.,260.,length(p.xz)); }
      ${o.head || ''}`)
      .replace('#include <map_fragment>', `#include <map_fragment>
      ${o.color || ''}`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
      ${o.rough || ''}`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      ${o.emit || ''}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      ${o.normal || ''}`)
      .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace(/(directLight\.color \*= \( directLight\.visible && receiveShadow \) \? getShadow\([^;]*;)/, `$1
      ${o.shade === false ? '' : 'directLight.color*=cloudShade(vWP);'} gSun=directLight.color;`))
      .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
      ${o.bake ? `{ vec3 bS,bB,bL; ${o.bake === 'L' ? 'bS=texture2D(lmSky,vLM).rgb; bB=texture2D(lmSun,vLM).rgb; bL=texture2D(lmLamp,vLM).rgb; bS*=bS*bS*3.; bB*=bB*bB*3.; bL*=bL*bL*3.;' : 'vec3 q=vBk*vBk*vBk*3.; bS=q.xxx; bB=q.yyy*vec3(1.,.94,.86); bL=q.zzz*vec3(1.05,.86,.66);'}
        bL=mix(vec3(dot(bL,vec3(.36,.5,.14))),bL,mix(.5,.85,uNight)); irradiance=PI*(bS*uBakeSky+bB*uBakeSun+bL*uBakeLamp); irradiance+=uOpen*PI*uSkyAvg*(.35+.65*clamp(bS.g*2.2,0.,1.))*(.55+.45*geometryNormal.y);
        iblIrradiance=vec3(0.); float oc=clamp(dot(bS*2.+bL*1.5+bB,vec3(.8)),0.,1.); radiance*=mix(.25,1.,oc); }` : ''}
      ${o.maps || ''}`)
      .replace('#include <opaque_fragment>', `${o.planar ? `if(uPlanarOn>.5 && abs(vWP.y-uPlanarY)<.12){ vec4 pc=uPlanarM*vec4(vWP,1.); vec2 pu=pc.xy/pc.w; float ndv=clamp(dot(normalize(vViewPosition),normal),0.,1.); float F=.045+.955*pow(1.-ndv,4.2); vec3 pr=vec3(0.); float pwt=0.; float ds=length(vViewPosition);
        vec2 jn=(normal.xy-normalize((viewMatrix*vec4(0.,1.,0.,0.)).xyz).xy)*.05; for(int i=0;i<7;i++){ float a=float(i)*2.4+fract(sin(dot(gl_FragCoord.xy,vec2(12.98,78.2)))*43758.5)*6.28; float r=sqrt(float(i)/7.)*(.0035+roughnessFactor*.014); pr+=min(textureLod(uPlanar,pu+jn+vec2(cos(a),sin(a)*1.6)*r,1.+roughnessFactor*4.5).rgb,vec3(6.)); pwt+=1.; }
        pr/=pwt; pr=mix(vec3(dot(pr,vec3(.3,.55,.15)))*vec3(1.04,1.,.95),pr,.48); float pk=F*${(+o.planar).toFixed(2)}*(1.-roughnessFactor*.55); outgoingLight=outgoingLight-reflectedLight.indirectSpecular*.9+pr*pk; }` : ''}
      ${o.end || ''}
      #include <opaque_fragment>`)
      .replace('#include <fog_fragment>', 'gl_FragColor.rgb=clamp(gl_FragColor.rgb,vec3(0.),vec3(40.));' + (o.haze === false ? '' : HAZE));
    if (o.post) f = f.replace('#include <dithering_fragment>', `#include <dithering_fragment>
      ${o.post}`);
    s.vertexShader = v; s.fragmentShader = f; mat.userData.shader = s;
  };
  mat.customProgramCacheKey = () => key; return mat;
}
/** place a compressed geometry in the world, unpacking its integer attributes first */
export function place(geo, m) {
  const g = new THREE.BufferGeometry(); if (geo.index) g.setIndex(geo.index); const v = new THREE.Vector4();
  for (const k in geo.attributes) { const a = geo.attributes[k]; if (k === 'position' || k === 'normal' || k === 'uv' || a.isInterleavedBufferAttribute) { const n = a.itemSize, o = new Float32Array(a.count * n); for (let i = 0; i < a.count; i++) for (let c = 0; c < n; c++) o[i * n + c] = a.getComponent(i, c); g.setAttribute(k, new THREE.BufferAttribute(o, n)); } else g.setAttribute(k, a); }
  g.applyMatrix4(m); return g;
}
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const ease = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
export const b2t = (x, y, z = 0) => new THREE.Vector3(x, z, -y);      // Blender axes to page axes
export function rnd(seed) { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
