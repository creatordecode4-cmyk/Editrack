// compress everything for the web: meshopt + quantised GLB (full and low LOD), WebP textures.  run from a folder with node_modules
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { dedup, meshopt, prune, simplify, weld, resample } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer'; import sharp from 'sharp'; import fs from 'fs';
const [, , LAB, HUMAN, OUT] = process.argv; await MeshoptEncoder.ready; await MeshoptSimplifier.ready; fs.mkdirSync(OUT, { recursive: true });
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
const tris = d => d.getRoot().listMeshes().reduce((s, m) => s + m.listPrimitives().reduce((a, p) => a + p.getIndices().getCount() / 3, 0), 0);
const q = { encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 14, quantizeColor: 8 };
for (const [src, name] of [[LAB + '/lab.glb', 'lab'], [HUMAN, 'mannequin']]) for (const low of [0, 1]) {
  const d = await io.read(src);
  await d.transform(dedup({ keepUniqueNames: true }), weld(), ...(low ? [simplify({ simplifier: MeshoptSimplifier, ratio: .4, error: .004, lockBorder: false })] : []), ...(name === 'mannequin' ? [resample()] : []), prune({ keepAttributes: true, keepLeaves: true }), meshopt(q));
  const f = `${OUT}/${name}${low ? '_low' : ''}.glb`; await io.write(f, d); console.log(f, fs.statSync(f).size, 'tris', tris(d));
}
const T = [['pal', 32, 1], ['pal_orm', 32, 1], ['gfx', 2048, 0], ['floor', 1024, 0], ['floor_orm', 1024, 0], ['ceil', 512, 0], ['props_d', 2045, 0], ['props_n', 2045, 0], ['props_r', 1024, 0], ['light', 0, 0]];
for (const [n, s, loss] of T) { let i = sharp(`${LAB}/${n}.png`); if (s) i = i.resize(s, s, { kernel: loss ? 'nearest' : 'lanczos3' }); await i.webp(n === 'light' ? { nearLossless: true, quality: 60 } : loss ? { lossless: true } : { quality: 86, smartSubsample: true }).toFile(`${OUT}/${n}.webp`); console.log(n, fs.statSync(`${OUT}/${n}.webp`).size); }
