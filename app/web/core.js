// Small helpers shared by every page.
export const $ = (id) => document.getElementById(id);
export const OUTCOME = {
  meeting_booked: "Meeting book hui", proposal_requested: "Proposal maanga", verbal_yes: "Haan bola",
  callback: "Baad mein call karna hai", not_interested: "Interest nahi hai", do_not_call: "Dobara call nahi karni",
  no_answer: "Koi baat nahi hui", voicemail: "Voicemail", failed: "Call poori nahi hui",
};
export const MOOD = { busy: "Busy", price_sensitive: "Paise ko lekar sakht", interested: "Interested", rude: "Chidchida" };
const TOOL = {
  book_meeting: "Meeting save hui", save_callback: "Callback save hua", save_deal_draft: "Deal draft save hua",
  request_transfer_to_owner: "Aapse baat karne ki request aayi", mark_do_not_call: "Do-not-call mein daala",
};

export function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;  // never innerHTML: transcripts and leads are untrusted
  if (cls) node.className = cls;
  return node;
}
export function button(text, onclick, cls) {
  const b = el("button", text, cls);
  b.type = "button";
  b.onclick = onclick;
  return b;
}
export function fail(message) {
  $("error").textContent = message || "";
  $("error").hidden = !message;
  if (message) $("error").scrollIntoView({ block: "nearest" });
}
export async function api(path, body) {
  let res;
  try {
    res = await fetch(path, body && {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
  } catch {
    throw new Error("App se connection nahi hai. Terminal mein dekho ki app chal rahi hai.");
  }
  if (res.ok) return res;
  if (res.status === 401 && path !== "/api/login") document.dispatchEvent(new Event("logged-out"));
  const detail = (await res.json().catch(() => ({}))).detail;
  throw new Error(typeof detail === "string" ? detail : "Kuch galat bhara hai. Fields dobara dekho.");
}
export const json = async (path, body) => (await api(path, body)).json();
export const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
export const when = (iso) => new Date(iso).toLocaleString("en-IN", {
  timeZone: "Asia/Kolkata", day: "numeric", month: "short", hour: "numeric", minute: "2-digit",
});
export const socket = (path) => new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}${path}`);

// ---------- transcript ----------
const speaker = (who, role, live) => who === "user"
  ? (role === "agent" ? (live ? "Client" : "Aap") : (live ? "Seller" : "Aap"))
  : role === "agent" ? "Agent" : (live ? "AI client" : "Client");
export function bubble(who, text, role, live = false) {
  const li = el("li", null, who);
  li.append(el("small", speaker(who, role, live)), text);
  return li;
}
// Adds one event of a running call to a list. `view` has talk, partial and speed elements.
export function showEvent(m, view, role, live) {
  const add = (node) => {
    view.talk.append(node);
    view.talk.scrollTop = view.talk.scrollHeight;
  };
  if (m.type === "partial") view.partial.textContent = m.text;
  else if (m.type === "turn") {
    if (m.speaker === "user") view.partial.textContent = "";
    add(bubble(m.speaker, m.text, role, live));
  } else if (m.type === "timing") view.speed.textContent = `Pichla jawab ${(m.total_ms / 1000).toFixed(1)} second mein`;
  else if (m.type === "recording") add(el("li", "Recording band, is call ki audio delete ho gayi", "note"));
  else if (m.type === "tool" && TOOL[m.name] && m.result.status !== "error") add(el("li", TOOL[m.name], "note"));
  else if (m.type === "error") add(el("li", m.message, "note"));
}
