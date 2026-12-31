import * as T from 'three';
import { World } from './world.js'; import { traffic } from './actor.js'; import { IDS } from './crew.js'; import { Nav } from './nav.js'; import { Cams } from './cams.js';
import { Rack, RACK_BOX } from './rack.js'; import { Run } from './run.js'; import { UI } from './ui.js'; import * as Store from './store.js';
const $ = id => document.getElementById(id), store = { get(k) { try { return localStorage.getItem(k); } catch { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch { } } };
let rack, run, ui, mapOn = false, lightT = 0, world, nav, cams, renderer, scene, cam, q, speed = 1, paused = false, clockT = 0, until = Infinity, cine = null, fr = 0, scr = 0, fpsN = 0, fpsT = 0, slow = 0, scale = 1, basePR = 1, gen = 0, simT = 0;
const Q = { low: { pr: 1, sh: 1024, every: 0 }, medium: { pr: 1.5, sh: 1024, every: 1 }, high: { pr: 2, sh: 2048, every: 1 } };
const press = (g, v) => { for (const b of $(g).querySelectorAll('button')) b.setAttribute('aria-pressed', b.dataset.v === String(v)); };
const seg = (g, f) => $(g).addEventListener('click', e => { const b = e.target.closest('button'); if (b) { press(g, b.dataset.v); f(b.dataset.v); } });
function fail(m) { $('load').classList.remove('done'); $('msg').textContent = m; $('bar').hidden = true; }
function size() { const w = innerWidth, h = innerHeight; renderer.setPixelRatio(basePR * scale); renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); }
async function boot(quality) {
  const my = ++gen; q = quality; store.set('q', q); press('qual', q); $('load').classList.remove('done'); $('msg').textContent = 'Lab khul rahi hai'; const bar = $('bar').firstElementChild; bar.style.transform = 'scaleX(.03)';
  const old = world; world = null; if (old) { old.scene.traverse(o => { o.geometry?.dispose(); const m = o.material; if (m) { for (const k of ['map', 'normalMap', 'roughnessMap']) m[k]?.dispose(); m.dispose(); } }); old.env?.dispose(); old.envRT.dispose(); old.pm.dispose(); }
  basePR = Math.min(devicePixelRatio || 1, Q[q].pr); scale = 1; size();
  const w = new World(renderer); if (old) { w.time = old.time; w.lampMode = old.lampMode; } await w.load(q === 'low', p => { bar.style.transform = `scaleX(${.05 + p * .9})`; }); if (my !== gen) return;
  w.sun.shadow.mapSize.set(Q[q].sh, Q[q].sh); scene = w.scene; rack = new Rack(w, q === 'low'); w.info.colliders.push(RACK_BOX); nav = new Nav(w.info.colliders, w.info.room).prep(); w.power = 1; next = w; run.people(w, w.man, w.manLow); if (!ui.ids) ui.people(run.ids); cams.free = (x, z) => nav.open(x, z) ? { x, z } : (c => c ? nav.pos(...c) : { x: -3, z: 2.9 })(nav.nearest(x, z));
  for (const a of run.team) w.shade(a); renderer.compile(scene, cam); world = w; renderer.shadowMap.autoUpdate = !!Q[q].every; renderer.shadowMap.needsUpdate = true; $('load').classList.add('done'); $('tod').value = w.time; window.__ready = true;
}
let next = null;
function sim(dt) {
  simT += dt; const x = -4.6, T4 = run.team, cross = h => h.path && h.path.some((p, i) => i >= h.pi && (p.x - x) * (h.x - x) < 0), me = cams.mode === 'walk' && Math.abs(cams.fpos.x - x) < 1.5 && Math.abs(cams.fpos.z) < 1.3; let open = me; for (const { h } of T4) if (Math.abs(h.x - x) < 1.7 && Math.abs(h.z) < 2 && (cross(h) || Math.abs(h.x - x) < .55)) open = true; world.doorOpen = open;
  traffic(T4, visitor(), dt); for (const a of T4) { const h = a.h; h.step(dt, !!a.wait || Math.abs(h.x - x) < .85 && Math.abs(h.z) < 2 && cross(h) && world.door < .72); } run.tick(dt);
}
const eyes = { x: 0, z: 0 }; let seen = 0;   // the viewer walking around is an obstacle too, but not for ever: after a while people carry on
function visitor() { if (cams.mode !== 'walk') { seen = 0; return null; } seen = Math.hypot(eyes.x - cams.fpos.x, eyes.z - cams.fpos.z) > .3 ? 0 : seen + 1; if (!seen) { eyes.x = cams.fpos.x; eyes.z = cams.fpos.z; } return seen > 600 ? null : eyes; }
const fru = new T.Frustum(), pm = new T.Matrix4(), ball = new T.Sphere(new T.Vector3(), 1.15);
// everybody near and in view is posed each frame, the others less often; far ones use the light body
function people(dt, fast) { fr++; pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); fru.setFromProjectionMatrix(pm); run.team.forEach((a, i) => { a.pt += dt; ball.center.set(a.x, .95, a.z); const d = Math.hypot(a.x - cam.position.x, a.z - cam.position.z), vis = fru.intersectsSphere(ball), n = !vis ? 6 : d > 5.5 ? 2 : 1; if ((fr + i) % n === 0) { a.h.pose(a.pt, fast); a.pt = 0; world.shade(a); } const out = d < .8 && a.h !== shown; if (out !== !!a.out) { a.out = out; a.h.root.visible = !out; } a.detail(d < (a.hi.visible ? 3.4 : 3)); }); }
function subject() { if (cams.mode !== 'cinematic') return run.focus.h; if (run.speaker) cine = run.speaker; else if (!cine || cams.shotT <= .05) { const L = run.team.filter(a => a.key || a.h.path); cine = L.length ? L[Math.floor(Math.random() * L.length)] : run.focus; } return run.team.includes(cine) ? cine.h : run.focus.h; }
let shown = null;   // somebody else walking right through the picture is not drawn while touching the lens
function follow(id, tap) { run.follow = id; ui.follow(id, tap && run.on); if (cams.mode !== 'follow') { cams.set('follow'); press('cam', 'follow'); document.body.classList.remove('walk'); ui.lift(); } }
function hud(dt) {
  if ((clockT -= dt) > 0) return; clockT = .25; const h = run?.on ? run.clock % 24 : world.time, m = (h % 1) * 60 | 0; $('clock').textContent = `${String(h | 0).padStart(2, '0')}:${String(m).padStart(2, '0')}`; $('phase').textContent = h < 5 ? 'Raat' : h < 6.6 ? 'Bhor' : h < 11.5 ? 'Subah' : h < 16 ? 'Dopahar' : h < 18.4 ? 'Shaam' : 'Raat'; if (document.activeElement !== $('tod')) $('tod').value = h;
}
let pt = 0;
function frame(now) {
  requestAnimationFrame(frame); const raw = (now - pt) / 1000; pt = now; if (!world || raw <= 0) return; const dt = Math.min(raw, .1);
  if (!paused) { until = performance.now() + (speed === 1 ? 4 : 7); let left = dt * speed; if (run.on) { const d = ((run.clock - world.time) % 24 + 24) % 24, e = d > 20 ? 0 : d; world.time = (world.time + Math.min(e, dt * 2.2)) % 24; } else world.time = (world.time + left / 60) % 24; while (left > 0) { const s = Math.min(left, 1 / 30); sim(s); left -= s; } people(dt * Math.min(speed, 5), speed > 5); }
  world.update(paused ? 0 : dt * Math.min(speed, 4), now / 1000); if ((lightT -= dt) <= 0) { lightT = .3; rack.light(); } cams.lift += ((ui.up || 0) - cams.lift) * Math.min(1, dt * 4); cams.update(dt, shown = subject(), world.solidMeshes, paused ? 1 : speed, world.info.colliders, world.door < .72, run.team); cam.updateMatrixWorld(); ui.place(run.team, cam, run.focus, cams.mode); renderer.toneMappingExposure += (world.exposure - renderer.toneMappingExposure) * Math.min(1, dt * 2.5);
  if (!Q[q].every) { if (++slow % 6 === 0 && world.sunUp) renderer.shadowMap.needsUpdate = true; } else renderer.shadowMap.autoUpdate = world.sunUp;
  if ((scr -= dt) <= 0 && !paused) { scr = q === 'low' ? .5 : .16; world.screens.draw(world); }
  if (!mapOn) renderer.render(scene, cam); hud(dt); if (mapOn) { fpsN = fpsT = 0; return; } fpsN++; fpsT += raw;
  if (fpsT > 1.5) { const f = fpsN / fpsT; fpsN = fpsT = 0; $('fps').textContent = `${Math.round(f)} FPS, resolution ${Math.round(basePR * scale * 100)}%`; if (!window.__noAdapt && !document.hidden) { if (f < 27 && basePR * scale > .7) { scale = Math.max(.7 / basePR, scale * .86); size(); } else if (f > 50 && scale < 1) { scale = Math.min(1, scale * 1.08); size(); } } }
}
function joystick() {
  const j = $('joy'), k = j.firstElementChild; let id = null; const put = (x, y) => { cams.stick.x = x; cams.stick.y = y; k.style.transform = `translate(${x * 38}px,${-y * 38}px)`; }, mv = e => { const r = j.getBoundingClientRect(); let x = (e.clientX - r.left - r.width / 2) / 46, y = -(e.clientY - r.top - r.height / 2) / 46; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } put(Math.abs(x) < .08 ? 0 : x, Math.abs(y) < .08 ? 0 : y); }, up = e => { if (e && e.pointerId !== id) return; id = null; put(0, 0); };
  j.addEventListener('pointerdown', e => { id = e.pointerId; try { j.setPointerCapture(id); } catch { } mv(e); e.preventDefault(); }); j.addEventListener('pointermove', e => { if (e.pointerId === id) mv(e); }); for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) j.addEventListener(n, up); const off = () => { id = null; put(0, 0); }; addEventListener('blur', off); document.addEventListener('visibilitychange', off); $('cam').addEventListener('click', off);
}
function start() {
  try { renderer = new T.WebGLRenderer({ canvas: $('view'), antialias: true, powerPreference: 'high-performance' }); } catch { return fail('Is browser mein 3D (WebGL) band hai. Chrome update karke dobara kholo.'); }
  renderer.toneMapping = T.NeutralToneMapping; renderer.toneMappingExposure = 1; renderer.shadowMap.enabled = true; renderer.shadowMap.type = T.PCFShadowMap; cam = new T.PerspectiveCamera(55, 1, .06, 90); cams = new Cams(cam, $('view'), matchMedia('(prefers-reduced-motion:reduce)').matches);
  $('view').addEventListener('webglcontextlost', e => { e.preventDefault(); fail('Phone ki graphics memory bhar gayi. Page dobara kholo aur Low quality chuno.'); });
  addEventListener('resize', size); seg('cam', v => { cams.set(v); document.body.classList.toggle('walk', v === 'walk'); ui.lift(); if (v === 'walk') ui.toast('Joystick se chalo, screen par drag karke dekho'); }); seg('speed', v => { speed = +v; }); seg('lamp', v => { world && (world.lampMode = v); }); seg('qual', v => boot(v).catch(err)); $('tod').addEventListener('input', e => { if (world && !run.on) world.time = +e.target.value; });
  $('pause').addEventListener('click', () => { paused = !paused; $('pause').setAttribute('aria-pressed', paused); $('pause').setAttribute('aria-label', paused ? 'Chalao' : 'Roko'); $('pause').querySelector('path').setAttribute('d', paused ? 'M8 5l11 7-11 7z' : 'M8 5v14M16 5v14'); });
  $('gear').addEventListener('click', () => { const s = $('sheet'); s.hidden = !s.hidden; $('gear').setAttribute('aria-expanded', !s.hidden); });
  const now = () => { if (!world) return false; if (paused) $('pause').click(); $('sheet').hidden = true; return true; };
  ui = new UI({ lift: v => { if (ui) ui.up = v; }, live: n => { if (now()) run.live(n); }, replay: r => { if (now()) run.replay(r); }, stop: () => run.stop(), idle: () => run.wander(), follow: id => follow(id, true), actor: id => run?.a[id] }); ui.up = innerHeight > innerWidth ? document.querySelectorAll('.side:not(.shut)').length ? 1 : 0 : 0;
  run = new Run({ get rack() { return rack; }, get nav() { return nav; }, get scene() { return scene; }, until: () => until, power: v => { const w = world || next; if (w) w.power = v ? 1 : 0; }, visitor }, ui); const tn = +new URLSearchParams(location.search).get('team'); if (tn > 1 && tn < 4) run.crew(IDS.filter((i, k) => tn === 2 ? k === 0 || k === 3 : k < 3)); Store.open(); ui.head(); joystick();
  const ray = new T.Raycaster(); cams.onTap = (x, y) => { if (!world) return; ray.setFromCamera(new T.Vector2(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2), cam); const O = ray.ray.origin; let hit = null; for (const a of run.team) { const s0 = new T.Vector3(a.x, .15, a.z), s1 = new T.Vector3(a.x, 1.75, a.z), at = new T.Vector3(), d = Math.sqrt(ray.ray.distanceSqToSegment(s0, s1, at)), z = at.distanceTo(O); if (d < .24 + z * .012 && (!hit || z < hit.z)) hit = { a, z }; } const id = rack.tap(ray.ray), rz = id ? Math.hypot(rack.pos[id].x - O.x, rack.pos[id].z - O.z) : 99; if (hit && hit.z < rz + .2 && !(run.on && cams.mode === 'follow' && hit.a === run.focus && id)) return follow(hit.a.id, true); if (id) ui.item(id, (run.stockNow && run.on ? run.stockNow : Object.fromEntries(Object.keys(rack.pos).map(i => [i, 1])))[id]); };
  $('mapbtn').addEventListener('click', async () => { try { const { openMap } = await import('./map.js'); mapOn = true; await openMap($('map'), () => { mapOn = false; }); } catch (e) { mapOn = false; $('map').hidden = true; console.error(e); ui.toast('Map load nahi hua. Dobara dabao.'); } });
  window.__lab = { get rack() { return rack; }, get run() { return run; }, get ui() { return ui; }, get human() { return run.focus.h; }, get world() { return world; }, get cams() { return cams; }, get nav() { return nav; }, get cam() { return cam; }, renderer, sim: d => { until = Infinity; sim(d); }, frameHuman: d => { for (const a of run.team) a.h.pose(d); }, follow, set speed(v) { speed = v; } };
  const sv = store.get('q'); boot(Q[sv] ? sv : 'medium').catch(err); requestAnimationFrame(frame);
}
const err = e => { console.error(e); fail('Lab load nahi hui: internet check karke page dobara kholo.'); };
start();
