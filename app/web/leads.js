// Leads page: add a lead, see its consent, and see exactly why it can't be called.
import { $, button, el, fail, json, when } from "./core.js";
import { practiseWith } from "./practice.js";

const CONSENT = { inquiry: "Khud inquiry ki", explicit: "Call ki saaf sehmati di" };

async function act(id, action, question) {
  if (question && !confirm(question)) return;
  fail();
  try {
    await json(`/api/leads/${id}/${action}`, {});
    await list();
  } catch (e) { fail(e.message); }
}
function card(l, services) {
  const li = el("li", null, "lead");
  li.append(el("b", l.name), el("span", l.phone, "phone"));
  const about = [l.business, services[l.service_interest]].filter(Boolean).join(", ");
  if (about) li.append(el("p", about, "hint"));
  if (l.notes) li.append(el("p", l.notes, "hint"));

  let consent = "Sehmati: record nahi hai";
  if (l.consent_type) {
    consent = `Sehmati: ${CONSENT[l.consent_type]}, ${when(l.consent_at)}`;
    if (l.consent_source) consent += `, ${l.consent_source}`;
    if (l.consent_withdrawn_at) consent += ` (${when(l.consent_withdrawn_at)} ko wapas li)`;
  }
  li.append(el("p", consent));
  if (l.dnd_checked_at) li.append(el("p", `DND check: ${when(l.dnd_checked_at)}`));

  const gate = el("div", null, l.can_call ? "gate ok" : "gate");
  gate.append(el("b", l.can_call ? (l.is_test ? "Aapka test number, niyam poore hain" : "Saare niyam poore hain") : "Call nahi ho sakti, kyunki:"));
  if (!l.can_call) {
    const why = el("ul");
    why.append(...l.reasons.map((r) => el("li", r)));
    gate.append(why);
  }
  const row = el("div", null, "row");
  row.append(button("Practice karo", () => practiseWith(l)));
  row.append(button("DND check aaj kiya", () => act(l.id, "dnd-checked")));
  if (l.consent_type && !l.consent_withdrawn_at) {
    row.append(button("Sehmati wapas li", () => act(l.id, "withdraw", `${l.name} ne call ki sehmati wapas le li? Yeh wapas nahi badlega.`)));
  }
  if (l.status !== "do_not_call") {
    row.append(button("Do-not-call", () => act(l.id, "block", `${l.name} ko do-not-call list mein daalna hai? Yeh wapas nahi badlega.`), "warn"));
  }
  li.append(gate, row);
  return li;
}
async function list() {
  const [leads, setup] = await Promise.all([json("/api/leads"), json("/api/setup")]);
  const select = $("leadForm").service;
  if (select.options.length === 1) select.append(...setup.services.map((s) => new Option(s.name, s.id)));
  const services = Object.fromEntries(setup.services.map((s) => [s.id, s.name]));
  $("leadList").replaceChildren(...(leads.length ? leads.map((l) => card(l, services))
    : [el("li", "Abhi koi lead nahi hai. Upar se pehli lead jodo.", "hint")]));
}
export const open = list;

const form = $("leadForm");
form.onchange = () => { $("consentBox").hidden = !form.consent_type.value; form.consent_at.required = !!form.consent_type.value; };
form.onsubmit = async (e) => {
  e.preventDefault();
  fail();
  try {
    await json("/api/leads", Object.fromEntries(new FormData(form)));
    form.reset();
    form.onchange();
    $("leadAdd").open = false;
    await list();
  } catch (err) { fail(err.message); }
};
