// History page, and the report of one call.
import { $, MOOD, OUTCOME, bubble, clock, el, json, when } from "./core.js";

export async function open() {
  const { numbers: n, calls } = await json("/api/calls");
  const figure = (label, value) => {
    const box = el("div");
    box.append(el("dt", label), el("dd", value));
    return box;
  };
  $("numbers").replaceChildren(
    figure("Calls", n.calls),
    figure("Baat hui", n.calls ? `${Math.round((n.answered / n.calls) * 100)}%` : "0%"),
    figure("Meetings", n.meetings),
    figure("Kharcha per call", n.average_cost == null ? "₹0" : `₹${n.average_cost.toFixed(2)}`),
  );
  $("history").replaceChildren(...(calls.length ? calls.map((c) => {
    const link = el("a");
    link.href = `#call/${c.id}`;
    const what = c.role === "agent" ? OUTCOME[c.outcome] || "Abhi chal rahi hai" : `Meri pitch, client: ${MOOD[c.setup] || c.setup}`;
    link.append(c.lead_name ? `${c.lead_name}: ${what}` : what, el("small", `${when(c.started_at)}, ${clock(c.duration || 0)}`));
    const li = el("li");
    li.append(link);
    return li;
  }) : [el("li", "Abhi koi call nahi hai. Practice page se pehli call karo.", "hint")]));
}

let showing = 0;
export async function openCall(id) {
  const mine = ++showing;
  $("report").replaceChildren(el("h2", "Report ban rahi hai"), el("p", "Isme kuch second lagte hain.", "hint"));
  let c;
  for (let i = 0; i < 45; i++) {
    c = await json(`/api/calls/${id}`);
    const age = (Date.now() - new Date(c.started_at)) / 1000 - (c.duration || 0);
    if (mine !== showing) return;
    if (c.review || (c.outcome && age > 60)) break;  // an old call without a review never gets one
    await new Promise((r) => setTimeout(r, 1000));
    if (mine !== showing) return;
  }
  report(c);
}
export function leaveCall() { showing++; }

const section = (title, ...nodes) => [el("h3", title), ...nodes];
function list(items, tag = "ul") {
  const l = el(tag);
  l.append(...items.map((i) => (i instanceof Node ? i : el("li", i))));
  return l;
}
function report(c) {
  const out = [];
  const r = c.review || {};
  if (c.role === "agent") out.push(el("h2", OUTCOME[c.outcome] || "Call khatam"));
  else out.push(el("h2", "Aapki pitch ka score"), el("p", r.score == null ? "Score nahi ban paaya" : `${r.score}/10`, r.score == null ? "hint" : "score"));
  out.push(...section("Kya hua", el("p", c.summary || "Is call ki summary nahi bani.")));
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
    const at = isNaN(new Date(m.at)) ? m.at : when(m.at);
    return `${m.kind === "meeting" ? "Meeting" : "Callback"}: ${at}${m.topic ? `, ${m.topic}` : ""}`;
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
  const facts = [when(c.started_at), `samay ${clock(c.duration || 0)}`];
  if (c.timings.length) facts.push(`average jawab ${(c.timings.reduce((a, t) => a + t.total_ms, 0) / c.timings.length / 1000).toFixed(1)} second`);
  if (c.cost_estimate != null) facts.push(`andaazan kharcha ₹${c.cost_estimate.toFixed(2)} (GST aur summary alag)`);
  out.push(el("p", facts.join(", "), "hint"));
  $("report").replaceChildren(...out);
}
