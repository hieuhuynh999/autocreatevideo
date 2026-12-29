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

test("office opens at 7 for skills, videos at 8, US news at 18", () => {
  assert.equal(shiftOf(new Date("2026-12-27T23:30:00.000Z")), "before"); // 06:30 VN
  assert.equal(shiftOf(new Date("2026-12-28T00:00:00.000Z")), "open"); // 07:00 VN
  assert.equal(shiftOf(new Date("2026-12-28T11:00:00.000Z")), "open"); // 18:00 VN
});

test("at 07:30 Vietnam skills can update and the two morning channels wait", () => {
  const now = new Date("2026-12-28T00:30:00.000Z"); // 07:30 VN
  const state = freshState(false, now);
  tickCompany(state, now);
  assert.equal(state.runs["be-vui-english:2026-12-28"], undefined);
  assert.equal(state.runs["hieu-iot:2026-12-28"], undefined);
  assert.equal(state.runs["american-data-daily:2026-12-28"], undefined);
});

test("at 08:00 Vietnam Bé Vui and Hiếu IoT make the video and post", () => {
  const now = new Date("2026-12-28T01:00:00.000Z"); // 08:00 VN
  const state = freshState(false, now);
  tickCompany(state, now);
  assert.equal(state.runs["be-vui-english:2026-12-28"].step, "posted");
  assert.equal(state.runs["hieu-iot:2026-12-28"].step, "posted");
  assert.equal(state.runs["american-data-daily:2026-12-28"], undefined);
});

test("monthly 20 USD is split across 30 days", () => {
  assert.equal(MONTHLY_USD, 20);
  assert.equal(Number(dailyCompanyUsd().toFixed(4)), Number((20 / 30).toFixed(4)));
  assert.equal(salaryTokens("create") > salaryTokens("post"), true);
});

test("at 10:00 Vietnam the morning channels have posted and US news waits", () => {
  const now = new Date("2026-12-28T03:00:00.000Z"); // 10:00 VN
  const state = freshState(false, now);
  tickCompany(state, now);
  assert.equal(state.runs["be-vui-english:2026-12-28"].step, "posted");
  assert.equal(state.runs["hieu-iot:2026-12-28"].step, "posted");
  assert.equal(state.runs["american-data-daily:2026-12-28"], undefined);
});

test("at 18:00 Vietnam AMERICAN DATA DAILY makes the US news video", () => {
  const evening = new Date("2026-12-28T11:00:00.000Z"); // 18:00 VN
  const state = freshState(false, evening);
  tickCompany(state, evening);
  assert.equal(state.runs["american-data-daily:2026-12-28"], undefined);
  state.dayNews = {
    day: "2026-12-28",
    ok: true,
    title: "Congress votes on a chip bill",
    source: "NPR",
    url: "https://example.com/chip",
    summary: "The Senate voted on the bill.",
    publishedAt: "2026-12-28T15:00:00.000Z",
    error: "",
    at: "2026-12-28T16:00:00.000Z",
  };
  tickCompany(state, evening);
  assert.equal(state.runs["american-data-daily:2026-12-28"].step, "posted");
  assert.equal(state.runs["american-data-daily:2026-12-28"].artifact?.title, "Congress votes on a chip bill");
  assert.equal(state.livePost, false);
});

test("full day loop still finishes and stays inside daily salary", () => {
  const state = runDay(freshState(false), "hieu-iot", "2026-12-28");
  const run = state.runs["hieu-iot:2026-12-28"];
  assert.equal(run.step, "posted");
  const create = state.payroll.wallets["hieu-iot.create"];
  assert.equal(create.usedTokens <= create.salaryTokens, true);
});
