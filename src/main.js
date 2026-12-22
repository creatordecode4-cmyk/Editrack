import {
  Color, DirectionalLight, DoubleSide, Fog, FrontSide, HemisphereLight, MeshLambertMaterial, PCFShadowMap,
  PerspectiveCamera, Scene, WebGLRenderer,
} from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import layout from './layout.json';
import { createControls } from './controls.js';
import { createPlan } from './plan.js';
import { EYE, Player, WALK_SPEED, makeBVH, toWorld } from './player.js';
import modelUrl from './assets/greybox.glb?url';

const $ = (id) => document.getElementById(id);
const query = new URLSearchParams(location.search);
const renderer = new WebGLRenderer({ canvas: $('view'), antialias: true, powerPreference: 'high-performance' });
renderer.shadowMap.type = PCFShadowMap;
renderer.shadowMap.autoUpdate = false; // nothing moves, so shadows are drawn once
const scene = new Scene();
scene.background = new Color(0xc9d2d6);
const fog = new Fog(0xc9d2d6, 90, 420);
scene.fog = fog;
const camera = new PerspectiveCamera(70, 1, 0.12, 700);
camera.rotation.order = 'YXZ';
scene.add(new HemisphereLight(0xeaf2f6, 0x77736a, 2.1));
const sun = new DirectionalLight(0xfff3df, 2.4);
sun.position.set(-70, 110, 60);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.normalBias = 0.12;
sun.shadow.bias = -0.0004;
Object.assign(sun.shadow.camera, { left: -125, right: 125, top: 115, bottom: -115, near: 1, far: 320 });
scene.add(sun);

// Grey-box material: flat colour plus a 1 m / 5 m world grid, so sizes are easy to judge.
function gridMaterial(src, name) {
  const m = new MeshLambertMaterial({ color: src.color, side: FrontSide });
  if (/fence/.test(name)) Object.assign(m, { transparent: true, opacity: 0.4, side: DoubleSide, depthWrite: false });
  if (/water|marking|fence/.test(name)) return m;
  m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 gP; varying vec3 gN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\ngP = position; gN = normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 gP; varying vec3 gN;
      float gridLine(vec2 p, float size, float w) {
        vec2 q = p / size, d = fwidth(q);
        vec2 g = abs(fract(q - 0.5) - 0.5);
        vec2 l = 1.0 - smoothstep(vec2(w / size), vec2(w / size) + d * 1.2, g);
        return max(l.x, l.y) * (1.0 - smoothstep(0.15, 0.5, max(d.x, d.y)));
      }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
      { vec3 a = abs(gN); vec2 p = a.y > 0.6 ? gP.xz : (a.x > a.z ? gP.zy : gP.xy);
        diffuseColor.rgb *= 1.0 - 0.13 * gridLine(p, 1.0, 0.008) - 0.16 * gridLine(p, 5.0, 0.02); }`);
  };
  return m;
}

const controls = createControls($('touch'), $('stick'));
let player, plan, planOn = false, high = true, started = false;
const visible = [];

function resize() {
  renderer.setPixelRatio(planOn ? Math.min(devicePixelRatio, 2) : high ? Math.min(devicePixelRatio, 1.75) : Math.min(devicePixelRatio, 1));
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight;
  // keep about 90 degrees across in landscape, never narrower than 50 in portrait
  const across = camera.aspect > 1 ? 88 : 58;
  camera.fov = (2 * Math.atan(Math.tan((across * Math.PI) / 360) / camera.aspect) * 180) / Math.PI;
  camera.updateProjectionMatrix();
  if (planOn) plan.draw(innerWidth, innerHeight, player.pos);
}
addEventListener('resize', resize);

function setQuality(h) {
  high = h;
  sun.castShadow = h;
  renderer.shadowMap.enabled = h;
  renderer.shadowMap.needsUpdate = true;
  scene.traverse((o) => { if (o.material) o.material.needsUpdate = true; });
  $('bQuality').textContent = `Quality: ${h ? 'High' : 'Low'}`;
  resize();
}
function setPlan(on) {
  planOn = on;
  $('plan').toggleAttribute('hidden', !on);
  plan.caps.visible = on;
  renderer.clippingPlanes = on ? plan.clip : [];
  scene.fog = on ? null : fog;
  sun.shadow.intensity = on ? 0 : 1; // roof shadows would hide the rooms
  $('bPlan').textContent = on ? 'Close map' : 'Map';
  controls.enabled = started && !on;
  resize();
}

const places = [
  ['West spawn', -74, 4, 0, -42], ['Middle lane', -40, 5, 0, 0], ['Warehouse A', -58, -24, 1.2, 0], ['Warehouse B mezzanine', -40, 24, 4.4, 25],
  ['Central yard', 24, 9, 0, 190], ['Office, upper floor', 48, -20, 3.6, 40], ['Bridge', -92, -8, 7, 35], ['Quay', -38, -72, 0, 10],
  ['Drain', 23.7, -66, -2.2, 90], ['North lane', -60, 53, 0, 5], ['Container yard', 89, 60, 0, 215], ['South lane', 86, -34, 0, 172], ['East spawn', 87, -13, 0, 170],
];
let at = 0;
function goTo(i) {
  at = i % places.length;
  const [name, x, y, z, yaw] = places[at];
  player.teleport(toWorld(x, y, z + 0.05));
  controls.yaw = ((yaw - 90) * Math.PI) / 180;
  controls.pitch = 0;
  $('place').textContent = name;
  clearTimeout(goTo.t);
  goTo.t = setTimeout(() => { $('place').textContent = ''; }, 2500);
}

let last = 0, frames = 0, since = 0, fps = 0;
function render() {
  renderer.render(scene, planOn ? plan.cam : camera);
}
function frame(now) {
  const dt = Math.min((now - last) / 1000, 0.1);
  last = now;
  const [sx, sy] = controls.read(), c = Math.cos(controls.yaw), s = Math.sin(controls.yaw);
  player.update(dt, (sx * c - sy * s) * WALK_SPEED, (-sx * s - sy * c) * WALK_SPEED);
  camera.position.set(player.pos.x, player.pos.y + EYE, player.pos.z);
  camera.rotation.set(controls.pitch, controls.yaw, 0);
  render();
  frames++;
  if (now - since > 500) {
    fps = Math.round((frames * 1000) / (now - since));
    frames = 0; since = now;
    const i = renderer.info.render;
    $('stats').textContent = `${fps} FPS\n${i.calls} draw calls\n${(i.triangles / 1000).toFixed(1)}k triangles`;
  }
}

// In the one-file build the model is inside the page, so it is decoded without a network request.
const gltf = modelUrl.startsWith('data:')
  ? await new GLTFLoader().parseAsync(Uint8Array.from(atob(modelUrl.split(',')[1]), (c) => c.charCodeAt(0)).buffer, '')
  : await new GLTFLoader().loadAsync(modelUrl);
gltf.scene.updateMatrixWorld(true);
const col = gltf.scene.getObjectByName('COL_world');
col.removeFromParent();
player = new Player(makeBVH(col.geometry));
gltf.scene.traverse((o) => { if (o.isMesh) visible.push(o); });
for (const o of visible) {
  o.material = gridMaterial(o.material, o.name);
  const ground = /water|grass|dirt|asphalt|marking/.test(o.name);
  o.castShadow = !ground && !/fence/.test(o.name);
  o.receiveShadow = !/water/.test(o.name);
}
scene.add(gltf.scene);
plan = createPlan($('plan'), layout, visible);
scene.add(plan.caps);

$('bPlan').onclick = () => setPlan(!planOn);
$('bQuality').onclick = () => setQuality(!high);
$('bJump').onclick = () => { if (planOn) setPlan(false); goTo(at + 1); };
$('bStart').onclick = () => {
  $('intro').hidden = true;
  started = controls.enabled = true;
};
setQuality(query.get('q') !== 'low');
goTo(0);

if (query.has('test')) {
  // Used by the screenshot script: fixed cameras, no animation loop.
  $('intro').hidden = true;
  $('bar').hidden = $('stats').hidden = true;
  window.shot = (pos, target, fov = 60) => {
    setPlan(false);
    $('place').textContent = '';
    camera.fov = fov; camera.updateProjectionMatrix();
    camera.position.copy(toWorld(...pos));
    camera.lookAt(toWorld(...target));
    if (pos[2] > 40) scene.fog = null;
    render();
    return { calls: renderer.info.render.calls, triangles: renderer.info.render.triangles };
  };
  window.planShot = () => { $('place').textContent = ''; setPlan(true); plan.draw(innerWidth, innerHeight); render(); };
  window.ready = true;
} else {
  $('bStart').textContent = 'Start';
  $('bStart').disabled = false;
  window.game = { player, controls, camera, goTo };
  renderer.setAnimationLoop(frame);
}
