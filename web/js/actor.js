// One team member in the 3D room: the same mannequin with an own chest colour, light and floor shadow, what the hands hold, and manners: no walking through people, no crowding.
import * as T from 'three'; import { clone } from 'three/addons/utils/SkeletonUtils.js';
import { Human } from './human.js'; import { CREW } from './crew.js';
const near = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
// same colours as the reference mannequin, only the chest gets the accent colour
function dress(geo, hex) { if (!hex) return geo; const g = new T.BufferGeometry(); for (const k in geo.attributes) g.setAttribute(k, geo.attributes[k]); g.setIndex(geo.index); g.boundingSphere = geo.boundingSphere; const c = geo.attributes.color, n = c.count, a = new Float32Array(n * 3), q = new T.Color(hex); for (let i = 0; i < n; i++) { const r = c.getX(i), y = c.getY(i), b = c.getZ(i), chest = b > .36 && r < .23 && y < .18; a[i * 3] = chest ? q.r : r; a[i * 3 + 1] = chest ? q.g : y; a[i * 3 + 2] = chest ? q.b : b; } g.setAttribute('color', new T.BufferAttribute(a, 3)); return g; }
export class Actor {
  constructor(id) { this.id = id; this.c = CREW[id]; this.held = { l: null, r: null }; this.obj = { l: null, r: null }; this.stuck = 0; this.wantTo = null; this.status = ''; this.skip = 0; this.pt = 0; }
  // build (or rebuild after a quality change) the body
  body(world, man, low) {
    const old = this.h, root = clone(man.scene), sk = o => { let m; o.traverse(q => { if (q.isSkinnedMesh) m = q; }); return m; }, m = sk(root), mat = world.patch(new T.MeshStandardMaterial({ vertexColors: true, roughness: .4 }), 'cube'); this.cube = { value: Array.from({ length: 6 }, () => new T.Vector3()) }; mat.userData.cube = this.cube;
    const set = q => { q.material = mat; q.castShadow = q.receiveShadow = true; q.frustumCulled = false; }; m.geometry = dress(m.geometry, this.c.chest); set(m); this.hi = m; this.lo = null;
    if (low) { const s = sk(low.scene), by = {}; root.traverse(o => { if (o.isBone) by[o.name] = o; }); const l = new T.SkinnedMesh(dress(s.geometry, this.c.chest), mat); l.position.copy(s.position); l.quaternion.copy(s.quaternion); l.scale.copy(s.scale); m.parent.add(l); l.bind(new T.Skeleton(s.skeleton.bones.map(b => by[b.name]), s.skeleton.boneInverses), s.bindMatrix); set(l); l.visible = false; this.lo = l; }
    world.scene.add(root); this.h = new Human({ scene: root, animations: man.animations, userData: man.userData }, m); this.h.rects = world.info.colliders; this.blob = world.makeBlob(); world.scene.add(this.blob); const p = old || { x: this.c.home[0], z: this.c.home[1], yaw: this.c.home[2] }; this.h.place(p.x, p.z, p.yaw); if (old) { this.h.hands = old.hands; this.h.base = old.base; this.h.goalYaw = old.goalYaw; } this.h.step(.001); this.h.pose(.016);
  }
  detail(full) { if (this.lo) { this.hi.visible = full; this.lo.visible = !full; } }
  get x() { return this.h.x; } get z() { return this.h.z; }
  look(p) { this.h.look = p && new T.Vector3(...p); }
  drop(s, scene) { if (this.obj[s]) { this.obj[s].removeFromParent(); this.obj[s] = null; } this.held[s] = null; this.h?.hold(s, null); }
  clear() { for (const s of 'lr') { this.drop(s); this.h?.grabAt(s, null); } if (this.h) { this.h.hands = null; this.h.look = null; this.h.base = 'idle'; } }
}
// Traffic. Walkers look 1.4 s ahead along both curves; the one with less priority stops and lets the other pass. Nobody ever steps closer than half a metre to somebody else.
export function traffic(team, extra, dt) {
  const all = extra ? [...team, extra] : team; for (const a of team) { a.wait = null; }
  for (let i = 0; i < team.length; i++) {
    const a = team[i], h = a.h, p = h.path; if (!p) { a.stuck = 0; continue; } const v = Math.max(h.v, .45);
    for (const b of all) {
      if (b === a) continue; const d = near(a, b); if (d > 3.2) continue; const q = b.h?.path, bw = q && !b.wait, bv = b.h ? b.h.v : 0, n1 = p.at(h.s + .1); if (d < .72 && near(n1, b) < Math.min(.6, d - .003)) { a.wait = b; if (d < .62) h.v *= Math.exp(-dt * 14); if (d < .56) h.v = 0; break; }
      let hit = false; for (let t = .2; t <= 1.4 && !hit; t += .2) { const pa = p.at(h.s + v * t), pb = bw ? q.at(b.h.s + Math.max(bv, .3) * t) : b; const m = near(pa, pb); if (m < (bw ? .68 : .57) && m < d - .01) hit = true; } if (!hit) continue;
      if (bw && team.indexOf(b) > i && b.wait !== a && d > .85) continue;   // the other one is lower in the order and will wait for me
      a.wait = b; break;
    }
    if (a.wait) a.stuck += dt; else a.stuck = 0;
  }
}
export { near };
