// Draws all repeated props with GPU instancing. Each frame that the view changes, every
// instance is culled against the camera and put in the bucket of its detail level.
import { Color, Euler, Frustum, InstancedMesh, Matrix4, Quaternion, Sphere, Vector3, DynamicDrawUsage } from 'three';

export function createProps(layout, meshes, material) {
  const types = {};
  for (const [name, dist] of Object.entries(layout.assets)) types[name] = { dist, lods: [], items: [] };
  for (const m of meshes) {
    const [, name, lod] = m.name.match(/^ASSET_(.+)_(\d)$/);
    types[name].lods[lod] = m;
  }
  const q = new Quaternion(), e = new Euler(), p = new Vector3(), s = new Vector3();
  for (const [name, x, y, z, rot, sx, sy, sz, r, g, b] of layout.instances) {
    const t = types[name];
    const place = new Matrix4().compose(p.set(x, z, -y), q.setFromEuler(e.set(0, (rot * Math.PI) / 180, 0)), s.set(sx, sz, sy));
    const far = t.lods.at(-1);
    far.geometry.boundingSphere ?? far.geometry.computeBoundingSphere();
    // the compressed model stores small integers, the node matrix turns them back into metres
    const matrices = t.lods.map((m) => new Matrix4().multiplyMatrices(place, m.matrixWorld));
    const sphere = new Sphere().copy(far.geometry.boundingSphere).applyMatrix4(matrices.at(-1));
    t.items.push({ matrices, sphere, color: new Color(r, g, b) });
  }
  const all = [];
  for (const t of Object.values(types)) {
    t.meshes = t.lods.map((m) => {
      const im = new InstancedMesh(m.geometry, material, Math.max(1, t.items.length));
      im.instanceMatrix.setUsage(DynamicDrawUsage);
      im.setColorAt(0, new Color());
      im.instanceColor.setUsage(DynamicDrawUsage);
      im.frustumCulled = false;
      im.castShadow = im.receiveShadow = true;
      im.name = m.name;
      all.push(im);
      return im;
    });
  }

  const frustum = new Frustum(), vp = new Matrix4(), last = new Matrix4(), grown = new Sphere();
  const flush = () => {
    for (const im of all) {
      im.visible = im.count > 0;
      if (!im.count) continue;
      for (const a of [im.instanceMatrix, im.instanceColor]) {
        a.clearUpdateRanges();
        a.addUpdateRange(0, im.count * a.itemSize);
        a.needsUpdate = true;
      }
    }
  };
  const put = (im, it, lod) => {
    im.setMatrixAt(im.count, it.matrices[lod]);
    im.setColorAt(im.count++, it.color);
  };
  /** Everything at one level, used for the shadow map and the plan. */
  function fillAll(level) {
    last.elements[0] = NaN;
    for (const im of all) im.count = 0;
    for (const t of Object.values(types)) {
      const l = Math.min(level, t.meshes.length - 1);
      for (const it of t.items) put(t.meshes[l], it, l);
    }
    flush();
  }
  /** scale < 1 switches to simpler models sooner */
  function update(camera, scale) {
    vp.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    let moved = false;
    for (let i = 0; i < 16; i++) if (!(Math.abs(vp.elements[i] - last.elements[i]) < 0.01)) { moved = true; break; }
    if (!moved) return;
    last.copy(vp);
    frustum.setFromProjectionMatrix(vp);
    const eye = camera.position;
    for (const im of all) im.count = 0;
    for (const t of Object.values(types)) {
      const n = t.dist.length - 1;
      for (const it of t.items) {
        const d = eye.distanceTo(it.sphere.center) - it.sphere.radius;
        if (d > t.dist[n]) continue;
        grown.copy(it.sphere).radius += 0.4;
        if (!frustum.intersectsSphere(grown)) continue;
        let l = 0;
        while (l < n && d > t.dist[l] * scale) l++;
        put(t.meshes[l], it, l);
      }
    }
    flush();
  }
  return { meshes: all, fillAll, update };
}
