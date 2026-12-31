// Saved runs. In claude.ai they go to the page's private database, elsewhere to this browser. A replay reads them and never asks Claude.
const KEY = 'runs-v1', KEEP = 12; let db = null, mode = 'local';
const loc = { read() { try { return JSON.parse(localStorage.getItem(KEY) || '[]'); } catch { return []; } }, write(a) { try { localStorage.setItem(KEY, JSON.stringify(a.slice(0, KEEP))); } catch { } } };
export async function open() { try { db = window.claude ? await window.claude.use('db') : null; } catch { db = null; } if (db) mode = 'db'; return mode; }
let busy = null, next = null;   // one write at a time; if several come, only the newest is sent
export async function save(run) {
  loc.write([run, ...loc.read().filter(r => r.id !== run.id)]); if (!db) return true; next = { at: run.at, end: run.end || '', calls: run.calls, json: JSON.stringify(run), id: run.id }; if (busy) return busy;
  busy = (async () => { let ok = true; while (next) { const { id, ...d } = next; next = null; try { await db.doc('runs/' + id).set(d); ok = true; } catch (e) { console.warn('save', e?.code || e); ok = false; } } busy = null; return ok; })(); return busy;
}
export async function list() {
  const m = new Map(loc.read().map(r => [r.id, r])); if (db) { try { const s = await Promise.race([db.collection('runs').orderBy('at', 'desc').limit(KEEP).get(), new Promise((_, n) => setTimeout(() => n({ code: 'timeout' }), 10000))]); for (const d of s.docs) { try { const r = JSON.parse(d.data().json); const o = m.get(r.id); if (!o || r.log.length >= o.log.length) m.set(r.id, r); } catch { } } } catch (e) { console.warn('list', e?.code || e); } }
  return [...m.values()].filter(r => r && Array.isArray(r.log)).sort((a, b) => b.at - a.at).slice(0, KEEP);
}
