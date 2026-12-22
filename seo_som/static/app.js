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
// A light trail: each month is a flat run, and every turn is a rounded right angle.
function trailPath(volumes, left, step, y) {
  let d = `M${left},${y(volumes[0])}`;
  volumes.forEach((volume, i) => {
    const x = left + (i + 1) * step;
    if (i === volumes.length - 1) { d += `H${x}`; return; }
    const from = y(volume), to = y(volumes[i + 1]);
    const r = Math.min(6, Math.abs(to - from) / 2, step / 2), way = Math.sign(to - from);
    d += r < .5 ? `H${x}V${to}` : `H${x - r}Q${x},${from} ${x},${from + way * r}V${to - way * r}Q${x},${to} ${x + r},${to}`;
  });
  return d;
}

// Compares the last 12 months with the 12 before them.
function trailChart(points, label, width) {
  const before = points.slice(0, 12), now = points.slice(12);
  const W = innerWidth < 600 ? 320 : width, H = 200, left = 42, right = 52, top = 10, bottom = 26;
  const max = Math.max(...points.map((p) => p.volume));
  const rough = max / 3, power = 10 ** Math.floor(Math.log10(rough));
  const tick = [1, 2, 2.5, 5, 10].map((n) => n * power).find((n) => n >= rough);
  const ceiling = tick * Math.ceil(max / tick);
  const step = (W - left - right) / 12;
  const middle = (i) => left + (i + .5) * step;
  const y = (v) => top + (1 - v / ceiling) * (H - top - bottom);
  const chart = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `${label}: ${whole(now[11].volume)} in ${monthName(now[11].month)}, compared with ${whole(before[11].volume)} a year earlier` });
  for (let v = 0; v <= ceiling + tick / 2; v += tick) {
    chart.append(svg("line", { class: "grid", x1: left, x2: W - right, y1: y(v), y2: y(v) }), svg("text", { x: left - 8, y: y(v) + 4, "text-anchor": "end" }, compact(v)));
  }
  const every = W < 400 ? 3 : 1;
  now.forEach((p, i) => { if ((11 - i) % every === 0) chart.append(svg("text", { x: middle(i), y: H - 4, "text-anchor": "middle" }, monthName(p.month).slice(0, 3))); });
  const cross = svg("line", { class: "cross", y1: top, y2: H - bottom, visibility: "hidden" });
  chart.append(cross);
  const ends = [["before", before], ["now", now]].map(([name, series]) => {
    chart.append(svg("path", { class: `trail ${name}`, pathLength: 1, d: trailPath(series.map((p) => p.volume), left, step, y) }));
    const head = svg("circle", { class: `head ${name}`, r: 4, cx: W - right, cy: y(series[11].volume) });
    chart.append(head);
    return head;
  });
  chart.append(svg("text", { class: "end", x: W - right + 9, y: y(now[11].volume) + 4 }, compact(now[11].volume)));
  // The earlier year is labeled only when the two numbers won't touch.
  if (Math.abs(y(now[11].volume) - y(before[11].volume)) > 17) chart.append(svg("text", { x: W - right + 9, y: y(before[11].volume) + 4 }, compact(before[11].volume)));

  const tip = el("div", { class: "tip", hidden: true });
  const place = (i) => ends.forEach((head, n) => {
    head.setAttribute("cx", i == null ? W - right : middle(i));
    head.setAttribute("cy", y([before, now][n][i ?? 11].volume));
  });
  chart.addEventListener("pointermove", (event) => {
    const box = chart.getBoundingClientRect();
    const at = ((event.clientX - box.left) / box.width) * W;
    const i = Math.max(0, Math.min(11, Math.floor((at - left) / step)));
    cross.setAttribute("x1", middle(i)); cross.setAttribute("x2", middle(i)); cross.setAttribute("visibility", "visible");
    place(i);
    tip.replaceChildren(...[["now", now[i]], ["before", before[i]]].map(([name, p]) => el("div", { class: "legend" }, el("span", { class: name }, el("b", {}, whole(p.volume)), ` ${monthName(p.month)}`))));
    tip.style.left = `${Math.min(84, Math.max(16, (middle(i) / W) * 100))}%`;
    tip.hidden = false;
  });
  chart.addEventListener("pointerleave", () => { tip.hidden = true; cross.setAttribute("visibility", "hidden"); place(null); });
  const values = el("details", { class: "values" }, el("summary", {}, "Show monthly values"),
    el("div", { tabindex: "0" }, table(["Month", "Searches", "Year before"], now.map((p, i) => [monthName(p.month), whole(p.volume), whole(before[i].volume)]))));
  return el("div", {}, el("div", { class: "chart" }, chart, tip), values);
}
const table = (heads, rows) => el("table", {},
  el("thead", {}, el("tr", {}, heads.map((h) => el("th", { scope: "col" }, h)))),
  el("tbody", {}, rows.map((r) => el("tr", {}, r.map((c) => el("td", {}, c))))));

// Six arcs, clockwise from the top in CRITERIA order. A longer cyan arc is a higher score.
function disc(criteria) {
  const text = Object.entries(CRITERIA).map(([key, name]) => `${name}: ${criteria[key]?.toFixed(1) ?? "no evidence"}`);
  const ring = svg("svg", { class: "disc", viewBox: "0 0 28 28", role: "img", "aria-label": text.join(", ") });
  const point = (deg) => { const a = ((deg - 90) * Math.PI) / 180; return `${(14 + 11.5 * Math.cos(a)).toFixed(2)},${(14 + 11.5 * Math.sin(a)).toFixed(2)}`; };
  const arc = (from, size, name) => svg("path", { class: name, d: `M${point(from)}A11.5,11.5 0 0 1 ${point(from + size)}` });
  ring.append(svg("title", {}, text.join("\n")));
  Object.keys(CRITERIA).forEach((key, i) => {
    if (criteria[key] == null) return; // no evidence leaves a gap in the ring
    const size = Math.max(3, ((criteria[key] - 1) / 4) * 50); // 1 is nearly empty, 5 is full
    ring.append(arc(i * 60 + 5, 50, "track"), arc(i * 60 + 5, size, "fill"));
  });
  return ring;
}

// Dashboard ------------------------------------------------------------
let openId = null;
let latest = 0;
let drawn = false;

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
    $("trend").replaceChildren(trend.length ? trailChart(trend, "Combined monthly searches", 700) : el("p", { class: "sub" }, "No search volume to show."));
    $("trend").classList.toggle("drawing", !drawn); // the trails ride in once, on the first load
    drawn = true;
    setTimeout(() => $("trend").classList.remove("drawing"), 1200); // never leave the chart half drawn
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
      el("td", {}, s.average_score ? meter : s.enabled ? "Not used" : "Off"),
      el("td", { class: "num" }, s.average_score?.toFixed(1) ?? ""));
  });
  $("sources").replaceChildren(el("table", { class: "source-table" },
    el("thead", { class: "unseen" }, el("tr", {}, ["Source", "Average", "Score out of 5"].map((h) => el("th", { scope: "col" }, h)))), el("tbody", {}, rows)));
}

function renderBoard({ total, items }) {
  $("trend-title").textContent = `Monthly searches, top ${items.length} combined`;
  $("board-title").textContent = items.length === 10 ? "Top 10" : `Top ${items.length}`;
  $("board-sub").textContent = `From ${total} matches. Select a name for the evidence, or × to rule it out.`;
  $("export-csv").disabled = $("export-sheets").disabled = !items.length;
  if (!items.length) {
    $("board").replaceChildren(el("p", { class: "empty" }, "Nothing matches this search. Clear a filter, or restore something you ruled out."));
    return;
  }
  const head = [["Rank", "num"], ["Opportunity"], ["Six scores"], ["Overall", "num"], ["Searches a month", "num opt"], ["Yearly growth", "num opt"], ["Estimated SOM", "num opt"], [el("span", { class: "unseen" }, "Rule out")]];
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
      el("td", {}, disc(item.criteria)),
      el("td", { class: "num score" }, item.score.toFixed(2)),
      el("td", { class: "num opt" }, whole(item.monthly_searches)),
      el("td", { class: "num opt" }, percent(item.yearly_growth)),
      el("td", { class: "num opt" }, money(item.som.base)),
      el("td", {}, el("button", { type: "button", class: "x", "aria-label": `Rule out ${item.name}`, title: "Rule out", onclick: guard(() => ruleOut(item, row)) }, "×")));
    body.append(row, detail);
  }
  $("board").replaceChildren(el("table", { class: "board" }, el("thead", {}, el("tr", {}, head.map(([text, cls = ""]) => el("th", { scope: "col", class: cls }, text)))), body));
}

// Always the same nine facts in the same order, so opportunities are quick to compare.
function brief(item) {
  const { som } = item;
  const lines = [
    ["Problem", item.problem],
    ["Customers", item.customers],
    ["Regions", item.geographies.join(", ")],
    ["Competitors", item.competitors.join(", ")],
    ["Monetization", item.monetization],
    ["Cost to start", `${money(item.startup_cost_low)} to ${money(item.startup_cost_high)}`],
    ["Estimated SOM", `${money(som.base)} a year (${money(som.low)} to ${money(som.high)}). ${whole(som.reachable_customers)} reachable customers × ${+(som.base_share * 100).toFixed(1)}% won × $${whole(som.annual_revenue_per_customer)} each.`],
    ["Confidence", `${Math.round(item.confidence * 100)}% of the six scores have evidence`],
    ["Next step", item.next_step],
  ];
  return el("dl", { class: "brief" }, lines.map(([name, text]) => el("div", { class: name === "Next step" ? "next" : "" }, el("dt", {}, name), el("dd", {}, text))));
}

function details(item) {
  return el("div", {},
    brief(item),
    el("div", { class: "detail-grid" },
      el("section", {}, el("h3", {}, "Monthly searches"), trailChart(item.trend, `Monthly searches for ${item.name}`, 460)),
      el("section", {}, el("h3", {}, "Evidence (simulated)"), item.signals.length
        ? table(["Measures", "Source", "Reading", "Score"], item.signals.map((s) => [CRITERIA[s.criterion], s.source_name, s.reading, s.score.toFixed(1)]))
        : el("p", { class: "sub" }, "No sources are turned on."))));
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
