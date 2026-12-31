// Settings page: the values of config/agency.yaml, and which keys are in place.
import { $, el, fail, json } from "./core.js";

const form = $("settingsForm");
const TEXT = ["agency_name", "owner_name", "agent_name", "portfolio_link", "meeting_slots", "max_minutes", "recording_days", "call_from", "call_until"];

export async function open() {
  const s = await json("/api/settings");
  for (const key of TEXT) form.elements[key].value = s[key] ?? "";
  $("prices").replaceChildren(...s.services.map((x) => {
    const label = el("label", `${x.name}, starting price (₹)`);
    const input = el("input");
    Object.assign(input, { type: "number", min: 1, step: 1, value: x.price_from ?? "", placeholder: "Pata nahi to khaali chhodo" });
    input.dataset.service = x.id;
    label.append(input);
    return label;
  }));
  const has = (ok) => (ok ? "lagi hui hai" : "khaali hai");
  $("keys").replaceChildren(
    el("li", `Sarvam key: ${has(s.keys.sarvam)}`),
    el("li", `Dimaag (LLM): ${s.llm_provider}${s.llm_provider === "anthropic" ? `, Anthropic key ${has(s.keys.anthropic)}` : ""}`),
  );
  $("saved").textContent = "";
}
form.oninput = () => { $("saved").textContent = ""; };
form.onsubmit = async (e) => {
  e.preventDefault();
  fail();
  const body = Object.fromEntries(TEXT.map((k) => [k, form.elements[k].value]));
  body.prices = Object.fromEntries([...$("prices").querySelectorAll("input")].map((i) => [i.dataset.service, i.value ? Number(i.value) : null]));
  try {
    await json("/api/settings", body);
    await open();
    $("saved").textContent = "Save ho gaya. Agli call se lagega.";
  } catch (err) { fail(err.message); }
};
