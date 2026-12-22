// Shrinks the Blender output: weld, quantize and meshopt. Collision stays exact.
import { mkdirSync, statSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { prune, quantize, reorder, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
mkdirSync('src/assets', { recursive: true });
const size = (f) => `${(statSync(f).size / 1e3).toFixed(0)} KB`;

const map = await io.read('build/map.glb');
await map.transform(weld(), reorder({ encoder: MeshoptEncoder }), quantize({ quantizePosition: 16, quantizeNormal: 8, quantizeColor: 8, quantizationVolume: 'mesh' }), prune({ keepAttributes: true }));
await io.write('build/map-plain.glb', map); // for the one-file preview, needs no WebAssembly
map.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
await io.write('src/assets/map.glb', map);

const col = await io.read('build/collision.glb');
for (const m of col.getRoot().listMeshes()) for (const p of m.listPrimitives()) for (const s of p.listSemantics()) if (s !== 'POSITION') p.setAttribute(s, null);
await col.transform(weld(), prune());
await io.write('src/assets/collision.glb', col);
console.log(`map.glb ${size('src/assets/map.glb')}, collision.glb ${size('src/assets/collision.glb')}`);
