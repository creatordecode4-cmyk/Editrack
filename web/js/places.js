// The places of the world. All of them live in one simulation, side by side on the x axis, 300 m apart; only the one being looked at is loaded as 3D.
// Which real town a place stands for comes from data/india-minerals-and-chip-labs.md. Layouts, road times and prices are assumptions.
import { Nav } from './nav.js'; import { RACK_BOX } from './rack.js'; import { tall } from './tall.js';
// block(x, y, z) = the camera must not be here (metres inside the place). far = longest camera distance, near = the usual one, reach = longest cinema shot
export const SITES = {
  lab: { id: 'lab', name: 'Lab', town: 'Bengaluru', state: 'Karnataka', lat: 12.97, lon: 77.59, off: 0, file: 'lab', cell: .1, load: 'Lab khul rahi hai',
    exit: { x: -5.55, z: .15, yaw: -Math.PI / 2 }, bounds: [-6.8, 6.8, .15, 2.95, -4.3, 4.3], walk: [-7, 7, -4.5, 4.5], seat: [-6.6, 6.6, -4.1, 4.1], far: 6, dist: 2.9, reach: 7.5, shot: 3.2, hero: { x: .4, z: 2.3, yaw: 2.6 }, eye: [-3.6, 1.7, 3], block: (x, y, z) => y > 1.1 && y < 1.95 && tall(x, z), door: [-4.66, -4.54, -.74, .74],
    spots: [[-4.2, 1.75, 2.9], [5.8, 2.3, 2.6], [-4.1, 2.35, -3.1], [.4, 1.25, 2.9], [5.4, 1.5, -1.2], [-1.2, 2.5, -2.9], [2.9, 1.15, 1.9], [-3.6, 1.05, 1.1], [4.4, 2.2, -3.2], [.2, .75, -2.4], [-6.5, 2.2, .6]],
    fact: 'Bengaluru asli sheher hai.', guess: 'Yeh lab, iska naksha aur iske machine kalpanik hain.' },
  mine: { id: 'mine', name: 'Khaan', town: 'Shankargarh', state: 'Uttar Pradesh', lat: 25.20, lon: 81.65, off: 300, file: 'mine', cell: .15, load: 'Khaan khul rahi hai',
    exit: { x: 11.2, z: 8.35, yaw: Math.PI / 2 }, bounds: [-15.5, 21, .25, 9, -11, 13.6], walk: [-16.2, 17.2, -11.75, 12.4], seat: [-15.5, 16.8, -11.2, 12], far: 16, dist: 3.5, reach: 15, shot: 5, hero: { x: -2.2, z: 1.2, yaw: -2.4 }, eye: [3, 1.7, 5], block: () => false, free: 1,
    spots: [[2.6, 1.7, 3.2], [-3.5, 1.4, 4.6], [5.4, 3.4, -2.4], [12.6, 1.9, 1.2], [-4.9, 2.4, -7.4], [1.2, 5.2, 10.8], [3.4, 1.2, -8.6], [-3.2, 1.7, 9.9], [15.8, 3.0, 8.9], [6.2, 1.5, 8.2], [-1, 1.1, -4], [-9.4, 2.1, 6.4], [2.8, 1.5, 9.8], [8, 2.6, 0], [-4.6, 1.5, 2.2]],
    fact: 'Naini / Shankargarh, Uttar Pradesh, research file mein silica sand ki asli khaan-patti hai. Desh mein quartz aur silica sand ka 648 Mt reserve hai (2015).', guess: 'Is khaan ka naksha, machinein, tonne, shuddhata, daam aur safar ka samay maane gaye hain.' }
};
// still to come, one by one. Their towns are not decided yet
export const SOON = ['Silicon purification plant', 'Cleanroom fab', 'Power plant', 'Control room'];
export const ROAD = -5000, siteOf = x => x < -1000 ? null : x > 150 ? 'mine' : 'lab';
const info = {}, navs = {};
export async function survey() {   // the floor plans of every place, small files
  await Promise.all(Object.values(SITES).map(async s => { if (navs[s.id]) return; const r = await fetch(`./assets/${s.file}.json`); if (!r.ok) throw new Error(s.file); const d = await r.json(), o = s.off; if (s.id === 'lab') d.colliders.push(RACK_BOX);
    d.colliders = d.colliders.map(c => [c[0] + o, c[1] + o, c[2], c[3]]); d.room = [d.room[0] + o, d.room[1] + o, d.room[2], d.room[3]]; info[s.id] = d; navs[s.id] = new Nav(d.colliders, d.room, .3, s.cell).prep(); if (d.vox) { const t = d.vox, B = Uint8Array.from(atob(t.data), c => c.charCodeAt(0)); s.block = (x, y, z) => { const i = Math.floor((x - t.x0) / t.q), j = Math.floor((z - t.z0) / t.q), l = Math.floor(y / .5); if (i < 0 || j < 0 || l < 0 || i >= t.nx || j >= t.nz || l >= t.ny) return false; const k = (l * t.nz + j) * t.nx + i; return !!(B[k >> 3] & 128 >> (k & 7)); }; } }));
  return info;
}
export const infoOf = id => info[id], navOf = x => navs[siteOf(x) || 'lab'];
// the same interface as one Nav; every call goes to the map of the place where the point is
export const nav = { of: navOf, open: (x, z) => navOf(x).open(x, z), gap: (x, z) => navOf(x).gap(x, z), free: (x, z) => navOf(x).free(x, z), near(x, z) { const n = navOf(x), c = n.nearest(x, z); return c ? n.pos(...c) : null; }, plan: (a, b, P) => navOf(a.x).plan(a, b, P && P.filter(p => siteOf(p.x) === siteOf(a.x))), route: (a, b, P) => navOf(a.x).route(a, b, P && P.filter(p => siteOf(p.x) === siteOf(a.x))), short: (a, b) => navOf(a.x).short(a, b), path: (a, b) => navOf(a.x).path(a, b) };
