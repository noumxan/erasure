import { auditReply, renderLetter, responseDeadline, daysRemaining, statusLabel, formatLong, score, todayISO } from "./core.js";

const $ = (sel) => document.querySelector(sel);
const STORE_KEY = "erasure.requests.v1";
const OPEN = ["sent", "acknowledged", "extended"];
const STATUSES = ["sent", "acknowledged", "extended", "completed", "refused", "escalated"];

const state = { companies: [], templates: {}, letter: null };

// ---------- storage (localStorage can throw in private modes) ----------
function loadRequests() {
  try { return JSON.parse(localStorage.getItem(STORE_KEY)) || []; } catch { return []; }
}
function saveRequests(list) {
  try { localStorage.setItem(STORE_KEY, JSON.stringify(list)); } catch { toast("Couldn't save: browser storage is unavailable"); }
}

function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => t.classList.remove("show"), 2200);
}

const escapeHTML = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

// ---------- tabs ----------
function showTab(name) {
  document.querySelectorAll("[role=tab]").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === name)));
  document.querySelectorAll("[role=tabpanel]").forEach((p) => (p.hidden = p.id !== `tab-${name}`));
  if (name === "tracker") renderTracker();
}
document.querySelectorAll("[role=tab]").forEach((b) => b.addEventListener("click", () => showTab(b.dataset.tab)));

// ---------- companies ----------
function findCompany(query) {
  const q = query.trim().toLowerCase();
  if (!q) return null;
  return (
    state.companies.find((c) => c.name.toLowerCase() === q || c.id === q) ||
    state.companies.find((c) => [c.name, ...c.aliases].some((n) => n.toLowerCase() === q)) ||
    null
  );
}

function renderCompanyInfo() {
  const c = findCompany($("#company-search").value);
  const box = $("#company-info");
  if (!c) { box.hidden = true; return; }
  const where = c.contact_email
    ? `Email <a href="mailto:${escapeHTML(c.contact_email)}">${escapeHTML(c.contact_email)}</a>`
    : c.request_form_url
      ? `Use their <a href="${escapeHTML(c.request_form_url)}" target="_blank" rel="noopener">request form</a>`
      : `Find the contact in their <a href="${escapeHTML(c.privacy_url)}" target="_blank" rel="noopener">privacy policy</a>`;
  box.innerHTML = `<b>${escapeHTML(c.name)}</b> <span class="tag">${escapeHTML(c.category || "company")}</span>
    ${c.verified ? "" : '<span class="tag unverified">contact unverified</span>'}
    <div>${where}</div>${c.notes ? `<div class="hint">${escapeHTML(c.notes)}</div>` : ""}`;
  box.hidden = false;
}
$("#company-search").addEventListener("input", renderCompanyInfo);

// ---------- letter ----------
function typeOut(el, text) {
  el.classList.remove("placeholder");
  el.classList.add("typing");
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) { el.textContent = text; el.classList.remove("typing"); return; }
  let i = 0;
  const step = () => {
    i = Math.min(text.length, i + Math.ceil(text.length / 60));
    el.textContent = text.slice(0, i);
    if (i < text.length) requestAnimationFrame(step);
    else el.classList.remove("typing");
  };
  step();
}

$("#request-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const query = $("#company-search").value.trim();
  const company = findCompany(query) || { id: query.toLowerCase().replace(/\W+/g, "-"), name: query, contact_email: "" };
  const type = document.querySelector("input[name=type]:checked").value;
  const sentOn = todayISO();
  const text = renderLetter(state.templates[type], {
    company: company.name,
    fullName: $("#full-name").value,
    email: $("#email").value,
    identifiers: $("#identifiers").value.split("\n"),
    sentOn,
  });
  state.letter = { company, type, sentOn, text };
  typeOut($("#letter"), text);

  $("#copy-letter").disabled = false;
  $("#track-letter").disabled = false;
  const [subjectLine, ...body] = text.split("\n");
  const mail = $("#mail-letter");
  mail.href = `mailto:${company.contact_email || ""}?subject=${encodeURIComponent(subjectLine.replace(/^Subject:\s*/, ""))}&body=${encodeURIComponent(body.join("\n").trim())}`;
  mail.setAttribute("aria-disabled", "false");
});

$("#copy-letter").addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(state.letter.text); toast("Letter copied"); }
  catch { toast("Copy failed: select the text manually"); }
});

$("#track-letter").addEventListener("click", () => {
  const { company, type, sentOn } = state.letter;
  const list = loadRequests();
  list.push({ id: crypto.randomUUID(), companyId: company.id, companyName: company.name, type, sentOn, status: "sent" });
  saveRequests(list);
  updateCount();
  toast(`Tracking ${company.name}: reply due ${formatLong(responseDeadline(sentOn))}`);
  $("#track-letter").disabled = true;
});

// ---------- tracker ----------
function updateCount() {
  const open = loadRequests().filter((r) => OPEN.includes(r.status)).length;
  const pill = $("#open-count");
  pill.textContent = open;
  pill.hidden = open === 0;
}

function renderTracker() {
  const list = loadRequests();
  const ul = $("#tracker-list");
  $("#tracker-empty").hidden = list.length > 0;
  ul.innerHTML = "";
  list
    .map((r) => ({ ...r, deadline: responseDeadline(r.sentOn, r.status === "extended") }))
    .sort((a, b) => a.deadline.localeCompare(b.deadline))
    .forEach((r, i) => {
      const open = OPEN.includes(r.status);
      const total = daysRemaining(r.deadline, r.sentOn) || 1;
      const left = daysRemaining(r.deadline);
      const pct = open ? Math.min(100, Math.max(0, 100 * (1 - left / total))) : 100;
      const li = document.createElement("li");
      li.style.animationDelay = `${i * 40}ms`;
      if (open && left < 0) li.classList.add("overdue");
      else if (open && left <= 7) li.classList.add("soon");
      li.innerHTML = `
        <div>
          <div class="who">${escapeHTML(r.companyName)} <span class="hint">· ${r.type === "erasure" ? "erasure" : "access"}</span></div>
          <div class="meta">Sent ${formatLong(r.sentOn)} · due ${formatLong(r.deadline)} · <span class="label">${open ? statusLabel(r.deadline) : r.status}</span></div>
        </div>
        <div class="row-actions">
          <select aria-label="Status">${STATUSES.map((s) => `<option ${s === r.status ? "selected" : ""}>${s}</option>`).join("")}</select>
          <button class="del" title="Remove">✕</button>
        </div>
        <div class="bar"><span style="width:0"></span></div>`;
      li.querySelector("select").addEventListener("change", (e) => updateRequest(r.id, { status: e.target.value }));
      li.querySelector(".del").addEventListener("click", () => removeRequest(r.id));
      ul.appendChild(li);
      requestAnimationFrame(() => (li.querySelector(".bar span").style.width = `${pct}%`));
    });
  updateCount();
}

function updateRequest(id, patch) {
  saveRequests(loadRequests().map((r) => (r.id === id ? { ...r, ...patch } : r)));
  renderTracker();
}
function removeRequest(id) {
  saveRequests(loadRequests().filter((r) => r.id !== id));
  renderTracker();
}

$("#export").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify(loadRequests(), null, 2)], { type: "application/json" });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "erasure-requests.json" });
  a.click();
  URL.revokeObjectURL(a.href);
});
$("#import").addEventListener("change", async (e) => {
  try {
    const items = JSON.parse(await e.target.files[0].text());
    if (!Array.isArray(items)) throw new Error();
    const known = new Set(loadRequests().map((r) => r.id));
    saveRequests([...loadRequests(), ...items.filter((r) => r.id && r.sentOn && !known.has(r.id))]);
    renderTracker();
    toast("Imported");
  } catch { toast("That file isn't an erasure export"); }
  e.target.value = "";
});

// ---------- audit ----------
const ICON = { ok: "✅", warn: "⚠️", missing: "❌" };
const SAMPLE = "Thanks for getting in touch. We have received your request and your data will be deleted within 30 days. " +
  "Some information may remain in backups. We may retain certain data where we have legitimate interests. " +
  "To proceed, please send a copy of your passport.";

function runAudit() {
  const findings = auditReply($("#reply").value);
  const s = score(findings);
  $("#score").textContent = s;
  $("#score-ring").style.setProperty("--p", s);
  $("#findings").innerHTML = findings
    .map((f, i) => `<li class="${f.severity}" style="animation-delay:${i * 60}ms">${ICON[f.severity]} ${escapeHTML(f.message)}
      ${f.evidence ? `<blockquote>“${escapeHTML(f.evidence)}”</blockquote>` : ""}</li>`)
    .join("");
}
$("#run-audit").addEventListener("click", runAudit);
$("#sample-reply").addEventListener("click", () => { $("#reply").value = SAMPLE; runAudit(); });

// ---------- boot ----------
async function boot() {
  const [companies, erasure, access] = await Promise.all([
    fetch("registry.json").then((r) => r.json()),
    fetch("templates/erasure.txt").then((r) => r.text()),
    fetch("templates/access.txt").then((r) => r.text()),
  ]);
  state.companies = companies;
  state.templates = { erasure, access };
  $("#company-list").innerHTML = companies
    .flatMap((c) => [c.name, ...c.aliases.map((a) => a[0].toUpperCase() + a.slice(1))])
    .map((n) => `<option value="${escapeHTML(n)}">`)
    .join("");
  updateCount();
}
boot().catch(() => toast("Couldn't load the company registry"));
