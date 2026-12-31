// Practice page: choose a role and voice, then talk through the mic.
import { $, MOOD, api, clock, el, fail, json, showEvent, socket } from "./core.js";

let call = null;
let sample = null;
let lead = null;
const view = { talk: $("talk"), partial: $("partial"), speed: $("speed") };

function option(name, value, label, checked) {
  const wrap = el("label");
  const input = el("input");
  Object.assign(input, { type: "radio", name, value, checked });
  wrap.append(input, el("span", label));
  return wrap;
}
function roleChanged() {
  const selling = $("setup").role.value === "agent";
  $("moodBox").hidden = selling;
  $("serviceBox").hidden = !selling;
  $("leadBox").hidden = !!lead;
  $("leadChosen").hidden = !lead;
  $("leadName").textContent = lead ? `Lead: ${lead.name}` : "";
  $("leadTitle").textContent = selling ? "Aap kaun ho? (nakli bhi chalega)" : "Client kaun hai? (khaali chhod sakte ho)";
}
export function practiseWith(chosen) {
  lead = chosen;
  location.hash = "practice";
}
async function playSample(id, play) {
  fail();
  sample?.pause();
  play.disabled = true;
  play.textContent = "Ruko";
  try {
    const url = URL.createObjectURL(await (await api("/api/voice-sample", { voice: id })).blob());
    sample = new Audio(url);
    sample.onended = () => URL.revokeObjectURL(url);
    await sample.play();
  } catch (e) { fail(e.message); }
  play.disabled = false;
  play.textContent = "Suno";
}
export async function open() {
  $("setupBox").hidden = !!call;
  $("live").hidden = !call;
  if (call) return;
  const s = await json("/api/setup");
  $("problems").textContent = s.problems.join(" ");
  $("problems").hidden = !s.problems.length;
  $("start").disabled = s.problems.length > 0;
  $("missing").hidden = !s.missing.length;
  $("missing").querySelector("summary").textContent = `Aapki ${s.missing.length} details abhi khaali hain`;
  $("missing").querySelector("ul").replaceChildren(...s.missing.map((m) => el("li", m)));
  if (!$("voices").children.length) {
    $("voices").append(...s.voices.map((v, i) => {
      const row = el("div", null, "voice");
      const play = el("button", "Suno");
      play.type = "button";
      play.setAttribute("aria-label", `${v.label} suno`);
      play.onclick = () => playSample(v.id, play);
      row.append(option("voice", v.id, v.label, i === 0), play);
      return row;
    }));
    $("moods").append(...s.moods.map((m, i) => option("mood", m, MOOD[m] || m, i === 0)));
    $("setup").service.append(...s.services.map((x) => new Option(x.name, x.id)));
  }
  roleChanged();
}

async function start(event) {
  event.preventDefault();
  fail();
  sample?.pause();
  $("start").disabled = true;
  const f = $("setup");
  let ctx, mic;
  try {
    if (!navigator.mediaDevices) throw new Error("Mic ke liye page ko http://localhost se kholo.");
    try {
      mic = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
      });
    } catch (e) {
      throw new Error(e.name === "NotFoundError" ? "Koi mic nahi mila. Mic ya headphone lagao."
        : "Mic ki permission nahi mili. Browser ke address bar mein lock icon par click karke Mic allow karo.");
    }
    ctx = new AudioContext();
    await ctx.resume();
    await Promise.all([ctx.audioWorklet.addModule("mic.js"), ctx.audioWorklet.addModule("player.js")]);
    const { call_id, token } = await json("/api/practice", {
      role: f.role.value, voice: f.voice.value, mood: f.mood.value, lead_id: lead?.id ?? null,
      lead: { name: f.name.value, business: f.business.value, service: f.service.value },
    });
    const ws = socket(`/ws/practice?token=${token}`);
    ws.binaryType = "arraybuffer";
    const player = new AudioWorkletNode(ctx, "player", {
      numberOfInputs: 0, outputChannelCount: [1], processorOptions: { rate: 24000 },
    });
    player.connect(ctx.destination);
    const micNode = new AudioWorkletNode(ctx, "mic", { numberOfOutputs: 0 });
    micNode.port.onmessage = ({ data }) => { if (ws.readyState === 1) ws.send(data); };
    ctx.createMediaStreamSource(mic).connect(micNode);

    const began = Date.now();
    const tick = setInterval(() => { $("timer").textContent = clock((Date.now() - began) / 1000); }, 500);
    call = { id: call_id, role: f.role.value, ws, ctx, mic, player, tick };
    view.talk.replaceChildren();
    view.partial.textContent = view.speed.textContent = "";
    $("timer").textContent = "0:00";
    $("state").textContent = "Connect ho raha hai";
    $("setupBox").hidden = true;
    $("live").hidden = false;
    window.scrollTo(0, 0);
    ws.onopen = () => { $("state").textContent = "Call chal rahi hai, boliye"; };
    ws.onmessage = ({ data }) => {
      if (typeof data !== "string") return player.port.postMessage(data, [data]);
      const m = JSON.parse(data);
      if (m.type === "clear") player.port.postMessage("clear");
      else showEvent(m, view, call?.role);
      if (m.type === "error" && call) call.error = m.message;
    };
    ws.onclose = finish;
  } catch (e) {
    mic?.getTracks().forEach((t) => t.stop());
    ctx?.close();
    fail(e.message);
  }
  $("start").disabled = false;
}
function finish() {
  if (!call) return;
  const done = call;
  call = null;
  clearInterval(done.tick);
  done.mic.getTracks().forEach((t) => t.stop());
  setTimeout(() => done.ctx.close(), 600);  // let the last word finish
  location.hash = `call/${done.id}`;
  if (done.error) setTimeout(() => fail(done.error), 50);  // after the page change clears old errors
}

$("setup").onsubmit = start;
$("setup").onchange = roleChanged;
$("leadClear").onclick = () => { lead = null; roleChanged(); };
$("end").onclick = () => call?.ws.close();
window.addEventListener("beforeunload", (e) => { if (call) e.preventDefault(); });
