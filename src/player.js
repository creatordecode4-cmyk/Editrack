// Capsule walk physics against one BVH mesh. No DOM here, so tests can run it in Node.
import { Box3, Line3, Ray, Vector3, DoubleSide } from 'three';
import { MeshBVH } from 'three-mesh-bvh';

export const RADIUS = 0.35;
export const HEIGHT = 1.8;
export const EYE = 1.65;
export const WALK_SPEED = 4.8;
const GRAVITY = 22;
const STEP = 1 / 120;
const WALKABLE = 0.5; // contact direction y above this counts as ground

export const toWorld = (x, y, z = 0) => new Vector3(x, z, -y); // layout (z up) -> three (y up)

export function makeBVH(geometry) {
  return new MeshBVH(geometry);
}

export class Player {
  constructor(bvh) {
    this.bvh = bvh;
    this.pos = new Vector3(); // feet
    this.vy = 0;
    this.grounded = false;
    this.acc = 0;
    this._seg = new Line3();
    this._box = new Box3();
    this._tri = new Vector3();
    this._cap = new Vector3();
    this._ray = new Ray(new Vector3(), new Vector3(0, -1, 0));
  }

  teleport(v) {
    this.pos.copy(v);
    this.vy = 0;
  }

  /** move = desired horizontal velocity in m/s (x, z) */
  update(dt, mx, mz) {
    this.acc = Math.min(this.acc + dt, 0.1);
    while (this.acc >= STEP) {
      this.acc -= STEP;
      this._step(mx, mz);
    }
  }

  _step(mx, mz) {
    const p = this.pos;
    const was = this.grounded;
    this.vy = was ? -1 : Math.max(this.vy - GRAVITY * STEP, -30);
    p.x += mx * STEP;
    p.z += mz * STEP;
    p.y += this.vy * STEP;
    this.grounded = false;
    this._collide();
    if (was && !this.grounded) {
      // stay glued to ramps and stairs when walking down
      this._ray.origin.set(p.x, p.y + 0.5, p.z);
      const hit = this.bvh.raycastFirst(this._ray, DoubleSide);
      if (hit && hit.distance < 0.8 && hit.face.normal.y > WALKABLE) {
        const gap = RADIUS / hit.face.normal.y - RADIUS;
        p.y = hit.point.y + gap;
        this.grounded = true;
        this._collide();
      } else this.vy = 0;
    }
  }

  _collide() {
    const s = this._seg, p = this.pos;
    s.start.set(p.x, p.y + RADIUS, p.z);
    s.end.set(p.x, p.y + HEIGHT - RADIUS, p.z);
    this._box.makeEmpty().expandByPoint(s.start).expandByPoint(s.end).expandByScalar(RADIUS);
    this.bvh.shapecast({
      intersectsBounds: (b) => b.intersectsBox(this._box),
      intersectsTriangle: (tri) => {
        const d = tri.closestPointToSegment(s, this._tri, this._cap);
        if (d >= RADIUS) return;
        const depth = RADIUS - d;
        const dir = this._cap.sub(this._tri);
        if (d < 1e-6) return;
        dir.divideScalar(d);
        if (dir.y > WALKABLE) {
          // lift straight up on walkable ground: no sliding on ramps
          s.start.y += depth / dir.y;
          s.end.y += depth / dir.y;
          this.grounded = true;
        } else {
          s.start.addScaledVector(dir, depth);
          s.end.addScaledVector(dir, depth);
        }
      },
    });
    p.set(s.start.x, s.start.y - RADIUS, s.start.z);
  }
}

