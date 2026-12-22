// The dashboard only uses the public API, so anything it does, another client can do.
const API = "/api/v1";
const $ = (id) => document.getElementById(id);
const CRITERIA = { demand: "Demand", growth: "Growth", competition: "Room to compete", willingness_to_pay: "Willingness to pay", profitability: "Profitability", ease: "Ease of launch" };

const compact = (n) => new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 1 }).format(n);
const whole = (n) => n.toLocaleString("en-US");
const money = (n) => "$" + compact(n);
const percent = (n) => (n > 0 ? "+" : "") + Math.round(n * 100) + "%";
const monthName = (m) => new Date(m + "-15T12:00").toLocaleDateString("en-US", { month: "short", year: "numeric" });

// Text always goes in as text nodes, never as HTML.
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "class") node.className = value;
    else if (value !== false && value != null) node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat().filter((c) => c != null));
  return node;
}
function svg(tag, attrs = {}, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  if (text != null) node.textContent = text;
  return node;
}

async function api(path, method = "GET", body) {
  let response;
  try {
    response = await fetch(API + path, { method, headers: body ? { "Content-Type": "application/json" } : {}, body: body && JSON.stringify(body) });
  } catch {
    throw new Error("Can't reach the API. Check that the server is running.");
  }
  if (!response.ok) {
    const { detail } = await response.json().catch(() => ({}));
    throw new Error(typeof detail === "string" ? detail : detail?.[0] ? `${detail[0].loc.at(-1)}: ${detail[0].msg}` : `The request failed (${response.status}).`);
  }
  return response.status === 204 ? null : response.json();
}

let toastTimer;
function toast(message, action) {
  clearTimeout(toastTimer);
  $("toast").replaceChildren(el("span", {}, message), ...(action ? [el("button", { type: "button", onclick: action.run }, action.label)] : []));
  $("toast").hidden = false;
  toastTimer = setTimeout(() => ($("toast").hidden = true), 8000);
}
const guard = (fn) => async (...args) => { try { await fn(...args); } catch (error) { toast(error.message); } };

// Charts ---------------------------------------------------------------
function lineChart(points, label) {
  const small = innerWidth < 600; // keeps labels readable on phones
  const W = small ? 320 : 640, H = 220, left = 48, right = 52, top = 14, bottom = 26;
  const max = Math.max(...points.map((p) => p.volume));
  const rough = max / 4, power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 2.5, 5, 10].map((n) => n * power).find((n) => n >= rough);
  const ceiling = step * Math.ceil(max / step);
  const x = (i) => left + (i * (W - left - right)) / (points.length - 1);
  const y = (v) => top + (1 - v / ceiling) * (H - top - bottom);
  const chart = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `${label}: ${whole(points[0].volume)} in ${monthName(points[0].month)}, ${whole(points.at(-1).volume)} in ${monthName(points.at(-1).month)}` });
  for (let v = 0; v <= ceiling + step / 2; v += step) {
    chart.append(svg("line", { class: "grid", x1: left, x2: W - right, y1: y(v), y2: y(v) }), svg("text", { x: left - 8, y: y(v) + 4, "text-anchor": "end" }, compact(v)));
  }
  points.forEach((p, i) => { if (small ? i === 0 || i === points.length - 1 : i % 6 === 0 || i === points.length - 1) chart.append(svg("text", { x: x(i), y: H - 6, "text-anchor": "middle" }, monthName(p.month))); });
  const path = points.map((p, i) => `${i ? "L" : "M"}${x(i)},${y(p.volume)}`).join("");
  const last = points.length - 1;
  const cross = svg("line", { class: "cross", y1: top, y2: H - bottom, visibility: "hidden" });
  const dot = svg("circle", { class: "dot", r: 5, cx: x(last), cy: y(points[last].volume) });
  chart.append(svg("path", { class: "area", d: `${path}L${x(last)},${y(0)}L${x(0)},${y(0)}Z` }), cross, svg("path", { class: "line", d: path }), dot, svg("text", { class: "end", x: x(last) + 9, y: y(points[last].volume) + 4 }, compact(points[last].volume)));

  const tip = el("div", { class: "tip", hidden: true });
  const show = (i) => {
    cross.setAttribute("x1", x(i)); cross.setAttribute("x2", x(i)); cross.setAttribute("visibility", "visible");
    dot.setAttribute("cx", x(i)); dot.setAttribute("cy", y(points[i].volume));
    tip.replaceChildren(el("b", {}, whole(points[i].volume)), monthName(points[i].month));
    tip.style.left = `${Math.min(90, Math.max(10, (x(i) / W) * 100))}%`;
    tip.hidden = false;
  };
  const hide = () => { tip.hidden = true; cross.setAttribute("visibility", "hidden"); dot.setAttribute("cx", x(last)); dot.setAttribute("cy", y(points[last].volume)); };
  chart.addEventListener("pointermove", (event) => {
    const box = chart.getBoundingClientRect();
    const at = ((event.clientX - box.left) / box.width) * W;
    show(Math.max(0, Math.min(last, Math.round(((at - left) / (W - left - right)) * last))));
  });
  chart.addEventListener("pointerleave", hide);
  const values = el("details", { class: "values" }, el("summary", {}, "Show monthly values"),
    el("div", { tabindex: "0" }, table(["Month", "Searches"], points.map((p) => [monthName(p.month), whole(p.volume)]))));
  return el("div", {}, el("div", { class: "chart" }, chart, tip), values);
}
const table = (heads, rows) => el("table", {},
  el("thead", {}, el("tr", {}, heads.map((h) => el("th", { scope: "col" }, h)))),
  el("tbody", {}, rows.map((r) => el("tr", {}, r.map((c) => el("td", {}, c))))));

function strip(criteria) {
  const text = Object.entries(CRITERIA).map(([key, name]) => `${name}: ${criteria[key]?.toFixed(1) ?? "no evidence"}`).join(", ");
  return el("span", { class: "strip", role: "img", "aria-label": text, title: text.replaceAll(", ", "\n") },
    Object.keys(CRITERIA).map((key) => {
      const bar = el("i", { class: criteria[key] == null ? "none" : "" });
      if (criteria[key] != null) bar.style.height = `${criteria[key] * 20}%`;
      return bar;
    }));
}

// Dashboard ------------------------------------------------------------
let openId = null;
let latest = 0;

function query() {
  const params = new URLSearchParams();
  for (const [key, value] of new FormData($("filters"))) if (value.trim()) params.set(key, value.trim());
  return params.size ? `?${params}` : "";
}

async function loadDashboard() {
  const request = ++latest;
  $("results").setAttribute("aria-busy", "true");
  try {
    const q = query(), objective = $("filters").elements.objective.value;
    const [board, trend, sources, dismissed, plan] = await Promise.all([
      api("/opportunities" + q), api("/trends" + q), api("/sources" + q), api("/dismissals"),
      objective ? api("/research-plans/" + objective) : null,
    ]);
    if (request !== latest) return; // a newer search has started
    renderPlan(plan);
    $("trend").replaceChildren(trend.length ? lineChart(trend, "Combined monthly searches") : el("p", { class: "sub" }, "No search volume to show."));
    renderSources(sources);
    renderBoard(board);
    renderDismissed(dismissed);
  } finally {
    if (request === latest) $("results").removeAttribute("aria-busy");
  }
}

function renderPlan(plan) {
  $("plan").hidden = !plan;
  if (!plan) return;
  const uses = (key) => plan.steps.find((s) => s.criterion === key).sources.map((s) => s.toLowerCase()).join(" and ");
  $("plan").textContent = `${plan.label} research measures demand with ${uses("demand")}, growth with ${uses("growth")}, and willingness to pay with ${uses("willingness_to_pay")}.`;
}

function renderSources(sources) {
  const rows = sources.map((s) => {
    const meter = el("span", { class: "meter" }, el("i"));
    meter.firstChild.style.width = `${(s.average_score ?? 0) * 20}%`;
    return el("tr", { class: s.enabled && s.signal_count ? "" : "off" },
      el("td", { title: s.measures }, s.name),
      el("td", {}, s.average_score ? meter : s.enabled ? "Not used here" : "Turned off"),
      el("td", { class: "num" }, s.average_score?.toFixed(1) ?? ""));
  });
  $("sources").replaceChildren(el("table", { class: "source-table" },
    el("thead", {}, el("tr", {}, el("th", { scope: "col" }, "Source"), el("th", { scope: "col" }, "Average"), el("th", { scope: "col", class: "num" }, "Score"))), el("tbody", {}, rows)));
}

function renderBoard({ total, items }) {
  $("board-title").textContent = items.length === 10 ? "Top 10 opportunities" : "Top opportunities";
  $("board-sub").textContent = `Showing ${items.length} of ${total}. Select a name for the evidence, or × to rule one out.`;
  $("export-csv").disabled = $("export-sheets").disabled = !items.length;
  if (!items.length) {
    $("board").replaceChildren(el("p", { class: "empty" }, "Nothing matches this search. Clear a filter, or restore something you ruled out."));
    return;
  }
  const head = [["Rank", "num"], ["Opportunity"], ["Six scores", "strip-cell"], ["Score", "num"], ["Confidence", "num opt"], ["Searches a month", "num opt"], ["Yearly growth", "num opt"], ["Estimated SOM", "num opt"], [el("span", { class: "sub" }, "Rule out")]];
  const body = el("tbody");
  for (const item of items) {
    const open = item.id === openId;
    const detail = el("tr", { class: "detail", id: `detail-${item.id}`, hidden: !open }, el("td", { colspan: head.length }));
    if (open) detail.firstChild.append(details(item));
    const name = el("button", { type: "button", class: "name", "aria-expanded": String(open), "aria-controls": detail.id, onclick: () => {
      const opening = detail.hidden;
      for (const other of body.querySelectorAll(".detail:not([hidden])")) {
        other.hidden = true;
        other.previousSibling.dataset.open = "false";
        other.previousSibling.querySelector(".name").setAttribute("aria-expanded", "false");
      }
      openId = opening ? item.id : null;
      if (opening) { detail.firstChild.replaceChildren(details(item)); detail.hidden = false; }
      row.dataset.open = String(opening);
      name.setAttribute("aria-expanded", String(opening));
    } }, item.name);
    const row = el("tr", { class: "row", "data-open": String(open) },
      el("td", { class: "rank" }, String(item.rank)),
      el("td", {}, name, el("div", { class: "sub" }, item.customers)),
      el("td", { class: "strip-cell" }, strip(item.criteria)),
      el("td", { class: "num score" }, item.score.toFixed(2)),
      el("td", { class: "num opt" }, Math.round(item.confidence * 100) + "%"),
      el("td", { class: "num opt" }, whole(item.monthly_searches)),
      el("td", { class: "num opt" }, percent(item.yearly_growth)),
      el("td", { class: "num opt" }, money(item.som.base)),
      el("td", {}, el("button", { type: "button", class: "x", "aria-label": `Rule out ${item.name}`, title: "Rule out", onclick: guard(() => ruleOut(item, row)) }, "×")));
    body.append(row, detail);
  }
  $("board").replaceChildren(el("table", { class: "board" }, el("thead", {}, el("tr", {}, head.map(([text, cls = ""]) => el("th", { scope: "col", class: cls }, text)))), body));
}

function details(item) {
  const facts = {
    "Estimated SOM": `${money(item.som.low)} low, ${money(item.som.base)} base, ${money(item.som.high)} high per year. Base case: ${whole(item.som.reachable_customers)} reachable customers × ${+(item.som.base_share * 100).toFixed(1)}% won × $${whole(item.som.annual_revenue_per_customer)} each.`,
    "Confidence": `${Math.round(item.confidence * 100)}% of the six scores have evidence`,
    "Customers": item.customers,
    "Competitors": item.competitors.join(", "),
    "Monetization": item.monetization,
    "Cost to start": `${money(item.startup_cost_low)} to ${money(item.startup_cost_high)}`,
    "Next step": item.next_step,
  };
  return el("div", { class: "detail-grid" },
    el("p", { class: "lead" }, item.problem),
    el("section", {}, el("h3", {}, "Search volume"), lineChart(item.trend, `Monthly searches for ${item.name}`)),
    el("section", {}, el("h3", {}, "Evidence (simulated)"), item.signals.length
      ? table(["Measures", "Source", "Reading", "Score"], item.signals.map((s) => [CRITERIA[s.criterion], s.source_name, s.reading, s.score.toFixed(1)]))
      : el("p", { class: "sub" }, "No sources are turned on.")),
    el("section", { class: "lead" }, el("dl", {}, Object.entries(facts).flatMap(([k, v]) => [el("dt", {}, k), el("dd", {}, v)]))));
}

async function ruleOut(item, row) {
  row.classList.add("leaving");
  row.querySelector(".x").disabled = true;
  try {
    await api(`/dismissals/${item.id}`, "PUT");
  } catch (error) {
    row.classList.remove("leaving");
    row.querySelector(".x").disabled = false;
    throw error;
  }
  if (openId === item.id) openId = null;
  toast(`Ruled out “${item.name}”.`, { label: "Undo", run: guard(() => restore(item.id, item.name)) });
  await loadDashboard();
}
async function restore(id, name) {
  await api(`/dismissals/${id}`, "DELETE");
  toast(`Restored “${name}”.`);
  await loadDashboard();
}
function renderDismissed(list) {
  $("passed").hidden = !list.length;
  $("passed-list").replaceChildren(...list.map((d) => el("li", {}, d.name, el("button", { type: "button", "aria-label": `Restore ${d.name}`, onclick: guard(() => restore(d.opportunity_id, d.name)) }, "Restore"))));
}

// Settings -------------------------------------------------------------
async function loadSettings() {
  const [profile, connectors] = await Promise.all([api("/profile"), api("/connectors")]);
  for (const [key, value] of Object.entries(profile)) $("profile").elements[key].value = value;
  const sheets = connectors.find((c) => c.id === "google_sheets");
  $("sheets").elements.enabled.checked = sheets.enabled;
  $("sheets").elements.spreadsheet_name.value = sheets.spreadsheet_name;
  $("connectors").replaceChildren(...connectors.filter((c) => c.kind === "source").map((c) => {
    const box = el("input", { type: "checkbox", disabled: c.locked, onchange: guard(async () => {
      try {
        await api(`/connectors/${c.id}`, "PATCH", { enabled: box.checked });
        toast(`${c.name} is ${box.checked ? "on" : "off"}.`);
      } catch (error) { box.checked = !box.checked; throw error; }
    }) });
    box.checked = c.enabled;
    return el("li", {}, el("label", {}, box, el("span", {}, c.name, el("span", {}, c.measures + (c.locked ? ". Always on." : "")))));
  }));
}

// Wiring ---------------------------------------------------------------
const route = guard(async () => {
  const page = location.hash === "#/settings" ? "settings" : "dashboard";
  $("dashboard").hidden = page !== "dashboard";
  $("settings").hidden = page !== "settings";
  for (const link of document.querySelectorAll("[data-nav]")) link.dataset.nav === page ? link.setAttribute("aria-current", "page") : link.removeAttribute("aria-current");
  await (page === "settings" ? loadSettings() : loadDashboard());
});

let typing;
const search = guard(loadDashboard);
$("filters").addEventListener("input", () => { clearTimeout(typing); typing = setTimeout(search, 250); });
$("filters").addEventListener("submit", (event) => { event.preventDefault(); search(); });
$("filters").addEventListener("reset", () => setTimeout(search));
$("export-csv").addEventListener("click", () => { location.href = `${API}/exports/opportunities.csv${query()}`; });
$("export-sheets").addEventListener("click", guard(async () => {
  const sheets = (await api("/connectors")).find((c) => c.id === "google_sheets");
  if (!sheets.enabled) return toast("Google Sheets exports are off.", { label: "Open settings", run: () => { location.hash = "#/settings"; } });
  toast((await api("/exports/google-sheets" + query(), "POST")).message);
}));
$("profile").addEventListener("submit", guard(async (event) => {
  event.preventDefault();
  await api("/profile", "PUT", Object.fromEntries(new FormData($("profile"))));
  toast("Profile saved.");
}));
$("sheets").addEventListener("submit", guard(async (event) => {
  event.preventDefault();
  const form = $("sheets").elements;
  await api("/connectors/google_sheets", "PATCH", { enabled: form.enabled.checked, spreadsheet_name: form.spreadsheet_name.value });
  toast("Google Sheets settings saved.");
}));
addEventListener("hashchange", route);

guard(async () => {
  for (const [name, choices] of Object.entries(await api("/options"))) {
    $("filters").elements[name].append(...choices.map((c) => el("option", { value: c.value }, c.label)));
  }
})();
route();
