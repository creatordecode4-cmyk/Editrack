// Login, and moving between pages. The page is in the address: #leads, #call/ID and so on.
import { $, api, fail } from "./core.js";
import * as config from "./config.js";
import * as history from "./history.js";
import * as leads from "./leads.js";
import * as listen from "./listen.js";
import * as practice from "./practice.js";

const PAGES = {
  practice, leads, listen, settings: config, history,
  call: { open: history.openCall, leave: history.leaveCall },
};
let current = null;

async function go() {
  const [name, id] = location.hash.slice(1).split("/");
  const page = PAGES[name] ? name : "practice";
  PAGES[current]?.leave?.();
  current = page;
  fail();
  $("login").hidden = true;
  $("nav").hidden = false;
  for (const p of document.querySelectorAll("[data-page]")) p.hidden = p.dataset.page !== page;
  for (const a of $("nav").children) {
    const here = a.hash === `#${page}` || (page === "call" && a.hash === "#history");
    if (here) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
  window.scrollTo(0, 0);
  try { await PAGES[page].open(id); } catch (e) { if ($("login").hidden) fail(e.message); }
}
document.addEventListener("logged-out", () => {
  PAGES[current]?.leave?.();
  current = null;
  for (const p of document.querySelectorAll("[data-page]")) p.hidden = true;
  $("nav").hidden = true;
  $("login").hidden = false;
});
$("login").onsubmit = async (e) => {
  e.preventDefault();
  fail();
  try {
    await api("/api/login", { password: $("password").value });
    $("password").value = "";
    await go();
  } catch (err) { fail(err.message); }
};
window.addEventListener("hashchange", go);
go();
