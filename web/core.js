// Pure logic shared by the web app and its tests (no DOM access here).
// Mirrors erasure/deadlines.py and erasure/audit.py so the CLI and app agree.

// ---------- deadlines ----------

/** Parse "YYYY-MM-DD" as a UTC date. */
export function parseDate(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d));
}

export function toISO(date) {
  return date.toISOString().slice(0, 10);
}

export function todayISO() {
  const now = new Date();
  return toISO(new Date(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())));
}

export function addMonths(date, months) {
  const monthIndex = date.getUTCMonth() + months;
  const year = date.getUTCFullYear() + Math.floor(monthIndex / 12);
  const month = ((monthIndex % 12) + 12) % 12;
  const lastDay = new Date(Date.UTC(year, month + 1, 0)).getUTCDate();
  return new Date(Date.UTC(year, month, Math.min(date.getUTCDate(), lastDay)));
}

export function nextWorkingDay(date) {
  const d = new Date(date);
  while (d.getUTCDay() === 0 || d.getUTCDay() === 6) d.setUTCDate(d.getUTCDate() + 1);
  return d;
}

export function responseDeadline(receivedISO, extended = false) {
  return toISO(nextWorkingDay(addMonths(parseDate(receivedISO), extended ? 3 : 1)));
}

export function daysRemaining(deadlineISO, today = todayISO()) {
  return Math.round((parseDate(deadlineISO) - parseDate(today)) / 86400000);
}

export function statusLabel(deadlineISO, today = todayISO()) {
  const r = daysRemaining(deadlineISO, today);
  if (r < 0) return `OVERDUE by ${-r} day${r === -1 ? "" : "s"}`;
  if (r === 0) return "due today";
  if (r <= 7) return `due soon (${r} day${r === 1 ? "" : "s"})`;
  return `${r} days left`;
}

export function formatLong(iso) {
  return parseDate(iso).toLocaleDateString("en-GB", { day: "2-digit", month: "long", year: "numeric", timeZone: "UTC" });
}

// ---------- letters ----------

export function renderLetter(template, { company, fullName, email, identifiers = [], sentOn = todayISO() }) {
  if (!fullName?.trim() || !email?.trim()) throw new Error("Name and email are required");
  const extras = identifiers.filter((i) => i.trim()).map((i) => `- ${i.trim()}\n`).join("");
  const values = {
    company,
    full_name: fullName.trim(),
    email: email.trim(),
    extra_identifiers: extras,
    deadline: formatLong(responseDeadline(sentOn)),
    date: formatLong(sentOn),
  };
  return template.replace(/\{(\w+)\}/g, (m, key) => (key in values ? values[key] : m));
}

// ---------- audit ----------

const R = (patterns) => patterns.map((p) => new RegExp(p, "i"));

const RULES = {
  confirms: R([
    String.raw`\b(have|has been|have been|was|were)\s+(permanently\s+)?(deleted|erased|removed)\b`,
    String.raw`\bdeletion (is|has been) (complete|completed)\b`,
    String.raw`\bwe (deleted|erased|removed)\b`,
  ]),
  future: R([
    String.raw`\bwill (be )?(delete|deleted|erase|erased|remove|removed)\b`,
    String.raw`\bscheduled for (deletion|erasure)\b`,
    String.raw`\bwithin \d+ (days|weeks|months)\b`,
  ]),
  backups: R([String.raw`\bbackups?\b`, String.raw`\barchiv(e|ed|es)\b`]),
  backupTimeframe: R([String.raw`\bbackups?\b[^.]*\b(\d+|thirty|sixty|ninety)\s+(days|weeks|months)\b`]),
  retention: R([
    String.raw`\bretain(ed|ing)?\b`,
    String.raw`\bkeep(ing)?\b[^.]*\b(record|data|information)\b`,
    String.raw`\blegal (obligation|requirement)s?\b`,
    String.raw`\blegitimate interests?\b`,
  ]),
  retentionBasis: R([
    String.raw`\blegal obligation\b`,
    String.raw`\b(hmrc|tax|anti-money laundering|aml|accounting)\b`,
    String.raw`\bestablish(ment)?, exercise or defen[cs]e of legal claims\b`,
    String.raw`\barticle 17\(3\)`,
  ]),
  retentionPeriod: R([String.raw`\b(for|up to|until)\s+(\d+|six|seven|three|two|one)\s+(years?|months?)\b`]),
  anonymised: R([String.raw`\banonymi[sz](ed|e|ation)\b`, String.raw`\bpseudonymi[sz](ed|e|ation)\b`, String.raw`\baggregated?\b`]),
  thirdParties: R([
    String.raw`\bthird[- ]part(y|ies)\b`,
    String.raw`\bprocessors?\b`,
    String.raw`\bpartners?\b`,
    String.raw`\b(notified|informed) (our|the|any)\b`,
    String.raw`\barticle 19\b`,
  ]),
  excessiveId: R([String.raw`\b(passport|driving licen[cs]e|utility bill|photo id|proof of address)\b`, String.raw`\bselfie\b`]),
  refusal: R([
    String.raw`\bunable to (comply|delete|erase|process)\b`,
    String.raw`\b(manifestly )?unfounded\b`,
    String.raw`\bexcessive\b`,
    String.raw`\bwe (cannot|can't|will not|won't) (delete|erase|remove)\b`,
  ]),
  ico: R([String.raw`\bico\b`, String.raw`\binformation commissioner\b`, String.raw`\bsupervisory authority\b`, String.raw`\bcomplain\b`]),
};

function search(patterns, text) {
  for (const re of patterns) {
    const m = re.exec(text);
    if (m) {
      const start = text.lastIndexOf(".", m.index - 1) + 1;
      let end = text.indexOf(".", m.index + m[0].length);
      end = end === -1 ? text.length : end + 1;
      return text.slice(start, end).split(/\s+/).filter(Boolean).join(" ");
    }
  }
  return "";
}

const ORDER = { missing: 0, warn: 1, ok: 2 };

export function auditReply(text) {
  const f = [];
  const add = (rule, severity, message, evidence = "") => f.push({ rule, severity, message, evidence });

  const confirmed = search(RULES.confirms, text);
  const future = search(RULES.future, text);
  if (confirmed) add("deletion_confirmed", "ok", "Reply confirms deletion has happened.", confirmed);
  else if (future) add("deletion_confirmed", "warn", "Reply only promises future deletion. Ask them to confirm in writing once it is done.", future);
  else add("deletion_confirmed", "missing", "Reply does not clearly confirm that your data was deleted.");

  const backups = search(RULES.backups, text);
  if (backups && !search(RULES.backupTimeframe, text))
    add("backups", "warn", "Backups are mentioned without a timeframe. Ask when data will be purged from backups.", backups);
  else if (backups) add("backups", "ok", "Reply gives a timeframe for backups.", backups);
  else add("backups", "missing", "Reply says nothing about backups. Ask whether copies remain and when they expire.");

  const retention = search(RULES.retention, text);
  if (retention) {
    const basis = search(RULES.retentionBasis, text);
    const period = search(RULES.retentionPeriod, text);
    if (basis && period) add("retention", "ok", "Retained data comes with a legal basis and a period.", basis);
    else {
      const gaps = [!basis && "legal basis", !period && "retention period"].filter(Boolean);
      add("retention", "warn", `Some data is being kept, but the reply is missing the ${gaps.join(" and ")}.`, retention);
    }
  }

  const anonymised = search(RULES.anonymised, text);
  if (anonymised)
    add("anonymisation", "warn", "Reply relies on anonymised or aggregated data. Pseudonymised data is still personal data; ask how re-identification is prevented.", anonymised);

  const third = search(RULES.thirdParties, text);
  if (third) add("third_parties", "ok", "Reply addresses third parties or processors.", third);
  else add("third_parties", "missing", "No mention of third parties or processors. Under Article 19 they should be told about your request.");

  const id = search(RULES.excessiveId, text);
  if (id)
    add("identity_check", "warn", "Company asks for identity documents. They should only ask for what is reasonable and proportionate; the email linked to your account is often enough.", id);

  const refusal = search(RULES.refusal, text);
  if (refusal) {
    if (search(RULES.ico, text)) add("refusal", "warn", "Request partly or fully refused; reply mentions your right to complain.", refusal);
    else add("refusal", "missing", "Request refused without telling you about your right to complain to the ICO (Article 12(4)).", refusal);
  }

  return f.sort((a, b) => ORDER[a.severity] - ORDER[b.severity]);
}

export function score(findings) {
  if (!findings.length) return 0;
  const pts = { ok: 2, warn: 1, missing: 0 };
  return Math.round((100 * findings.reduce((s, x) => s + pts[x.severity], 0)) / (2 * findings.length));
}
