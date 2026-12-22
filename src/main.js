import {
  Box3, Color, DirectionalLight, DoubleSide, Fog, HemisphereLight, MeshLambertMaterial, PCFShadowMap,
  PerspectiveCamera, Scene, WebGLRenderer,
} from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import layout from './layout.json';
import { createControls } from './controls.js';
import { createPlan } from './plan.js';
import { EYE, Player, WALK_SPEED, makeBVH, toWorld } from './player.js';
import { createProps } from './props.js';
import collisionUrl from './assets/collision.glb?url';
import mapUrl from './assets/map.glb?url';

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
scene.add(new HemisphereLight(0xeaf2f6, 0x77736a, 1.6));
const fill = new DirectionalLight(0xcfe0ec, 0.75); // soft sky light, shows relief on shaded walls
fill.position.set(80, 45, -35);
scene.add(fill);
const sun = new DirectionalLight(0xfff3df, 2.4);
sun.position.set(-70, 110, 60);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.normalBias = 0.12;
sun.shadow.bias = -0.0004;
Object.assign(sun.shadow.camera, { left: -125, right: 125, top: 115, bottom: -115, near: 1, far: 320 });
scene.add(sun);

// Stage 2: plain colours, so the modelling can be judged. Textures come in stage 3.
const propMaterial = new MeshLambertMaterial({ vertexColors: true });
function plainMaterial(name, color) {
  const m = new MeshLambertMaterial({ color });
  if (name === 'fence') Object.assign(m, { transparent: true, opacity: 0.3, side: DoubleSide, depthWrite: false });
  if (name === 'glass') Object.assign(m, { transparent: true, opacity: 0.22, side: DoubleSide, depthWrite: false });
  if (name === 'skylight') Object.assign(m, { emissive: new Color(0xcfdadb), emissiveIntensity: 0.55 });
  if (name === 'lampglow') Object.assign(m, { emissive: new Color(0xfff0cc), emissiveIntensity: 0.7 });
  return m;
}
const FINE_RANGE = 45; // small static parts disappear beyond this many metres

const controls = createControls($('touch'), $('stick'));
let player, plan, props, planOn = false, high = true, started = false;
const visible = [], fine = [];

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
  if (renderer.shadowMap.needsUpdate && high) {
    // the shadow map is drawn once, with every prop in it
    props.fillAll(1);
    for (const f of fine) f.mesh.visible = false;
    renderer.render(scene, camera);
  }
  if (planOn) {
    props.fillAll(1);
    for (const f of fine) f.mesh.visible = false;
    renderer.render(scene, plan.cam);
    return;
  }
  camera.updateMatrixWorld();
  const k = high ? 1 : 0.55;
  props.update(camera, k);
  for (const f of fine) f.mesh.visible = f.box.distanceToPoint(camera.position) < FINE_RANGE * k;
  renderer.render(scene, camera);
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
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const load = (url) => (url.startsWith('data:')
  ? loader.parseAsync(Uint8Array.from(atob(url.split(',')[1]), (c) => c.charCodeAt(0)).buffer, '')
  : loader.loadAsync(url));
const [map, collision] = await Promise.all([load(mapUrl), load(collisionUrl)]);
player = new Player(makeBVH(collision.scene.getObjectByName('COL_world').geometry));
map.scene.updateMatrixWorld(true);
const assets = [], materials = {};
map.scene.traverse((o) => { if (o.isMesh) (o.name.startsWith('ASSET_') ? assets : visible).push(o); });
for (const o of assets) o.removeFromParent();
for (const o of visible) {
  const cat = o.name.split('_')[1];
  o.material = materials[cat] ??= plainMaterial(cat, o.material.color);
  o.castShadow = !/^(water|grass|dirt|asphalt|marking|fence|glass|skylight|lampglow)$/.test(cat);
  o.receiveShadow = !/^(water|glass|skylight|lampglow)$/.test(cat);
  if (o.name.startsWith('FINE_')) fine.push({ mesh: o, box: new Box3().setFromObject(o) });
}
props = createProps(layout, assets, propMaterial);
scene.add(map.scene, ...props.meshes);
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
  window.setHigh = setQuality;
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
