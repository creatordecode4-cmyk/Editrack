// Live-looking monitor pictures, one canvas atlas of 3 x 2 screens. Illustrative pictures, not real measurements.
import * as T from 'three';
const W = 384, H = 224;
export class Screens {
  constructor() {
    this.c = document.createElement('canvas'); this.c.width = W * 3; this.c.height = H * 2; this.g = this.c.getContext('2d'); this.tex = new T.CanvasTexture(this.c); this.tex.flipY = false; this.tex.colorSpace = T.SRGBColorSpace; this.tex.generateMipmaps = false; this.tex.minFilter = T.LinearFilter; this.i = 0; this.t = 0; this.scan = 0;
    const n = this.sem = document.createElement('canvas'); n.width = W; n.height = H; const x = n.getContext('2d'), im = x.createImageData(W, H);   // FinFET-like line pattern, SEM grey levels
    for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const p = ((i + 5 * Math.sin(j * .021)) % 34) / 34, e = Math.exp(-(((p - .28) / .035) ** 2)) + Math.exp(-(((p - .72) / .035) ** 2)), top = p > .28 && p < .72 ? .46 : .20, v = 255 * Math.min(1, top + e * .5 + (Math.random() - .5) * .22), o = (j * W + i) * 4; im.data[o] = im.data[o + 1] = im.data[o + 2] = v; im.data[o + 3] = 255; } x.putImageData(im, 0, 0);
  }
  cell(k, f) { const g = this.g; g.save(); g.translate((k % 3) * W, (k / 3 | 0) * H); g.beginPath(); g.rect(0, 0, W, H); g.clip(); f(g); g.restore(); }
  one(k, w) {
    const clock = `${String(w.time | 0).padStart(2, '0')}:${String((w.time % 1) * 60 | 0).padStart(2, '0')}`, t = this.t;
    this.cell(k, g => {
      const txt = (s, x, y, c = '#cfe3ea', z = 15, b = 500) => { g.fillStyle = c; g.font = `${b} ${z}px system-ui,sans-serif`; g.fillText(s, x, y); }; g.fillStyle = '#0d1418'; g.fillRect(0, 0, W, H);
      if (k === 0) { g.drawImage(this.sem, 0, 0); const y = (this.scan = (this.scan + 23) % H); g.fillStyle = 'rgba(255,255,255,.18)'; g.fillRect(0, y, W, 3); g.fillStyle = 'rgba(0,0,0,.72)'; g.fillRect(0, H - 26, W, 26); txt('SEM 5.0 kV  x120k', 8, H - 8); g.fillStyle = '#fff'; g.fillRect(W - 92, H - 14, 60, 3); txt('200 nm', W - 86, H - 17, '#fff', 11); }
      if (k === 1) { txt('Stage + vacuum', 14, 26, '#8fd0c4', 17, 700); ['Chamber  2.1e-4 Pa', 'Gun  4.0e-8 Pa', 'WD  4.2 mm', 'Tilt  0.0 deg'].forEach((s, i) => txt(s, 14, 56 + i * 24)); g.strokeStyle = '#3a5560'; g.strokeRect(226, 40, 140, 140); g.beginPath(); g.arc(296, 110, 62, 0, 7); g.strokeStyle = '#8fd0c4'; g.stroke(); g.fillStyle = '#ffb454'; g.fillRect(292 + Math.sin(t * .3) * 34, 106 + Math.cos(t * .23) * 30, 8, 8); txt(clock, 14, H - 12, '#7f98a2', 14); }
      if (k === 2) { txt('Id-Vg  MOSFET test', 14, 24, '#8fd0c4', 16, 700); g.strokeStyle = '#2c434d'; for (let i = 0; i < 6; i++) { g.strokeRect(40, 36 + i * 28, 320, 28); } const n = (t * 6 | 0) % 64; for (let q = 0; q < 3; q++) { g.strokeStyle = ['#ffb454', '#5cc8ff', '#a6e36e'][q]; g.lineWidth = 2; g.beginPath(); for (let i = 0; i <= n; i++) { const v = i / 63, y = 196 - 150 / (1 + Math.exp(-(v - .38 - q * .06) * 13)); i ? g.lineTo(40 + v * 320, y) : g.moveTo(40 + v * 320, y); } g.stroke(); } txt('Vg (V)', 180, H - 8, '#7f98a2', 13); }
      if (k === 3) { txt('Airflow', 14, 30, '#8fd0c4', 18, 700); txt((.50 + Math.sin(t) * .015).toFixed(2) + ' m/s', 14, 96, '#e7f6ee', 52, 700); g.fillStyle = '#2fae6b'; g.fillRect(14, 124, 356 * .74, 14); txt('SAFE', 14, 178, '#5ee39a', 34, 700); }
      if (k === 4) { txt('Lab status', 14, 28, '#8fd0c4', 18, 700); [['Temp', (21.4 + Math.sin(t * .1) * .2).toFixed(1) + ' C'], ['Humidity', '44 %'], ['N2 line', '6.1 bar'], ['Time', clock]].forEach(([a, b], i) => { txt(a, 14, 66 + i * 34, '#7f98a2', 19); txt(b, 210, 66 + i * 34, '#e8f2f5', 22, 700); }); }
      if (k === 5) { txt('Tube 1  dry O2', 14, 28, '#ffb454', 18, 700); txt((1000 + Math.sin(t * .4) * 1.4).toFixed(1) + ' C', 14, 84, '#ffe2b8', 44, 700); g.strokeStyle = '#ff8b3d'; g.lineWidth = 3; g.beginPath(); for (let i = 0; i < 90; i++) { const v = i / 89, y = 196 - 80 * Math.min(1, v * 2.4) * (v > .8 ? 1 - (v - .8) * 2 : 1); i ? g.lineTo(14 + v * 356, y) : g.moveTo(14, y); } g.stroke(); const m = (t * .02) % 1; g.fillStyle = '#fff'; g.fillRect(14 + m * 356, 108, 2, 92); }
    });
  }
  draw(w, all) { this.t += .35; if (all) for (let k = 0; k < 6; k++) this.one(k, w); else { this.one(this.i, w); this.i = (this.i + 1) % 6; } this.tex.needsUpdate = true; }
}
