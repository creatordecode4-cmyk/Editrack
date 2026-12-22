// Top-down plan: the real model cut at 3.2 m, with labels and lanes drawn over it.
import { BackSide, Group, Mesh, MeshBasicMaterial, OrthographicCamera, Plane, Vector3 } from 'three';

const CUT = 3.2;

export function createPlan(svg, layout, meshes) {
  const cam = new OrthographicCamera(-1, 1, 1, -1, 1, 200);
  cam.position.set(0, 100, 0);
  cam.up.set(0, 0, -1);
  cam.lookAt(0, 0, 0);
  const clip = [new Plane(new Vector3(0, -1, 0), CUT)];
  const caps = new Group(); // inside faces painted dark = solid walls in section
  const dark = new MeshBasicMaterial({ color: 0x23282c, side: BackSide });
  for (const m of meshes) if (/^VIS_(perimeter|warehouse.|office|interior)_/.test(m.name)) {
    const c = new Mesh(m.geometry, dark);
    m.matrixWorld.decompose(c.position, c.quaternion, c.scale);
    caps.add(c);
  }
  caps.visible = false;

  let half = 104;
  function draw(w, h, player) {
    const a = w / h;
    const hx = a > 1 ? half * a : half, hy = a > 1 ? half : half / a;
    Object.assign(cam, { left: -hx, right: hx, top: hy, bottom: -hy });
    cam.updateProjectionMatrix();
    const s = w / (2 * hx), X = (x) => w / 2 + x * s, Y = (y) => h / 2 - y * s;
    const pts = (p) => p.map(([x, y]) => `${X(x).toFixed(1)},${Y(y).toFixed(1)}`).join(' ');
    const f = Math.max(8, 4.2 * s);
    const text = (x, y, t, o = '') => `<text x="${X(x)}" y="${Y(y)}" font-size="${f}" font-weight="700" text-anchor="middle" fill="#111" stroke="#fff" stroke-width="${f * 0.28}" stroke-linejoin="round" paint-order="stroke" ${o}>${t}</text>`;
    let o = `<rect x="${X(-100)}" y="${Y(100)}" width="${200 * s}" height="${200 * s}" fill="none" stroke="#111" stroke-width="1.5"/>`;
    o += `<rect x="${X(-97)}" y="${Y(100)}" width="${10 * s}" height="${200 * s}" fill="#9c958c55" stroke="#111" stroke-dasharray="6 4"/>`;
    for (const [x0, x1, y0, y1] of layout.tall) o += `<rect x="${X(x0)}" y="${Y(y1)}" width="${(x1 - x0) * s}" height="${(y1 - y0) * s}" fill="#23282c"/>`;
    for (const l of layout.lanes) o += `<polyline points="${pts(l.path)}" fill="none" stroke="${l.color}" stroke-width="${Math.max(2.5, 1.3 * s)}" stroke-linejoin="round" stroke-linecap="round" opacity=".9"/>`;
    for (const l of layout.labels) o += text(l.p[0], l.p[1], l.t) + (l.s && s > 2 ? text(l.p[0], l.p[1] - 5, l.s, 'font-weight="400"') : '');
    for (const p of layout.spawns) o += `<circle cx="${X(p.pos[0])}" cy="${Y(p.pos[1])}" r="${Math.max(5, 2.4 * s)}" fill="#fff" stroke="#111" stroke-width="2"/>` + text(p.pos[0] + (p.pos[0] < 0 ? 4 : -4), p.pos[1] - 7, p.name);
    // wide phones: legend goes in the empty left margin, away from the buttons
    const wide = X(-100) > f * 11, lx = wide ? 10 + f : X(100) - f * 9, ly = wide ? 100 + f * 1.6 : Y(100) + f * 1.6;
    layout.lanes.forEach((l, i) => {
      const y = ly + f * i * 1.5, x = lx;
      o += `<rect x="${x - f}" y="${y - f * 1.1}" width="${f * 9.6}" height="${f * 1.5}" fill="#fff"/><rect x="${x - f * .6}" y="${y - f * .65}" width="${f * 1.8}" height="${f * .5}" fill="${l.color}"/><text x="${x + f * 1.6}" y="${y}" font-size="${f}" fill="#111">${l.name}</text>`;
    });
    const y4 = ly + f * 4.5, x4 = lx;
    o += `<rect x="${x4 - f}" y="${y4 - f * 1.1}" width="${f * 9.6}" height="${f * 1.6}" fill="#fff"/><rect x="${x4 - f * .6}" y="${y4 - f * .75}" width="${f * 1.8}" height="${f * .8}" fill="#23282c"/><text x="${x4 + f * 1.6}" y="${y4}" font-size="${f}" fill="#111">Over 3 m tall</text>`;
    o += `<path d="M${X(-60)} ${Y(-95)}h${50 * s}M${X(-60)} ${Y(-95) - 4}v8M${X(-10)} ${Y(-95) - 4}v8" stroke="#111" stroke-width="2"/>` + text(-35, -93.5, '50 m');
    if (player) o += `<circle cx="${X(player.x)}" cy="${Y(-player.z)}" r="6" fill="#d1006c" stroke="#fff" stroke-width="2"/>`;
    svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
    svg.innerHTML = o;
  }
  return { cam, clip, caps, draw };
}
