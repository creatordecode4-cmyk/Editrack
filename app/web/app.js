const $ = (id) => document.getElementById(id);
const OUTCOME = {
  meeting_booked: "Meeting book hui", proposal_requested: "Proposal maanga", verbal_yes: "Haan bola",
  callback: "Baad mein call karna hai", not_interested: "Interest nahi hai", do_not_call: "Dobara call nahi karni",
  no_answer: "Koi baat nahi hui", voicemail: "Voicemail", failed: "Call poori nahi hui",
};
const MOOD = { busy: "Busy", price_sensitive: "Paise ko lekar sakht", interested: "Interested", rude: "Chidchida" };
const TOOL = {
  book_meeting: "Meeting save hui", save_callback: "Callback save hua", save_deal_draft: "Deal draft save hua",
  request_transfer_to_owner: "Aapse baat karne ki request aayi", mark_do_not_call: "Do-not-call mein daala",
};
let call = null;
let sample = null;

function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;  // never innerHTML: transcripts are untrusted
  if (cls) node.className = cls;
  return node;
}
function show(id) {
  for (const s of ["login", "home", "live", "result"]) $(s).hidden = s !== id;
  window.scrollTo(0, 0);
}
function fail(message) {
  $("error").textContent = message || "";
  $("error").hidden = !message;
  if (message) $("error").scrollIntoView({ block: "nearest" });
}
async function api(path, body) {
  let res;
  try {
    res = await fetch(path, body && {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
  } catch {
    throw new Error("App se connection nahi hai. Terminal mein dekho ki app chal rahi hai.");
  }
  if (res.ok) return res;
  if (res.status === 401 && path !== "/api/login") show("login");
  const detail = (await res.json().catch(() => ({}))).detail;
  throw new Error(typeof detail === "string" ? detail : "Kuch galat ho gaya. Dobara try karo.");
}
const json = async (path, body) => (await api(path, body)).json();
const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

// ---------- setup screen ----------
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
  $("leadTitle").textContent = selling ? "Aap kaun ho? (nakli bhi chalega)" : "Client kaun hai? (khaali chhod sakte ho)";
}
async function playSample(id, button) {
  fail();
  sample?.pause();
  button.disabled = true;
  button.textContent = "Ruko";
  try {
    const url = URL.createObjectURL(await (await api("/api/voice-sample", { voice: id })).blob());
    sample = new Audio(url);
    sample.onended = () => URL.revokeObjectURL(url);
    await sample.play();
  } catch (e) { fail(e.message); }
  button.disabled = false;
  button.textContent = "Suno";
}
async function home() {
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
  await history();
  show("home");
}
async function history() {
  const calls = await json("/api/calls");
  $("history").replaceChildren(...(calls.length ? calls.map((c) => {
    const row = el("button");
    const when = new Date(c.started_at).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
    row.append(
      c.role === "agent" ? OUTCOME[c.outcome] || "Chal rahi hai" : `Meri pitch, client: ${MOOD[c.setup] || c.setup}`,
      el("small", `${when}, ${clock(c.duration || 0)}`),
    );
    row.onclick = () => openCall(c.id);
    const li = el("li");
    li.append(row);
    return li;
  }) : [el("li", "Abhi koi call nahi hai. Upar se pehli practice call shuru karo.", "hint")]));
}

// ---------- live call ----------
const name = (speaker, role) => speaker === "user" ? "Aap" : role === "agent" ? "Agent" : "Client";
function bubble(speaker, text, role) {
  const li = el("li", null, speaker);
  li.append(el("small", name(speaker, role)), text);
  return li;
}
function addTalk(node) {
  $("talk").append(node);
  $("talk").scrollTop = $("talk").scrollHeight;
}
function onEvent(m) {
  if (m.type === "clear") call.player.port.postMessage("clear");
  else if (m.type === "partial") $("partial").textContent = m.text;
  else if (m.type === "turn") {
    if (m.speaker === "user") $("partial").textContent = "";
    addTalk(bubble(m.speaker, m.text, call.role));
  } else if (m.type === "timing") $("speed").textContent = `Pichla jawab ${(m.total_ms / 1000).toFixed(1)} second mein`;
  else if (m.type === "recording") addTalk(el("li", "Recording band, is call ki audio delete ho gayi", "note"));
  else if (m.type === "tool" && TOOL[m.name] && m.result.status !== "error") addTalk(el("li", TOOL[m.name], "note"));
  else if (m.type === "error") { call.error = m.message; fail(m.message); }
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
      role: f.role.value, voice: f.voice.value, mood: f.mood.value,
      lead: { name: f.name.value, business: f.business.value, service: f.service.value },
    });
    const ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/practice?token=${token}`);
    ws.binaryType = "arraybuffer";
    const player = new AudioWorkletNode(ctx, "player", { numberOfInputs: 0, outputChannelCount: [1] });
    player.connect(ctx.destination);
    const micNode = new AudioWorkletNode(ctx, "mic", { numberOfOutputs: 0 });
    micNode.port.onmessage = ({ data }) => { if (ws.readyState === 1) ws.send(data); };
    ctx.createMediaStreamSource(mic).connect(micNode);

    const began = Date.now();
    const tick = setInterval(() => { $("timer").textContent = clock((Date.now() - began) / 1000); }, 500);
    call = { id: call_id, role: f.role.value, ws, ctx, mic, player, tick };
    $("talk").replaceChildren();
    $("partial").textContent = $("speed").textContent = "";
    $("timer").textContent = "0:00";
    $("state").textContent = "Connect ho raha hai";
    show("live");
    ws.onopen = () => { $("state").textContent = "Call chal rahi hai, boliye"; };
    ws.onmessage = ({ data }) => {
      if (typeof data === "string") onEvent(JSON.parse(data));
      else player.port.postMessage(data, [data]);
    };
    ws.onclose = finish;
  } catch (e) {
    mic?.getTracks().forEach((t) => t.stop());
    ctx?.close();
    fail(e.message);
  }
  $("start").disabled = false;
}
async function finish() {
  if (!call) return;
  const done = call;
  call = null;
  clearInterval(done.tick);
  done.mic.getTracks().forEach((t) => t.stop());
  $("state").textContent = "Call khatam";
  setTimeout(() => done.ctx.close(), 600);  // let the last word finish
  await openCall(done.id, true, done.error);
}

// ---------- result ----------
async function openCall(id, fresh = false, error = "") {
  fail(error);
  $("report").replaceChildren(el("h2", "Report ban rahi hai"), el("p", "Isme kuch second lagte hain.", "hint"));
  show("result");
  try {
    let c;
    for (let i = 0; i < 45; i++) {
      c = await json(`/api/calls/${id}`);
      if (c.review || !fresh) break;
      await new Promise((r) => setTimeout(r, 1000));
    }
    if (!$("result").hidden) report(c);
  } catch (e) { fail(e.message); }
}
function section(title, ...nodes) { return [el("h3", title), ...nodes]; }
function list(items, tag = "ul") {
  const l = el(tag);
  l.append(...items.map((i) => (i instanceof Node ? i : el("li", i))));
  return l;
}
function report(c) {
  const out = [];
  const r = c.review || {};
  const selling = c.role === "agent";
  if (selling) out.push(el("h2", OUTCOME[c.outcome] || c.outcome || "Call khatam"));
  else out.push(el("h2", "Aapki pitch ka score"), el("p", r.score == null ? "Score nahi ban paaya" : `${r.score}/10`, r.score == null ? "hint" : "score"));
  out.push(...section("Kya hua", el("p", c.summary || "Summary abhi nahi bani hai.")));
  if (r.good) out.push(...section("Kya achha kiya", el("p", r.good)));
  if (r.improvements?.length) {
    out.push(...section("3 cheezein sudhaaro", list(r.improvements.map((t) => {
      const li = el("li", t.problem);
      li.append(el("br"), el("b", "Aise bolo: "), t.try_this);
      return li;
    }), "ol")));
  }
  if (c.next_action) out.push(...section("Ab kya karna hai", el("p", c.next_action)));
  if (c.meetings.length) out.push(...section("Save hua", list(c.meetings.map((m) => {
    const at = new Date(m.at);
    const when = isNaN(at) ? m.at : at.toLocaleString("en-IN", { timeZone: "Asia/Kolkata", dateStyle: "medium", timeStyle: "short" });
    return `${m.kind === "meeting" ? "Meeting" : "Callback"}: ${when}${m.topic ? `, ${m.topic}` : ""}`;
  }))));
  if (c.deals.length) out.push(...section("Deal draft", list(c.deals.map((d) => `${d.service}: ${d.scope}. Budget: ${d.budget}. ${d.notes}`))));
  if (r.missed?.length) out.push(...section("Dhyaan do: agent ne ye save nahi kiya", list(r.missed)));
  if (r.open_questions?.length) out.push(...section("Inka jawab aapko dena hai", list(r.open_questions)));
  if (c.has_recording) {
    const audio = el("audio");
    Object.assign(audio, { controls: true, preload: "none", src: `/api/calls/${c.id}/recording` });
    out.push(...section("Recording", audio));
  }
  if (c.turns.length) {
    const talk = el("ol", null, "talk");
    talk.append(...c.turns.map((t) => bubble(t.speaker, t.text, c.role)));
    out.push(...section("Poori baat", talk));
  }
  const facts = [`Samay ${clock(c.duration || 0)}`];
  if (c.timings.length) facts.push(`average jawab ${(c.timings.reduce((a, t) => a + t.total_ms, 0) / c.timings.length / 1000).toFixed(1)} second`);
  if (c.cost_estimate != null) facts.push(`andaazan kharcha ₹${c.cost_estimate.toFixed(2)} (GST aur summary alag)`);
  out.push(el("p", facts.join(", "), "hint"));
  $("report").replaceChildren(...out);
}

// ---------- start ----------
$("login").onsubmit = async (e) => {
  e.preventDefault();
  fail();
  try {
    await api("/api/login", { password: $("password").value });
    $("password").value = "";
    await home();
  } catch (err) { fail(err.message); }
};
$("setup").onsubmit = start;
$("setup").onchange = roleChanged;
$("end").onclick = () => call?.ws.close();
$("back").onclick = () => { fail(); home().catch((e) => fail(e.message)); };
home().catch((e) => { if ($("login").hidden) fail(e.message); });
