import assert from "node:assert/strict";
import test from "node:test";
import { freshState } from "../src/store.ts";
import { runDay, runWeeklyAll } from "../src/engine.ts";
import type { CompanyState } from "../src/types.ts";

function withTodayNews(state: CompanyState, day: string): CompanyState {
  state.dayNews = {
    day,
    ok: true,
    title: "Congress votes on a chip bill",
    source: "NPR",
    url: "https://example.com/chip",
    summary: "The Senate voted on the bill.",
    publishedAt: `${day}T15:00:00.000Z`,
    error: "",
    at: `${day}T16:00:00.000Z`,
  };
  return state;
}

test("happy path reaches posted for one channel", () => {
  const state = runDay(withTodayNews(freshState(false), "2026-12-28"), "american-data-daily", "2026-12-28");
  const run = state.runs["american-data-daily:2026-12-28"];
  assert.equal(run.step, "posted");
  assert.equal(run.reports.review?.verdict, "pass");
  assert.equal(run.reports.compare?.verdict, "pass");
  assert.equal(run.reports.post?.verdict, "pass");
});

test("review fail retries create and can still finish", () => {
  const start = withTodayNews(freshState(false), "2026-12-28");
  start.forceFail["american-data-daily"] = "review";
  const state = runDay(start, "american-data-daily", "2026-12-28");
  const run = state.runs["american-data-daily:2026-12-28"];
  assert.equal(run.attempts >= 2, true);
  assert.equal(run.step, "posted");
});

test("compare fail returns through review and create, then posts", () => {
  const start = freshState(false);
  start.forceFail["be-vui-english"] = "compare";
  const state = runDay(start, "be-vui-english", "2026-12-28");
  const run = state.runs["be-vui-english:2026-12-28"];
  assert.equal(run.attempts >= 2, true);
  assert.equal(run.step, "posted");
});

test("pause blocks the loop", () => {
  const start = freshState(false);
  start.paused = true;
  const state = runDay(start, "hieu-iot", "2026-12-28");
  assert.equal(state.runs["hieu-iot:2026-12-28"], undefined);
  assert.equal(state.events[0]?.step, "paused");
});

test("weekly writes a brief for all three channels", () => {
  const state = runWeeklyAll(freshState(false), "2026-12-28");
  assert.equal(Object.keys(state.weekly).length, 3);
});
