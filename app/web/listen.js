// Live call page: hear both sides and read along. Nothing here can send sound into the call.
import { $, bubble, button, clock, el, fail, json, showEvent, socket } from "./core.js";

const view = { talk: $("listenTalk"), partial: $("listenPartial"), speed: $("listenSpeed") };
let joined = null;  // the call being followed
let audio = null;   // speakers, made after the first click on Suno
let poll = null;

const level = (id) => ($(id).value / 100) ** 2;  // squared, so the slider feels even
async function speakers() {
  const ctx = new AudioContext();
  await ctx.resume();
  await ctx.audioWorklet.addModule("player.js");
  const gains = ["clientVolume", "agentVolume"].map((id) => {
    const gain = new GainNode(ctx, { gain: level(id) });
    gain.connect(ctx.destination);
    return gain;
  });
  return { ctx, gains, players: [null, null] };
}
function play(packet) {
  const head = new DataView(packet);
  const side = head.getUint8(0);
  if (!audio.players[side]) {
    audio.players[side] = new AudioWorkletNode(audio.ctx, "player", {
      numberOfInputs: 0, outputChannelCount: [1],
      processorOptions: { rate: head.getUint16(2, true), maxLag: 0.6 },
    });
    audio.players[side].connect(audio.gains[side]);
  }
  const pcm = packet.slice(4);
  audio.players[side].port.postMessage(pcm, [pcm]);
}
function silence() {
  audio?.ctx.close();
  audio = null;
  $("listen").textContent = "Awaaz suno";
  $("listen").setAttribute("aria-pressed", "false");
}

async function join(id) {
  const { token } = await json(`/api/live/${id}/listen`, {});
  const ws = socket(`/ws/listen/${id}?token=${token}`);
  ws.binaryType = "arraybuffer";
  joined = { id, ws, ended: false, tick: 0 };
  const me = joined;
  ws.onmessage = ({ data }) => {
    if (me !== joined) return;
    if (typeof data !== "string") { if (audio) play(data); return; }
    const m = JSON.parse(data);
    if (m.type === "hello") {
      me.role = m.role;
      $("listenTitle").textContent = m.title;
      $("listenState").textContent = m.role === "agent" ? "Agent bech rahi hai" : "Aapki pitch practice";
      view.talk.replaceChildren(...m.turns.map((t) => bubble(t.speaker, t.text, m.role, true)));
      view.talk.scrollTop = view.talk.scrollHeight;
      view.partial.textContent = view.speed.textContent = "";
      const began = Date.now() - m.seconds * 1000;
      me.tick = setInterval(() => { $("listenTimer").textContent = clock((Date.now() - began) / 1000); }, 500);
      $("listenEnd").disabled = false;
      $("listenBox").hidden = false;
      $("listenIdle").hidden = true;
    } else if (m.type === "clear") audio?.players[1]?.port.postMessage("clear");
    else if (m.type === "ended") {
      me.ended = true;
      clearInterval(me.tick);
      $("listenState").textContent = "Call khatam";
      $("listenEnd").disabled = true;
      const li = el("li", null, "note");
      li.append(button("Report dekho", () => { location.hash = `call/${id}`; }));
      view.talk.append(li);
      view.talk.scrollTop = view.talk.scrollHeight;
    } else showEvent(m, view, me.role, true);
  };
  ws.onclose = () => {
    if (me !== joined) return;
    clearInterval(me.tick);
    if (!me.ended) $("listenState").textContent = "Connection toot gaya, dobara jud rahe hain";
    joined = null;
  };
}
async function refresh() {
  const calls = await json("/api/live");
  if (joined) return;
  if (calls.length) await join(calls[0].id);
  else if ($("listenBox").hidden || $("listenState").textContent !== "Call khatam") {
    $("listenBox").hidden = true;
    $("listenIdle").hidden = false;
  }
}
export async function open() {
  $("listenBox").hidden = !joined;
  $("listenIdle").hidden = !!joined;
  await refresh();
  clearInterval(poll);
  poll = setInterval(() => refresh().catch(() => {}), 1500);
}
export function leave() {
  clearInterval(poll);
  if (joined) {
    clearInterval(joined.tick);
    const { ws } = joined;
    joined = null;
    ws.close();
  }
  silence();
}

$("listen").onclick = async () => {
  if (audio) return silence();
  try {
    audio = await speakers();
    $("listen").textContent = "Awaaz band karo";
    $("listen").setAttribute("aria-pressed", "true");
  } catch { fail("Browser awaaz nahi chala paaya. Page refresh karke dobara Suno dabao."); }
};
["clientVolume", "agentVolume"].forEach((id, side) => {
  try { $(id).value = localStorage.getItem(id) ?? 80; } catch { /* storage is off */ }
  $(id).oninput = () => {
    if (audio) audio.gains[side].gain.value = level(id);
    try { localStorage.setItem(id, $(id).value); } catch { /* storage is off */ }
  };
});
$("listenEnd").onclick = async () => {
  $("listenEnd").disabled = true;
  try { await json(`/api/live/${joined.id}/end`, {}); } catch (e) { fail(e.message); }
};
