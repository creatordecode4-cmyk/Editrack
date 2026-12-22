// Worker: from each eye position, distance to the farthest visible spot where another player could stand.
import { readFileSync } from 'node:fs';
import { parentPort, workerData } from 'node:worker_threads';
import { DoubleSide, Ray, Vector3 } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { makeBVH } from '../src/player.js';

const glb = readFileSync(new URL('../src/assets/collision.glb', import.meta.url));
const gltf = await new GLTFLoader().parseAsync(glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.byteLength), '');
const bvh = makeBVH(gltf.scene.getObjectByName('COL_world').geometry);
const lim = (o, v, lo, hi) => (v > 1e-6 ? (hi - o) / v : v < -1e-6 ? (lo - o) / v : 1e9);
const ray = new Ray(new Vector3(), new Vector3());
const ok = new Set(workerData.standable), S = 0.5;
parentPort.postMessage(workerData.eyes.map(([x, y, z]) => {
  let m = 0, dir = 0;
  for (let q = 0; q < 120; q++) {
    const an = (q / 120) * Math.PI * 2, cx = Math.cos(an), cz = Math.sin(an);
    ray.origin.set(x, y + 1.65, z);
    ray.direction.set(cx, 0, cz);
    let d = Math.min(bvh.raycastFirst(ray, DoubleSide)?.distance ?? 1e9, lim(x, cx, -98, 94), lim(z, cz, -88, 80));
    while (d > m && !ok.has(`${Math.round((x + cx * d) / S)},${Math.round((z + cz * d) / S)}`)) d -= S;
    if (d > m) { m = d; dir = an; }
  }
  return [m, x, -z, (-dir * 180) / Math.PI];
}));
