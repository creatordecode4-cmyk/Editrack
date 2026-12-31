// The lab: baked light in three channels (R sky, G ceiling lamps, B equipment glow) + real-time sun + room reflections.
import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { Screens } from './screens.js';
const A = './assets/', ROOM = { min: new T.Vector3(-7, 0, -4.5), max: new T.Vector3(7, 3.1, 4.5) }, S = T.MathUtils.smoothstep;
export const WINDOWS = [[-5.9, 1.5], [-2.9, 2.3], [-.1, 2.3], [2.7, 2.3], [5.5, 1.5]];

function glowTex() {   // hot tube seen through a round window
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), r = g.createRadialGradient(64, 64, 6, 64, 64, 62); r.addColorStop(0, '#ffc46a'); r.addColorStop(.45, '#ff8a2a'); r.addColorStop(.8, '#d8480c'); r.addColorStop(1, '#5a1602'); g.fillStyle = r; g.beginPath(); g.arc(64, 64, 62, 0, 7); g.fill(); const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; return t;
}
export class World {
  constructor(renderer) {
    this.r = renderer; this.T = []; this.off = 0; this.door01 = true; this.scene = new T.Scene(); this.scene.fog = new T.FogExp2(0xffffff, .011); this.time = 8.4; this.lampMode = 'auto'; this.lamp = 1; this.door = 0; this.doorV = 0;
    this.u = { uDay: { value: new T.Vector3() }, uLamp: { value: new T.Vector3() }, uGlow: { value: new T.Vector3() }, uCube: { value: Array.from({ length: 6 }, () => new T.Vector3()) }, uSpec: { value: 1 }, bakeMap: { value: null }, uBox: { value: 1 } };
  }
  async load(low, progress) {
    const L = new GLTFLoader(); L.setMeshoptDecoder(MeshoptDecoder); const tl = new T.TextureLoader(); let n = 0; const N = low ? 16 : 17, tick = x => { progress(++n / N); return x; };
    const tex = (f, srgb, o = {}) => tl.loadAsync(A + f + '.webp').then(t => { this.T.push(t); t.flipY = false; t.colorSpace = srgb ? T.SRGBColorSpace : T.NoColorSpace; if (o.wrap) t.wrapS = t.wrapT = T.RepeatWrapping; if (o.near) { t.minFilter = t.magFilter = T.NearestFilter; t.generateMipmaps = false; } else if (o.nomip) { t.generateMipmaps = false; t.minFilter = T.LinearFilter; } else t.anisotropy = 4; return tick(t); });
    const suf = low ? '_low' : '';
    const [manLow, lab, man, info, pal, palO, gfx, floor, floorO, ceil, pd, pn, pr, light, sky] = await Promise.all([low ? null : L.loadAsync(A + 'mannequin_low.glb').then(tick), L.loadAsync(A + 'lab' + suf + '.glb').then(tick), L.loadAsync(A + 'mannequin' + suf + '.glb').then(tick), fetch(A + 'lab.json').then(r => r.json()).then(tick), tex('pal', 1, { near: 1 }), tex('pal_orm', 0, { near: 1 }), tex('gfx', 1), tex('floor', 1, { wrap: 1 }), tex('floor_orm', 0, { wrap: 1 }), tex('ceil', 1, { wrap: 1 }), tex('props_d', 1), tex('props_n', 0), tex('props_r', 0), tex('light', 0, { nomip: 1 }), tex('sky', 1, { nomip: 1 })]);
    this.info = info; this.man = man; this.manLow = manLow; this.u.bakeMap.value = light; this.probe = Uint8Array.from(atob(info.probe.data), c => c.charCodeAt(0)); floor.anisotropy = 8;
    const std = o => new T.MeshStandardMaterial({ envMapIntensity: 1, ...o }); this.screens = new Screens(); this.lit = [];
    const mats = {
      pal: k => this.patch(std({ map: pal, roughnessMap: palO, metalnessMap: palO, metalness: 1, roughness: 1 }), k), gfx: () => this.patch(std({ map: gfx, roughness: .55 }), 'vert'),
      floor: () => this.patch(std({ map: floor, roughnessMap: floorO, roughness: 1 }), 'map'), wall: () => this.patch(std({ color: 0xdddfda, roughness: .82 }), 'map'), ceil: () => this.patch(std({ map: ceil, roughness: .9 }), 'map'),
      props: () => this.patch(std({ map: pd, normalMap: low ? null : pn, roughnessMap: pr, roughness: 1 }), 'vert')
    };
    if (mats.props && !low) pn.colorSpace = T.NoColorSpace;
    this.mPanel = new T.MeshBasicMaterial({ color: 0xffffff }); this.mHood = new T.MeshBasicMaterial({ color: 0xffffff }); this.mGlow = new T.MeshBasicMaterial({ map: glowTex(), alphaTest: .5 }); this.mScreen = new T.MeshBasicMaterial({ map: this.screens.tex });
    this.mGlass = new T.MeshStandardMaterial({ color: 0xbfd6d8, roughness: .06, metalness: 0, transparent: true, opacity: .10, side: T.DoubleSide, depthWrite: false, envMapIntensity: 1 }); this.glassPatch(this.mGlass);
    const flat = { panels: this.mPanel, hoodlamp: this.mHood, glow: this.mGlow, screens: this.mScreen, glass: this.mGlass, doorglass: this.mGlass }, cache = {}; this.doors = []; this.casters = [];
    lab.scene.updateMatrixWorld(true); const list = []; lab.scene.traverse(o => o.isMesh && list.push(o));
    for (const o of list) {
      const m = o.material.name, own = o.name.replace(/_\d+$/, ''), big = !!o.geometry.attributes.uv1, isDoor = /^door/.test(own) || /^door/.test(o.parent.name); const g = o.geometry;
      if (g.attributes.color) { g.setAttribute('bake', g.attributes.color); g.deleteAttribute('color'); }
      if (flat[m]) o.material = flat[m]; else { const k = m + (big ? 'B' : 'V'); o.material = cache[k] || (cache[k] = mats[m](big ? 'map' : 'vert')); }
      o.receiveShadow = !flat[m]; if (big) { o.castShadow = true; o.material.shadowSide = T.DoubleSide; this.casters.push(o); } if (isDoor) { o.userData.z = o.position.z; this.doors.push(o); if (m === 'pal') o.castShadow = true; } if (m === 'glass' || m === 'doorglass') o.renderOrder = 5;
      o.updateMatrix(); o.matrixAutoUpdate = isDoor;
    }
    this.scene.add(lab.scene); this.labRoot = lab.scene; this.solidMeshes = list.filter(o => o.castShadow);
    // thin window bars only for the sun shadow (cheap proxies)
    const bar = new T.MeshBasicMaterial({ colorWrite: false, depthWrite: false, shadowSide: T.FrontSide }), bg = new T.BoxGeometry(1, 1, 1), bars = []; for (const [x, w] of WINDOWS) { const k = w > 2 ? 2 : 1; for (let i = 0; i <= k + 1; i++) bars.push([x - w / 2 + w * i / (k + 1), 1.835, -4.6, .05, 1.57, .06]); }
    bars.push([0, 3.34, 0, 15.6, .44, 10.4]);   // thick roof, stops sun leaks along the ceiling edge
    const im = new T.InstancedMesh(bg, bar, bars.length), M = new T.Matrix4(); bars.forEach((b, i) => im.setMatrixAt(i, M.makeScale(b[3], b[4], b[5]).setPosition(b[0], b[1], b[2]))); im.castShadow = true; im.frustumCulled = false; this.scene.add(im); this.bars = im;
    this.mBack = new T.MeshBasicMaterial({ color: 0x777777 }); const bk = new T.InstancedMesh(bg, this.mBack, 5); [[0, 3.32, 0, 15.6, .42, 10.4], [7.15, 1.6, 4.65, .3, 3.4, .3], [-7.15, 1.6, 4.65, .3, 3.4, .3], [7.15, 1.6, -4.65, .3, 3.4, .3], [-7.15, 1.6, -4.65, .3, 3.4, .3]].forEach((b, i) => bk.setMatrixAt(i, M.makeScale(b[3], b[4], b[5]).setPosition(b[0], b[1], b[2]))); bk.frustumCulled = false; this.scene.add(bk);   // closes hairline seams so the bright sky never leaks through
    this.dome(sky, 60);
    this.sun = new T.DirectionalLight(0xffffff, 0); this.sun.castShadow = true; const c = this.sun.shadow.camera; c.left = -8.6; c.right = 8.6; c.top = 6; c.bottom = -6; c.near = 1; c.far = 34; this.sun.shadow.bias = -.0006; this.sun.shadow.normalBias = .025; this.scene.add(this.sun, this.sun.target);
    this.envRT = new T.WebGLCubeRenderTarget(128, { type: T.HalfFloatType, generateMipmaps: false }); this.cube = new T.CubeCamera(.05, 80, this.envRT); this.cube.position.set(0, 1.55, 0); this.pm = new T.PMREMGenerator(this.r); this.face = -1; this.envKey = null;
    this.people = []; this.light(); this.screens.draw(this, true); for (let i = 0; i < 2; i++) this.envNow(); return this;
  }
  // sky dome from an HDRI
  dome(tex, size) {
    this.sky = new T.Mesh(new T.SphereGeometry(size, 32, 20), new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, fog: false, uniforms: { map: { value: tex }, rot: { value: .72 }, tint: { value: new T.Vector3(1, 1, 1) }, hor: { value: new T.Vector3() }, night: { value: 0 } },
      vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader: `varying vec3 d;uniform sampler2D map;uniform vec3 tint,hor;uniform float night,rot;
      void main(){vec3 n=normalize(d);vec2 uv=vec2(fract(atan(n.z,n.x)*.15915494+rot),.5-asin(clamp(n.y,-1.,1.))*.31830989);vec3 c=textureLod(map,uv,0.).rgb;c=c*c*1.6+c*.35;float g=exp(-abs(n.y)*7.);vec3 o=c*tint+hor*g*smoothstep(-.02,.05,n.y);
      vec2 q=floor(vec2(atan(n.z,n.x)*90.,n.y*140.));float h=fract(sin(dot(q,vec2(12.9898,78.233)))*43758.5453);vec2 b=fract(vec2(atan(n.z,n.x)*90.,n.y*140.));if(n.y<.02&&n.y>-.05&&h>.93)o+=night*vec3(1.6,1.05,.5)*smoothstep(.5,.1,length(b-.5));
      gl_FragColor=vec4(o,1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` })); this.sky.position.y = 1.5; this.sky.renderOrder = -1; this.scene.add(this.sky);
  }
  glassPatch(m) { m.onBeforeCompile = s => { s.uniforms.uBox = this.u.uBox; this.boxEnv(s); s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', 'diffuseColor.a = clamp( .05 + .55 * pow( 1. - abs( dot( normalize( vViewPosition ), normal ) ), 4. ) + dot( totalSpecular, vec3( .33 ) ) * .5, 0., .85 );\n#include <opaque_fragment>'); }; }
  boxEnv(s) {   // parallax-corrected reflections: the probe is the room box
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp;').replace('#include <project_vertex>', '#include <project_vertex>\nvec4 wp0 = vec4( transformed, 1. );\n#ifdef USE_INSTANCING\nwp0 = instanceMatrix * wp0;\n#endif\nvWp = ( modelMatrix * wp0 ).xyz;');
    const b = 'reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );';
    const chunk = T.ShaderChunk.envmap_physical_pars_fragment.replace(b, b + '\n{ vec3 a_ = ( vec3( 7., 3.1, 4.5 ) - vWp ) / reflectVec, b_ = ( vec3( -7., 0., -4.5 ) - vWp ) / reflectVec; vec3 m_ = max( a_, b_ ); float t_ = max( min( min( m_.x, m_.y ), m_.z ), 0. ); reflectVec = normalize( mix( reflectVec, vWp + reflectVec * t_ - vec3( 0., 1.55, 0. ), uBox ) ); }');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp;\nuniform float uBox;').replace('#include <envmap_physical_pars_fragment>', chunk);
  }
  patch(m, kind) {
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, this.u); if (m.userData.cube) s.uniforms.uCube = m.userData.cube; this.boxEnv(s); const probe = kind === 'cube' || kind === 'probe';
      if (kind === 'map') s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 uv1;\ncentroid varying vec2 vBk;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvBk = uv1;');
      if (kind === 'vert') s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 bake;\nvarying vec3 vBk;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvBk = bake.rgb;');
      const src = { map: 'vec3 bk = texture2D( bakeMap, vBk ).rgb; bk *= bk;', vert: 'vec3 bk = vBk * vBk;' }[kind] || '';
      const L = probe ? 'vec3 wn = transformNormalByInverseViewMatrix( geometryNormal, viewMatrix ); vec3 n2 = wn * wn; vec3 bL = n2.x * ( wn.x > 0. ? uCube[0] : uCube[1] ) + n2.y * ( wn.y > 0. ? uCube[2] : uCube[3] ) + n2.z * ( wn.z > 0. ? uCube[4] : uCube[5] );' : src + ' vec3 bL = bk.r * uDay + bk.g * uLamp + bk.b * uGlow;';
      const chunk = `${L}\nirradiance += bL * PI;\n#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )\nradiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness ) * clamp( dot( bL, vec3( .33 ) ) * uSpec, .3, 1.1 );\n#endif\n`;
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform vec3 uDay, uLamp, uGlow, uCube[6]; uniform float uSpec; uniform sampler2D bakeMap;\n${kind === 'map' ? 'centroid varying vec2 vBk;' : kind === 'vert' ? 'varying vec3 vBk;' : ''}`).replace('#include <lights_fragment_maps>', chunk);
      if (kind === 'cube') s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = mix( vec3( dot( diffuseColor.rgb, vec3( .21, .72, .07 ) ) ), diffuseColor.rgb, .74 ) * 1.4;');   // soft pastel like the reference
    }; m.customProgramCacheKey = () => 'lab-' + kind; return m;
  }
  makeBlob() {   // contact shadow of feet and body, multiplied onto the floor
    const m = new T.ShaderMaterial({ transparent: true, depthWrite: false, fog: false, blending: T.CustomBlending, blendSrc: T.ZeroFactor, blendDst: T.SrcColorFactor, blendEquation: T.AddEquation, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, uniforms: { a: { value: new T.Vector4() }, b: { value: new T.Vector4() }, c: { value: new T.Vector4() } },
      vertexShader: 'varying vec2 p;void main(){vec4 w=modelMatrix*vec4(position,1.);p=w.xz;gl_Position=projectionMatrix*viewMatrix*w;}',
      fragmentShader: 'varying vec2 p;uniform vec4 a,b,c;float f(vec4 q){vec2 d=p-q.xy,h=vec2(sin(q.z),cos(q.z));float u=dot(d,h),v=dot(d,vec2(h.y,-h.x));float e=1.+q.w*9.;return exp(-(u*u/.0135+v*v/.0036)/e)/e;}void main(){vec2 d=p-c.xy;float s=1.-.72*f(a);s*=1.-.72*f(b);s*=1.-.38*exp(-dot(d,d)/.075);s*=1.-.2*exp(-dot(d,d)/.3);gl_FragColor=vec4(vec3(s),1.);}' });
    const o = new T.Mesh(new T.PlaneGeometry(2.4, 2.4).rotateX(-Math.PI / 2), m); o.position.y = .003; o.renderOrder = 1; return o;
  }
  shade(a) {   // one person: contact shadow and the light at that place
    const h = a.h, [l, r] = h.feet, u = a.blob.material.uniforms; for (const [f, k] of [[l, 'a'], [r, 'b']]) u[k].value.set(f.out.x + Math.sin(f.yawOut || 0) * .055, f.out.z + Math.cos(f.yawOut || 0) * .055, f.yawOut || 0, Math.max(0, f.out.y - h.ankleY)); u.c.value.set(h.x, h.z, 0, 0); a.blob.position.x = h.x; a.blob.position.z = h.z; this.probeAt(h.x, h.z, a.cube.value);
  }
  // light arriving from six sides at a place in the room, from the baked probe grid
  probeAt(x, z, out) {
    const P = this.info.probe, fx = T.MathUtils.clamp((x - P.x0) / P.step, 0, P.nx - 1.001), fz = T.MathUtils.clamp((z - P.z0) / P.step, 0, P.nz - 1.001), i = fx | 0, j = fz | 0, s = fx - i, t = fz - j, D = this.u.uDay.value, L = this.u.uLamp.value, G = this.u.uGlow.value;
    for (let k = 0; k < 6; k++) { const c = [0, 0, 0]; for (const [di, dj, w] of [[0, 0, (1 - s) * (1 - t)], [1, 0, s * (1 - t)], [0, 1, (1 - s) * t], [1, 1, s * t]]) { const o = (((j + dj) * P.nx + i + di) * 6 + k) * 3; for (let q = 0; q < 3; q++) { const v = this.probe[o + q] / 255; c[q] += v * v * w; } } out[k].set(0, 0, 0).addScaledVector(D, c[0]).addScaledVector(L, c[1]).addScaledVector(G, c[2]); }
  }
  // give every texture, buffer and shader of this place back to the phone before the next one is loaded
  free() { const M = new Set(); this.scene.traverse(o => { o.geometry?.dispose(); o.skeleton?.dispose(); if (o.isInstancedMesh) o.dispose(); for (const m of [].concat(o.material || [])) M.add(m); }); for (const m of M) { for (const k in m) if (m[k]?.isTexture) m[k].dispose(); m.dispose(); } for (const t of this.T) t.dispose(); this.screens.tex.dispose(); this.sun.dispose(); this.env?.dispose(); this.envRT.dispose(); this.pm.dispose(); this.scene.clear(); }
  sunDir(h) {   // Bengaluru, late December (assumption): lat 13 N, declination -23. East = -z, south = +x
    const f = 13 * Math.PI / 180, d = -23.1 * Math.PI / 180, H = (h - 12.2) * Math.PI / 12, y = Math.sin(f) * Math.sin(d) + Math.cos(f) * Math.cos(d) * Math.cos(H), e = -Math.cos(d) * Math.sin(H), n = Math.sin(d) * Math.cos(f) - Math.cos(d) * Math.sin(f) * Math.cos(H); return new T.Vector3(-n, y, -e).normalize();
  }
  light() {
    const s = this.info.scale, d = this.sunDir(this.time), el = Math.asin(d.y) * 57.3, day = S(el, -7, 16), low = 1 - S(el, 2, 26), tw = Math.exp(-(((el - 1) / 7) ** 2)), east = d.z < 0 ? 1 : .72;
    const lampOn = this.power === 0 ? 0 : this.lampMode === 'on' ? 1 : this.lampMode === 'off' ? 0 : this.time > 7.2 && this.time < 22.5 ? 1 : 0; this.lamp += (lampOn - this.lamp) * .12; if (Math.abs(lampOn - this.lamp) < .004) this.lamp = lampOn;
    const I = 3.1 * day * east + .012, c = [T.MathUtils.lerp(.88, 1.08, low * day), T.MathUtils.lerp(.97, .93, low * day), T.MathUtils.lerp(1.12, .92, low * day)]; const nt = 1 - day;
    this.u.uDay.value.set(I * c[0] * (1 - nt * .5), I * c[1] * (1 - nt * .25), I * c[2] * (1 + nt * .3)).multiplyScalar(s.day); this.u.uLamp.value.set(1, .965, .9).multiplyScalar(.36 * this.lamp * s.lamp); this.u.uGlow.value.set(1, .82, .62).multiplyScalar(.75 * s.glow * (this.power === 0 ? 0 : 1));
    this.mPanel.color.setRGB(2.9, 2.8, 2.6).multiplyScalar(this.lamp * .97 + .03); { const p = this.power === 0 ? .02 : 1; this.mHood.color.setRGB(2.6 * p, 2.6 * p, 2.5 * p); this.mGlow.color.setRGB(1.5 * p, 1.5 * p, 1.5 * p); this.mScreen.color.setScalar(1.05 * p); }
    const k = this.sky.material.uniforms; k.tint.value.set(c[0], c[1], c[2]).multiplyScalar(2.6 * day + .006); k.tint.value.z += .008 * nt; k.hor.value.set(1.5, .62, .25).multiplyScalar(tw * .9); k.night.value = S(nt, .75, 1);
    const sun = S(el, .5, 9); this.sun.intensity = 15 * sun; this.sun.color.setRGB(1, T.MathUtils.lerp(.93, .62, low), T.MathUtils.lerp(.84, .30, low)); this.sun.position.copy(d).multiplyScalar(17).add(new T.Vector3(0, 1.4, 0)); this.sun.target.position.set(0, 1.4, 0); this.sun.visible = sun > 0 && d.z < .25; this.sunUp = this.sun.visible;
    const amb = .42 * I * .33 + .62 * this.lamp + .02; this.amb = amb; this.mBack.color.setScalar(amb * .3); this.u.uSpec.value = 1.5 / Math.max(amb, .05); this.exposure = T.MathUtils.clamp(2.25 / (amb + .24), 1.1, 5.4); this.scene.fog.color.copy(new T.Color(.9, .95, 1).multiplyScalar(amb * .8)); this.day = day; this.el = el; this.key = I * 1.3 + this.lamp * 2 + sun * (d.z < 0 ? 1.5 : 0) + d.x * sun;
  }
  envFace(i) { const p = this.r, t = p.getRenderTarget(), tm = p.toneMapping, sh = p.shadowMap.autoUpdate; p.toneMapping = T.NoToneMapping; p.shadowMap.autoUpdate = false; if (this.cube.coordinateSystem !== p.coordinateSystem) { this.cube.coordinateSystem = p.coordinateSystem; this.cube.updateCoordinateSystem(); } this.cube.updateMatrixWorld(true); p.setRenderTarget(this.envRT, i); p.clear(); p.render(this.scene, this.cube.children[i]); p.setRenderTarget(t); p.toneMapping = tm; p.shadowMap.autoUpdate = sh; }
  envDone() { const old = this.env; this.env = this.pm.fromCubemap(this.envRT.texture); this.scene.environment = this.env.texture; old?.dispose(); this.envKey = this.key; }
  hide(v) { for (const a of this.people) { a.h.root.visible = v && !a.out; a.blob.visible = v && !a.away; } this.mGlass.visible = v; }
  envNow() { this.hide(false); if (this.env) this.r.shadowMap.needsUpdate = true; for (let i = 0; i < 6; i++) this.envFace(i); this.envDone(); this.hide(true); }
  update(dt, now) {   // spreads probe refresh over several frames
    this.light(); if (this.face >= 0) { this.hide(false); this.envFace(this.face); this.hide(true); if (++this.face === 6) { this.face = -1; this.envDone(); this.envAt = now; } } else if (Math.abs(this.key - this.envKey) > .14 && now - (this.envAt || 0) > 1.5) this.face = 0;
    this.door = this.gate ?? this.door; const e = S(this.door, 0, 1) * 1.34; for (const o of this.doors) o.position.z = o.userData.z + e;
  }
}
