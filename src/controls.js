// Left half: floating joystick. Right half: drag to look. WASD + mouse drag on desktop.
const STICK_R = 50;

export function createControls(area, stick) {
  const knob = stick.firstElementChild;
  const state = { x: 0, y: 0, yaw: 0, pitch: 0, enabled: false };
  const keys = new Set();
  let move = null, look = null;

  area.addEventListener('pointerdown', (e) => {
    if (!state.enabled) return;
    area.setPointerCapture?.(e.pointerId);
    if (e.pointerType !== 'mouse' && e.clientX < innerWidth / 2 && !move) {
      move = { id: e.pointerId, x: e.clientX, y: e.clientY };
      stick.style.left = `${e.clientX}px`;
      stick.style.top = `${e.clientY}px`;
      knob.style.transform = '';
      stick.hidden = false;
    } else if (!look) look = { id: e.pointerId, x: e.clientX, y: e.clientY };
  });
  area.addEventListener('pointermove', (e) => {
    if (move?.id === e.pointerId) {
      let dx = e.clientX - move.x, dy = e.clientY - move.y;
      const d = Math.hypot(dx, dy), k = d > STICK_R ? STICK_R / d : 1;
      dx *= k; dy *= k;
      knob.style.transform = `translate(${dx}px, ${dy}px)`;
      const dead = d < 6;
      state.x = dead ? 0 : dx / STICK_R;
      state.y = dead ? 0 : -dy / STICK_R;
    } else if (look?.id === e.pointerId) {
      const s = 2.6 / Math.min(innerWidth, innerHeight); // same feel on every screen size
      state.yaw -= (e.clientX - look.x) * s;
      state.pitch = Math.max(-1.45, Math.min(1.45, state.pitch - (e.clientY - look.y) * s));
      look.x = e.clientX; look.y = e.clientY;
    }
  });
  const end = (e) => {
    if (move?.id === e.pointerId) { move = null; state.x = state.y = 0; stick.hidden = true; }
    if (look?.id === e.pointerId) look = null;
  };
  area.addEventListener('pointerup', end);
  area.addEventListener('pointercancel', end);
  area.addEventListener('contextmenu', (e) => e.preventDefault());
  addEventListener('keydown', (e) => keys.add(e.code));
  addEventListener('keyup', (e) => keys.delete(e.code));
  addEventListener('blur', () => keys.clear());

  /** Wanted direction, length 0..1: x = right, y = forward */
  state.read = () => {
    if (!state.enabled) return [0, 0];
    const has = (...c) => c.some((k) => keys.has(k));
    let x = state.x + has('KeyD', 'ArrowRight') - has('KeyA', 'ArrowLeft');
    let y = state.y + has('KeyW', 'ArrowUp') - has('KeyS', 'ArrowDown');
    const l = Math.hypot(x, y);
    return l > 1 ? [x / l, y / l] : [x, y];
  };
  return state;
}
