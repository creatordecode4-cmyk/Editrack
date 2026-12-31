import * as T from 'three';
import { World } from './world.js'; import { Human } from './human.js'; import { Nav } from './nav.js'; import { Cams } from './cams.js';
const $ = id => document.getElementById(id), store = { get(k) { try { return localStorage.getItem(k); } catch { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch { } } };
// The daily round, in this order, then again. x,z,yaw: where he stands. l/r: wrist targets [x, y, z, how far the fingers point down]. eye: what he looks at in turn.
const PI = Math.PI, STATIONS = [
  { x: 5.90, z: -2.75, yaw: PI / 2, l: [6.22, 1.03, -2.95, .3], r: [6.22, 1.03, -2.55, .3], eye: [[6.45, 1.0, -2.75], [6.5, 1.25, -2.9]], go: 'Fume hood ki taraf ja raha hai', at: 'Fume hood mein kaam kar raha hai' },
  { x: 5.60, z: 1.22, yaw: PI / 2, l: [5.90, 1.04, 1.10, -.1], r: [5.91, .97, 1.36, .05], eye: [[6.1, 1.08, 1.25], [6.05, 1.03, .1]], go: 'Furnace ki taraf ja raha hai', at: 'Furnace ka temperature set kar raha hai' },
  { x: 3.72, z: 2.92, yaw: 0, l: [3.95, 1.08, 3.22, 0], r: [3.48, 1.17, 3.24, 0], eye: [[3.75, 1.25, 3.46], [3.46, 1.17, 3.43]], go: 'Metal coating machine par ja raha hai', at: 'Coating machine chala raha hai' },
  { x: 2.05, z: .80, yaw: PI, l: [1.85, 1.21, .43, .5], r: [2.25, 1.21, .43, .5], eye: [[2.05, 1.06, .18], [2.80, 1.0, .3]], go: 'Probe station par ja raha hai', at: 'Transistor test kar raha hai' },
  { x: -1.02, z: .56, yaw: PI, l: [-1.22, 1.01, .20, .15], r: [-.72, 1.03, .22, .3], eye: [[-.83, 1.25, -.24], [-1.5, 1.25, -.24], [-.9, .96, .1]], go: 'Microscope (SEM) ki taraf ja raha hai', at: 'SEM par wafer ki photo dekh raha hai' },
  { x: -1.55, z: -3.51, yaw: PI, l: [-1.68, 1.05, -3.92, .1], r: [-1.42, 1.05, -3.92, .1], eye: [[-1.55, 1.12, -4.1], [-1.55, 1.3, -4.15]], go: 'Khidki wale microscope par ja raha hai', at: 'Optical microscope check kar raha hai' }];
let world, human, nav, cams, renderer, scene, cam, q, speed = 1, paused = false, station = null, wait = 1.5, next = 0, eyeT = 0, eyeI = 0, clockT = 0, scr = 0, fpsN = 0, fpsT = 0, slow = 0, scale = 1, basePR = 1, gen = 0, simT = 0;
const Q = { low: { pr: 1, sh: 1024, every: 0 }, medium: { pr: 1.5, sh: 1024, every: 1 }, high: { pr: 2, sh: 2048, every: 1 } };
const press = (g, v) => { for (const b of $(g).querySelectorAll('button')) b.setAttribute('aria-pressed', b.dataset.v === String(v)); };
const seg = (g, f) => $(g).addEventListener('click', e => { const b = e.target.closest('button'); if (b) { press(g, b.dataset.v); f(b.dataset.v); } });
function fail(m) { $('load').classList.remove('done'); $('msg').textContent = m; $('bar').hidden = true; }
function size() { const w = innerWidth, h = innerHeight; renderer.setPixelRatio(basePR * scale); renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); }
async function boot(quality) {
  const my = ++gen; q = quality; store.set('q', q); press('qual', q); $('load').classList.remove('done'); $('msg').textContent = 'Lab khul rahi hai'; const bar = $('bar').firstElementChild; bar.style.transform = 'scaleX(.03)';
  const old = world, keep = human && { x: human.x, z: human.z, yaw: human.yaw }; world = null; if (old) { old.scene.traverse(o => { o.geometry?.dispose(); const m = o.material; if (m) { for (const k of ['map', 'normalMap', 'roughnessMap']) m[k]?.dispose(); m.dispose(); } }); old.env?.dispose(); old.envRT.dispose(); old.pm.dispose(); }
  basePR = Math.min(devicePixelRatio || 1, Q[q].pr); scale = 1; size();
  const w = new World(renderer); if (old) { w.time = old.time; w.lampMode = old.lampMode; } await w.load(q === 'low', p => { bar.style.transform = `scaleX(${.05 + p * .9})`; }); if (my !== gen) return;
  w.sun.shadow.mapSize.set(Q[q].sh, Q[q].sh); scene = w.scene; const m = []; w.man.scene.traverse(o => o.isSkinnedMesh && m.push(o)); const mesh = m[0]; mesh.material = w.patch(new T.MeshStandardMaterial({ vertexColors: true, roughness: .4 }), 'cube'); mesh.castShadow = mesh.receiveShadow = true; mesh.frustumCulled = false; scene.add(w.man.scene); w.human = w.man.scene;
  human = new Human(w.man, mesh); nav = new Nav(w.info.colliders, w.info.room); human.rects = w.info.colliders; const s = keep || { x: -2.6, z: 2.2, yaw: 1.2 }; human.place(s.x, s.z, s.yaw); if (keep && station) next = STATIONS.indexOf(station); station = null; wait = .8; $('doing').textContent = 'Agli machine ki taraf dekh raha hai';
  human.step(.001); human.pose(.016); w.shadeHuman(human); renderer.compile(scene, cam); world = w; renderer.shadowMap.autoUpdate = !!Q[q].every; renderer.shadowMap.needsUpdate = true; $('load').classList.add('done'); $('tod').value = w.time; window.__ready = true;
}
function pick() {   // next machine on the round
  const s = STATIONS[next], p = nav.route({ x: human.x, z: human.z, yaw: human.yaw, atWork: !!station }, s); if (!p) { wait = 1; next = (next + 1) % STATIONS.length; return; }
  next = (next + 1) % STATIONS.length; station = s; s.here = false; human.follow(p); $('doing').textContent = s.go;
}
function sim(dt) {
  simT += dt; const x = -4.6, near = Math.abs(human.x - x) < 1.7 && Math.abs(human.z) < 2, cross = human.path && human.path.some((p, i) => i >= human.pi && (p.x - x) * (human.x - x) < 0); world.doorOpen = near && (cross || Math.abs(human.x - x) < .55);
  const blocked = near && cross && Math.abs(human.x - x) < .85 && world.door < .72; human.step(dt, blocked);
  if (human.path) return;
  if (station && !station.here) { human.goalYaw = station.yaw; if (human.v < .02 && human.yawErr < .05 && Math.abs(human.yawV) < .1) { station.here = true; human.hands = station; wait = 10 + Math.random() * 10; eyeI = 0; eyeT = 0; $('doing').textContent = station.at; } return; }
  if (human.hands && (eyeT -= dt) <= 0) { const e = station.eye; human.look = new T.Vector3(...e[eyeI++ % e.length]); eyeT = 2.8 + Math.random() * 2.4; }
  if ((wait -= dt) <= 0) { if (human.hands) { human.hands = null; human.look = null; wait = .75; } else pick(); }
}
function hud(dt) {
  if ((clockT -= dt) > 0) return; clockT = .25; const h = world.time, m = (h % 1) * 60 | 0; $('clock').textContent = `${String(h | 0).padStart(2, '0')}:${String(m).padStart(2, '0')}`; $('phase').textContent = h < 5 ? 'Raat' : h < 6.6 ? 'Bhor' : h < 11.5 ? 'Subah' : h < 16 ? 'Dopahar' : h < 18.4 ? 'Shaam' : 'Raat'; if (document.activeElement !== $('tod')) $('tod').value = h;
}
let pt = 0;
function frame(now) {
  requestAnimationFrame(frame); const raw = (now - pt) / 1000; pt = now; if (!world || raw <= 0) return; const dt = Math.min(raw, .1);
  if (!paused) { let left = dt * speed; world.time = (world.time + left / 60) % 24; while (left > 0) { const s = Math.min(left, 1 / 30); sim(s); left -= s; } human.pose(dt * Math.min(speed, 5), speed > 5); world.shadeHuman(human); }
  world.update(paused ? 0 : dt * Math.min(speed, 4), now / 1000); cams.update(dt, human, world.solidMeshes, paused ? 1 : speed); renderer.toneMappingExposure += (world.exposure - renderer.toneMappingExposure) * Math.min(1, dt * 2.5);
  if (!Q[q].every) { if (++slow % 6 === 0 && world.sunUp) renderer.shadowMap.needsUpdate = true; } else renderer.shadowMap.autoUpdate = world.sunUp;
  if ((scr -= dt) <= 0 && !paused) { scr = q === 'low' ? .5 : .16; world.screens.draw(world); }
  renderer.render(scene, cam); hud(dt); fpsN++; fpsT += raw;
  if (fpsT > 1.5) { const f = fpsN / fpsT; fpsN = fpsT = 0; $('fps').textContent = `${Math.round(f)} FPS, resolution ${Math.round(basePR * scale * 100)}%`; if (!window.__noAdapt && !document.hidden) { if (f < 27 && basePR * scale > .7) { scale = Math.max(.7 / basePR, scale * .86); size(); } else if (f > 50 && scale < 1) { scale = Math.min(1, scale * 1.08); size(); } } }
}
function start() {
  try { renderer = new T.WebGLRenderer({ canvas: $('view'), antialias: true, powerPreference: 'high-performance' }); } catch { return fail('Is browser mein 3D (WebGL) band hai. Chrome update karke dobara kholo.'); }
  renderer.toneMapping = T.NeutralToneMapping; renderer.toneMappingExposure = 1; renderer.shadowMap.enabled = true; renderer.shadowMap.type = T.PCFShadowMap; cam = new T.PerspectiveCamera(55, 1, .06, 90); cams = new Cams(cam, $('view'), matchMedia('(prefers-reduced-motion:reduce)').matches);
  $('view').addEventListener('webglcontextlost', e => { e.preventDefault(); fail('Phone ki graphics memory bhar gayi. Page dobara kholo aur Low quality chuno.'); });
  addEventListener('resize', size); seg('cam', v => cams.set(v)); seg('speed', v => { speed = +v; }); seg('lamp', v => { world && (world.lampMode = v); }); seg('qual', v => boot(v).catch(err)); $('tod').addEventListener('input', e => { if (world) world.time = +e.target.value; });
  $('pause').addEventListener('click', () => { paused = !paused; $('pause').setAttribute('aria-pressed', paused); $('pause').setAttribute('aria-label', paused ? 'Chalao' : 'Roko'); $('pause').querySelector('path').setAttribute('d', paused ? 'M8 5l11 7-11 7z' : 'M8 5v14M16 5v14'); });
  $('gear').addEventListener('click', () => { const s = $('sheet'); s.hidden = !s.hidden; $('gear').setAttribute('aria-expanded', !s.hidden); });
  window.__lab = { get human() { return human; }, get world() { return world; }, get cams() { return cams; }, get nav() { return nav; }, get cam() { return cam; }, renderer, STATIONS, sim, frameHuman: d => { human.pose(d); }, set speed(v) { speed = v; } };
  const sv = store.get('q'); boot(Q[sv] ? sv : 'medium').catch(err); requestAnimationFrame(frame);
}
const err = e => { console.error(e); fail('Lab load nahi hui: internet check karke page dobara kholo.'); };
start();
