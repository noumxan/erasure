// Run with: node --test "web/*.test.mjs"
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { addMonths, auditReply, parseDate, renderLetter, responseDeadline, score, statusLabel, toISO } from "./core.js";

const cases = JSON.parse(readFileSync(new URL("../tests/fixtures/audit_cases.json", import.meta.url)));

test("audit matches the shared fixtures (same as the Python engine)", () => {
  for (const c of cases) {
    const findings = auditReply(c.reply);
    const got = Object.fromEntries(findings.map((f) => [f.rule, f.severity]));
    for (const [rule, severity] of Object.entries(c.expected)) assert.equal(got[rule], severity, `${c.name}: ${rule}`);
    assert.equal(score(findings), c.score, c.name);
  }
});

test("addMonths clamps to month end", () => {
  assert.equal(toISO(addMonths(parseDate("2026-01-31"), 1)), "2026-02-28");
  assert.equal(toISO(addMonths(parseDate("2028-01-31"), 1)), "2028-02-29");
  assert.equal(toISO(addMonths(parseDate("2026-11-30"), 3)), "2027-02-28");
});

test("deadlines match the Python implementation", () => {
  assert.equal(responseDeadline("2026-12-08"), "2027-01-08");
  assert.equal(responseDeadline("2027-01-07"), "2027-02-08"); // Sunday -> Monday
  assert.equal(responseDeadline("2026-12-08", true), "2027-03-08");
});

test("status labels", () => {
  assert.equal(statusLabel("2026-12-18", "2026-12-08"), "10 days left");
  assert.equal(statusLabel("2026-12-09", "2026-12-08"), "due soon (1 day)");
  assert.equal(statusLabel("2026-12-05", "2026-12-08"), "OVERDUE by 3 days");
});

test("letters render every placeholder", () => {
  const template = readFileSync(new URL("../templates/erasure.txt", import.meta.url), "utf8");
  const text = renderLetter(template, { company: "Spotify", fullName: "Ada", email: "ada@example.com", identifiers: ["Username: ada"], sentOn: "2026-12-08" });
  assert.match(text, /Article 17/);
  assert.match(text, /08 January 2027/);
  assert.doesNotMatch(text, /\{\w+\}/);
});
