// Automatic checks for the map: can a player walk every lane, reach every room, and not escape?
import { readFileSync } from 'node:fs';
import { Box3, DoubleSide, Line3, Ray, Vector3 } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { HEIGHT, Player, RADIUS, WALK_SPEED, makeBVH, toWorld } from '../src/player.js';

const root = new URL('..', import.meta.url);
const glb = readFileSync(new URL('src/assets/greybox.glb', root));
const L = JSON.parse(readFileSync(new URL('src/layout.json', root)));
const gltf = await new GLTFLoader().parseAsync(glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.byteLength), '');
const bvh = makeBVH(gltf.scene.getObjectByName('COL_world').geometry);
let failed = 0;
const report = (ok, msg) => { if (!ok) failed++; console.log(ok ? 'ok  ' : 'FAIL', msg); };

// 1. A bot walks each path using the real player physics.
function walk({ name, path: pts, z = 0 }) {
  const pl = new Player(bvh);
  const ray = new Ray(toWorld(...pts[0], z + 1.5), new Vector3(0, -1, 0));
  pl.teleport(ray.at((bvh.raycastFirst(ray, DoubleSide)?.distance ?? 0) - 0.05, new Vector3()));
  let t = 0, i = 1, stuck = 0;
  while (i < pts.length) {
    const g = toWorld(...pts[i]);
    const dx = g.x - pl.pos.x, dz = g.z - pl.pos.z, d = Math.hypot(dx, dz);
    if (d < 0.35) { i++; stuck = 0; continue; }
    const bx = pl.pos.x, bz = pl.pos.z;
    pl.update(1 / 60, (dx / d) * WALK_SPEED, (dz / d) * WALK_SPEED);
    t += 1 / 60;
    stuck = Math.hypot(pl.pos.x - bx, pl.pos.z - bz) < 0.01 ? stuck + 1 : 0;
    if (stuck > 60 || t > 200) return report(false, `${name}: stuck near [${pl.pos.x.toFixed(1)}, ${(-pl.pos.z).toFixed(1)}, ${pl.pos.y.toFixed(1)}] going to ${pts[i]}`);
  }
  report(true, `${name}: walked in ${t.toFixed(0)} s, ends at height ${pl.pos.y.toFixed(1)} m`);
}
[...L.lanes, ...L.routes].forEach((r) => walk(r));

// 2. Flood fill on a 0.5 m grid from the west spawn.
const S = 0.5, O = 0.0137, seg = new Line3(), box = new Box3(), a = new Vector3(), b = new Vector3();
const down = new Ray(new Vector3(), new Vector3(0, -1, 0));
const ground = (x, z, y) => {
  down.origin.set(x, y + 0.6, z);
  const h = bvh.raycastFirst(down, DoubleSide);
  return h && h.point.y;
};
const free = (x, y, z) => {
  const r = RADIUS - 0.05;
  seg.start.set(x, y + 0.4 + r, z); seg.end.set(x, y + HEIGHT - r, z);
  box.makeEmpty().expandByPoint(seg.start).expandByPoint(seg.end).expandByScalar(r);
  return !bvh.shapecast({
    intersectsBounds: (q) => q.intersectsBox(box),
    intersectsTriangle: (t) => t.closestPointToSegment(seg, a, b) < r,
  });
};
const start = toWorld(...L.spawns[0].pos), seen = new Map(), key = (i, k, y) => `${i},${k},${Math.round(y / 0.6)}`;
const queue = [[Math.round(start.x / S), Math.round(start.z / S), 0]];
seen.set(key(...queue[0]), queue[0]);
for (let n = 0; n < queue.length; n++) {
  const [i, k, y] = queue[n];
  for (const [di, dk] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
    const x = (i + di) * S + O, z = (k + dk) * S + O, g = ground(x, z, y);
    if (g == null || g - y > 0.45 || !free(x, g, z)) continue;
    const id = key(i + di, k + dk, g);
    if (!seen.has(id)) { const c = [i + di, k + dk, g]; seen.set(id, c); queue.push(c); }
  }
}
const cells = [...seen.values()];
for (const [name, [x, y, z]] of Object.entries(L.mustReach)) {
  report(cells.some((c) => Math.hypot(c[0] * S - x, c[1] * S + y) < 1 && Math.abs(c[2] - z) < 0.4), `reach ${name}`);
}
const xs = cells.map((c) => c[0] * S), ys = cells.map((c) => -c[1] * S), zs = cells.map((c) => c[2]);
const range = (v) => [v.reduce((m, q) => Math.min(m, q)), v.reduce((m, q) => Math.max(m, q))];
const [x0, x1] = range(xs), [y0, y1] = range(ys), [z0, z1] = range(zs);
report(x0 >= -98 && x1 <= 94 && y0 >= -80 && y1 <= 88 && z0 >= -2.3, `player stays inside the map: x ${x0}..${x1}, y ${y0}..${y1}, z ${z0.toFixed(1)}..${z1.toFixed(1)}`);
// dead ends: places you can drop into but never leave
const rev = new Map();
for (const [i, k, y] of cells) for (const [di, dk] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
  const g = ground((i + di) * S + O, (k + dk) * S + O, y);
  if (g == null || g - y > 0.45) continue;
  const t = key(i + di, k + dk, g);
  if (seen.has(t)) (rev.get(t) ?? rev.set(t, []).get(t)).push(key(i, k, y));
}
const home = new Set([key(...queue[0])]), st = [...home];
while (st.length) for (const p of rev.get(st.pop()) ?? []) if (!home.has(p)) { home.add(p); st.push(p); }
const traps = [...seen].filter(([id]) => !home.has(id)).map(([, c]) => c);
report(traps.length === 0, `no trap spots (${traps.length} cells)` + (traps.length ? ' e.g. ' + traps.slice(0, 6).map((c) => `[${c[0] * S}, ${-c[1] * S}, ${c[2].toFixed(1)}]`).join(' ') : ''));
console.log(`walkable area about ${(cells.length * S * S).toFixed(0)} m2`);

// 3. Longest open sight line at eye level, per ground spot (rough sniping check).
const eye = cells.filter((c, i) => i % 23 === 0 && Math.abs(c[2]) < 0.1 && c[0] * S > -78 && -c[1] * S > -62 && -c[1] * S < 72);
let best = { d: 0 }; const dists = [], all = [];
for (const c of eye) {
  let m = 0, dirBest = 0;
  for (let q = 0; q < 48; q++) {
    const an = (q / 48) * Math.PI * 2, r = new Ray(new Vector3(c[0] * S, c[2] + 1.65, c[1] * S), new Vector3(Math.cos(an), 0, Math.sin(an)));
    // only count the part inside the map, views over the river do not matter
    const cx = Math.cos(an), cz = Math.sin(an), lim = (o, v, lo, hi) => (v > 1e-6 ? (hi - o) / v : v < -1e-6 ? (lo - o) / v : 1e9);
    const d = Math.min(bvh.raycastFirst(r, DoubleSide)?.distance ?? 1e9, lim(r.origin.x, cx, -98, 94), lim(r.origin.z, cz, -88, 80));
    if (d > m) { m = d; dirBest = an; }
  }
  dists.push(m); all.push([m, c[0] * S, -c[1] * S, (-dirBest * 180) / Math.PI]);
  if (m > best.d) best = { d: m, x: c[0] * S, y: -c[1] * S, deg: (-dirBest * 180) / Math.PI };
}
dists.sort((p, q) => p - q);
console.log(`sight lines: median ${dists[dists.length >> 1].toFixed(0)} m, longest ${best.d.toFixed(0)} m from [${best.x}, ${best.y}] heading ${best.deg.toFixed(0)} deg`);
if (process.argv.includes('-v')) for (const v of all.sort((p, q) => q[0] - p[0]).slice(0, 40)) console.log('  ', v.map((n) => n.toFixed(0)).join(' '));
report(best.d < 130, 'no sight line over 130 m');
// spawn to spawn must be blocked
{
  const p = toWorld(...L.spawns[0].pos, 1.65), q = toWorld(...L.spawns[1].pos, 1.65), D = q.clone().sub(p), len = D.length();
  report((bvh.raycastFirst(new Ray(p, D.normalize()), DoubleSide)?.distance ?? 1e9) < len, 'spawns cannot see each other');
}
console.log(failed ? `${failed} check(s) failed` : 'all checks passed');
process.exit(failed ? 1 : 0);
