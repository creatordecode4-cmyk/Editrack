// meshopt-compressed Mesh2Motion GLBs -> plain float GLBs that numpy can read.  node decompress_clips.mjs <in.glb> <out.glb> [<in> <out> ...]
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { MeshoptDecoder } from 'meshoptimizer';
await MeshoptDecoder.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }), a = process.argv.slice(2);
for (let f = 0; f + 1 < a.length; f += 2) {
  const d = await io.read(a[f]); for (const e of d.getRoot().listExtensionsUsed()) e.dispose();
  for (const c of d.getRoot().listAccessors()) if (c.getNormalized()) { const k = c.getElementSize(), n = c.getCount(), o = new Float32Array(k * n), t = []; for (let i = 0; i < n; i++) { c.getElement(i, t); for (let q = 0; q < k; q++) o[i * k + q] = t[q]; } c.setNormalized(false).setArray(o); }
  await io.write(a[f + 1], d);
}
