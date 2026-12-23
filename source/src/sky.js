// Live sky: the real sun path for the site and date, an atmosphere solved on the GPU, photographic clouds relit by that sun, stars.
import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { U, GLSL_SKY, clamp, smooth, lerp, LAYER } from './shared.js';

export const SITE = { lat: 25.1, noon: 12.35 };     // latitude and local solar noon
/** sun direction in page axes for a local clock hour (0-24) */
export function sunAt(hour, date, out = new THREE.Vector3()) {
  const start = new Date(date.getFullYear(), 0, 0), day = (date - start) / 864e5, dec = -23.44 * Math.cos((2 * Math.PI / 365) * (day + 10)) * Math.PI / 180;
  const H = (hour - SITE.noon) * 15 * Math.PI / 180, la = SITE.lat * Math.PI / 180, se = Math.sin(la) * Math.sin(dec) + Math.cos(la) * Math.cos(dec) * Math.cos(H), el = Math.asin(se);
  const az = Math.atan2(-Math.cos(dec) * Math.sin(H), Math.sin(dec) * Math.cos(la) - Math.cos(dec) * Math.sin(la) * Math.cos(H));   // from north, clockwise
  return out.set(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el));
}
const ATM = /* glsl */`
const float Rg=6360., Rt=6460.; const vec3 bR=vec3(5.8e-3,13.5e-3,33.1e-3); const float bM=5.2e-3; const vec3 bO=vec3(.65e-3,1.88e-3,.085e-3);
float hit(vec3 o,vec3 d,float r){ float b=dot(o,d),c=dot(o,o)-r*r,h=b*b-c; if(h<0.) return -1.; h=sqrt(h); float t=-b-h; return t>0.?t:(-b+h>0.?-b+h:-1.); }
vec3 dens(float h){ return vec3(exp(-h/8.),exp(-h/1.3),max(0.,1.-abs(h-25.)/15.)); }
vec3 trans(vec3 p,vec3 d){ float t=hit(p,d,Rt); vec3 o=vec3(0.); float st=t/8.; for(int i=0;i<8;i++){ vec3 q=p+d*(float(i)+.5)*st; o+=dens(max(0.,length(q)-Rg))*st; } return exp(-(bR*o.x+vec3(bM*1.1)*o.y+bO*o.z)); }
vec3 atmosphere(vec3 d,vec3 s){ vec3 o=vec3(0.,Rg+.12,0.); float t=hit(o,d,Rt),g=hit(o,d,Rg); if(g>0.) t=min(t,g); float mu=dot(d,s); float pr=.0597*(1.+mu*mu); float gg=.76; float pm=.1194*((1.-gg*gg)*(1.+mu*mu))/((2.+gg*gg)*pow(1.+gg*gg-2.*gg*mu,1.5));
  vec3 L=vec3(0.),T=vec3(1.); float st=t/20.; for(int i=0;i<20;i++){ vec3 p=o+d*(float(i)+.5)*st; float h=length(p)-Rg; vec3 q=dens(max(h,0.)); vec3 ex=bR*q.x+vec3(bM*1.1)*q.y+bO*q.z; vec3 sT=trans(p,s); float sh=hit(p,s,Rg)>0.?0.:1.;
    vec3 sR=bR*q.x,sM=vec3(bM)*q.y; vec3 ms=(sR+sM)*.085*exp(-(1.-max(s.y,-.3))*1.)*smoothstep(-.20,.25,s.y); vec3 S=(sR*pr+sM*pm)*sT*sh+ms; vec3 a=exp(-ex*st); L+=T*S*(1.-a)/max(ex,vec3(1e-7)); T*=a; }
  return L*20.; }`;

export class Sky {
  constructor(renderer, scene, tex) {
    this.r = renderer; this.scene = scene; this.date = new Date(); this.sun = new THREE.Vector3(); this.pmrem = new THREE.PMREMGenerator(renderer);
    this.lut = new THREE.WebGLRenderTarget(512, 256, { type: THREE.HalfFloatType, depthBuffer: false, wrapS: THREE.RepeatWrapping, minFilter: THREE.LinearFilter }); U.uSkyLUT.value = this.lut.texture;
    this.quad = new FullScreenQuad(new THREE.ShaderMaterial({
      uniforms: { uSunDir: { value: this.sun }, uNight: U.uNight, uMoon: { value: new THREE.Vector3(.35, .55, .5).normalize() } }, vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position=vec4(position.xy,0.,1.); }',
      fragmentShader: `varying vec2 u; uniform vec3 uSunDir,uMoon; uniform float uNight; ${ATM}
      void main(){ float a=(u.x-.5)*6.2831853, k=u.y*2.-1., e=sign(k)*k*k*1.5707963; vec3 d=vec3(sin(a)*cos(e),sin(e),-cos(a)*cos(e)); vec3 g=vec3(0.);
        vec3 up=normalize(vec3(d.x,max(d.y,.004),d.z)); vec3 c=atmosphere(up,uSunDir)*vec3(1.06,.95,1.06); c/=1.+.30*dot(c,vec3(.3,.5,.2)); { float cl=dot(c,vec3(.3,.55,.15)); c=max(mix(vec3(cl),c,mix(1.,mix(1.42,1.10,pow(1.-clamp(up.y,0.,1.),9.)),smoothstep(-.05,.30,uSunDir.y))),0.); c*=mix(.62,.72,pow(1.-clamp(up.y,0.,1.),6.)); }
        float nh=pow(1.-clamp(up.y,0.,1.),5.); vec3 nite=mix(vec3(.0050,.0110,.030),vec3(.020,.029,.055),nh)+vec3(.050,.026,.012)*pow(1.-clamp(up.y,0.,1.),16.)*(.55+.45*dot(normalize(vec2(up.x,-up.z)),vec2(0.,1.)));
        c+=nite*uNight; if(d.y<0.){ vec3 gr=atmosphere(vec3(0.,1.,0.),uSunDir)*.5+max(uSunDir.y,0.)*vec3(1.1,1.,.82)*1.2; vec3 ground=vec3(.095,.110,.055)*gr*1.5+vec3(.0012,.0018,.0026)*uNight; c=mix(c,ground,smoothstep(0.,-.05,d.y)); }
        gl_FragColor=vec4(c,1.); }` }));
    const g = new THREE.SphereGeometry(9000, 48, 32); this.cloudU = { uClouds: { value: tex.clouds }, uCloudSun: { value: new THREE.Color() }, uCloudAmb: { value: new THREE.Color() }, uRot: { value: .37 }, uCover: { value: 1 } };
    this.dome = new THREE.Mesh(g, new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false, uniforms: { ...this.cloudU, uSkyLUT: U.uSkyLUT, uSunDir: { value: this.sun }, uSunCol: U.uSunCol, uNight: U.uNight, uTime: U.uTime, uDisc: { value: 1 } },
      vertexShader: 'varying vec3 d; void main(){ d=position; vec4 p=projectionMatrix*viewMatrix*vec4(position+cameraPosition,1.); gl_Position=p.xyww; gl_Position.z*=.99999; }',
      fragmentShader: `varying vec3 d; uniform sampler2D uClouds; uniform vec3 uSunDir,uSunCol,uCloudSun,uCloudAmb; uniform float uNight,uTime,uRot,uCover,uDisc; ${GLSL_SKY}
      float h3(vec3 p){ p=fract(p*.3183+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
      void main(){ vec3 v=normalize(d); vec3 c=skyAt(v); float mu=dot(v,uSunDir);
        if(uDisc>.5){ c+=uSunCol*smoothstep(.99993,.99997,mu)*60.*step(0.,v.y); }
        vec3 s=v*190.; vec3 i=floor(s); float st=h3(i); vec3 fp=fract(s)-.5; float tw=.6+.4*sin(uTime*(1.+st*3.)+st*90.); c+=uNight*uNight*step(.9965,st)*smoothstep(.34,.0,length(fp))*tw*vec3(.75,.85,1.)*.35*smoothstep(.02,.35,v.y);
        float e=asin(clamp(v.y,0.,1.))/1.5707963; float a=atan(v.x,-v.z)/6.2831853+.5+uRot+uTime*.000055; vec4 k=textureGrad(uClouds,vec2(a,clamp(e,.002,.998)),dFdx(vec2(0.,e))+vec2(fwidth(v.x)*.12,0.),dFdy(vec2(0.,e)));
        float al=k.r*smoothstep(-.002,.045,v.y)*uCover; float ph=.55+.9*pow(max(mu*.5+.5,0.),6.)+2.6*pow(max(mu,0.),60.); vec3 cl=uCloudAmb*(.55+.6*k.g)+uCloudSun*ph*(.12+1.05*k.g*k.g); vec3 hz=skyAt(normalize(vec3(v.x,.05,v.z)));
        cl=mix(hz,cl,smoothstep(.0,.22,v.y)*.86+.10); c=mix(c,cl,al*.94); gl_FragColor=vec4(c,1.); }` }));
    this.dome.frustumCulled = false; this.dome.renderOrder = -10; this.dome.layers.enable(LAYER.FAR); this.dome.layers.enable(LAYER.ROOM); scene.add(this.dome);
    this.envScene = new THREE.Scene(); this.envDome = this.dome.clone(); { const m = this.dome.material; this.envDome.material = new THREE.ShaderMaterial({ side: m.side, depthWrite: false, vertexShader: m.vertexShader, fragmentShader: m.fragmentShader, uniforms: { ...m.uniforms, uDisc: { value: 0 } } }); } this.envDome.layers.set(0); this.envScene.add(this.envDome);
    this.light = new THREE.DirectionalLight(0xffffff, 1); this.light.castShadow = true; this.light.shadow.mapSize.set(4096, 4096); this.light.shadow.bias = -.0004; this.light.shadow.normalBias = .06; this.light.shadow.autoUpdate = false; this.light.layers.enableAll(); scene.add(this.light, this.light.target);
    this.hour = -1;
  }
  /** transmittance along the sun ray, same constants as the shader */
  static sunColor(y) {
    const p = Math.max(y, -.02), m = 1 / (p + .15 * Math.pow(93.885 - Math.acos(clamp(p, -1, 1)) * 57.2958, -1.253)), am = Math.min(m, 38), R = [.0464, .108, .265], O = [.0098, .028, .0013], M = .0074;
    const f = smooth(-.018, .03, y); return new THREE.Color(...R.map((r, i) => Math.exp(-am * (r * 1.06 + O[i] * .7 + M)) * f));
  }
  set(hour) {
    this.hour = hour; sunAt(hour, this.date, this.sun); const y = this.sun.y, night = smooth(.06, -.16, y); U.uNight.value = night; U.uSunDir.value.copy(this.sun);
    const sc = Sky.sunColor(y), I = 9.4; this.night = night; U.uSunCol.value.copy(sc).multiplyScalar(I);
    // after sunset the same light becomes a faint moon so night still has form
    const moon = night > .6 && y < -.03; this.moon = moon; this.lightDir = moon ? new THREE.Vector3(.42, .62, .52).normalize() : this.sun.clone().setY(Math.max(y, .012)).normalize();
    this.light.color.copy(moon ? new THREE.Color(.45, .6, 1) : sc); this.light.intensity = moon ? .085 * smooth(.6, 1, night) : I;
    this.quad.render && (this.r.setRenderTarget(this.lut), this.quad.render(this.r), this.r.setRenderTarget(null));
    const day = smooth(-.12, .25, y); U.uSkyAvg.value.setRGB(lerp(.0045, .40, day), lerp(.0075, .455, day), lerp(.016, .60, day)); const du = smooth(-.14, 0, y) * smooth(.34, .04, y); U.uSkyAvg.value.lerp(new THREE.Color(.20, .17, .24).multiplyScalar(.25 + .75 * day), du * .75);
    this.cloudU.uCloudSun.value.copy(Sky.sunColor(Math.max(y + .045, .001))).multiplyScalar(1.75 * smooth(-.09, .05, y)); this.cloudU.uCloudAmb.value.copy(U.uSkyAvg.value).multiplyScalar(.95).add(new THREE.Color(.012, .010, .011).multiplyScalar(night));
    const old = this.env; this.env = this.pmrem.fromScene(this.envScene, 0, 1, 20000); this.scene.environment = this.env.texture; this.scene.environmentIntensity = 1; old && old.dispose();
  }
  /** fit the shadow frustum around a sphere */
  fit(center, radius, depth = 260) {
    const l = this.light, c = l.shadow.camera; l.target.position.copy(center); l.position.copy(center).addScaledVector(this.lightDir, depth); l.target.updateMatrixWorld(); l.updateMatrixWorld();
    c.left = c.bottom = -radius; c.right = c.top = radius; c.near = 1; c.far = depth * 2 + 60; c.updateProjectionMatrix(); l.shadow.normalBias = radius > 60 ? .10 : .018; l.shadow.bias = radius > 60 ? -.00025 : -.00012; l.shadow.radius = radius > 60 ? 1.6 : 2.6; l.shadow.needsUpdate = true;
  }
}
