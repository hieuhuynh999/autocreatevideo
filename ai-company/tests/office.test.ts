import assert from "node:assert/strict";
import test from "node:test";
import { shiftOf, tickCompany, vnParts } from "../src/office.ts";
import { dailyCompanyUsd, MONTHLY_USD, salaryTokens } from "../src/payroll.ts";
import { freshState } from "../src/store.ts";
import { runDay } from "../src/engine.ts";

test("company works every day, including Sunday", () => {
  const sundayMorning = new Date("2026-12-27T02:00:00.000Z"); // 09:00 Vietnam
  assert.equal(vnParts(sundayMorning).weekday.toLowerCase().includes("chủ nhật") || vnParts(sundayMorning).hour === 9, true);
  assert.equal(shiftOf(sundayMorning), "open");
});

test("shift opens at 8 and closes at 17 Vietnam time", () => {
  assert.equal(shiftOf(new Date("2026-12-28T00:30:00.000Z")), "before"); // 07:30 VN
  assert.equal(shiftOf(new Date("2026-12-28T01:00:00.000Z")), "open"); // 08:00 VN
  assert.equal(shiftOf(new Date("2026-12-28T09:59:00.000Z")), "open"); // 16:59 VN
  assert.equal(shiftOf(new Date("2026-12-28T10:00:00.000Z")), "closed"); // 17:00 VN
});

test("monthly 20 USD is split across 30 days", () => {
  assert.equal(MONTHLY_USD, 20);
  assert.equal(Number(dailyCompanyUsd().toFixed(4)), Number((20 / 30).toFixed(4)));
  assert.equal(salaryTokens("create") > salaryTokens("post"), true);
});

test("tick during shift advances one room, not the whole loop", () => {
  const now = new Date("2026-12-28T03:00:00.000Z"); // 10:00 VN
  const state = freshState(false, now);
  tickCompany(state, now);
  const run = state.runs["american-data-daily:2026-12-28"];
  assert.equal(run.step, "review");
  assert.equal(state.payroll.wallets["american-data-daily.create"].usedTokens > 0, true);
});

test("after 17:00 robots rest and do not spend tokens", () => {
  const evening = new Date("2026-12-28T11:00:00.000Z"); // 18:00 VN
  const state = freshState(false, evening);
  tickCompany(state, evening);
  assert.equal(state.office.shift, "closed");
  assert.equal(state.runs["american-data-daily:2026-12-28"], undefined);
  assert.equal(state.payroll.wallets["american-data-daily.create"].usedTokens, 0);
});

test("full day loop still finishes and stays inside daily salary", () => {
  const state = runDay(freshState(false), "hieu-iot", "2026-12-28");
  const run = state.runs["hieu-iot:2026-12-28"];
  assert.equal(run.step, "posted");
  const create = state.payroll.wallets["hieu-iot.create"];
  assert.equal(create.usedTokens <= create.salaryTokens, true);
});
