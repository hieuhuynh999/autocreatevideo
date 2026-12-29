import assert from "node:assert/strict";
import test from "node:test";
import { runIndependent } from "../src/mind.ts";
import { freshState } from "../src/store.ts";
import { runDay } from "../src/engine.ts";
import { tickCompany } from "../src/office.ts";

test("create alone does not start review", () => {
  const state = runIndependent(freshState(false), "hieu-iot.create", "2026-12-29");
  const run = state.runs["hieu-iot:2026-12-29"];
  assert.equal(run.step, "review");
  assert.equal(run.reports.review, undefined);
  assert.equal(state.minds["hieu-iot.create"].independent, true);
  assert.equal(state.minds["hieu-iot.review"].memory.runs, 0);
  assert.equal(state.lastIndependent?.othersUnchanged, true);
  assert.equal(state.runs["american-data-daily:2026-12-29"], undefined);
});

test("review alone refuses missing work and does not call create", () => {
  const state = runIndependent(freshState(false), "be-vui-english.review", "2026-12-29");
  const run = state.runs["be-vui-english:2026-12-29"];
  assert.equal(run.reports.review?.verdict, "fail");
  assert.equal(run.reports.create, undefined);
  assert.equal(state.minds["be-vui-english.create"].memory.runs, 0);
  assert.match(state.minds["be-vui-english.review"].trace.map((step) => step.detail).join(" "), /không tự gọi Create/);
});

test("post alone refuses and does not upload", () => {
  const state = runIndependent(freshState(false), "american-data-daily.post", "2026-12-29");
  assert.equal(state.runs["american-data-daily:2026-12-29"].reports.post?.verdict, "fail");
  assert.equal(state.livePost, false);
  assert.match(state.runs["american-data-daily:2026-12-29"].reports.post?.summary ?? "", /từ chối/);
});

test("office tick leaves a solo channel alone", () => {
  const start = runIndependent(freshState(false), "hieu-iot.create", "2026-12-29");
  const open = new Date("2026-12-29T04:00:00Z");
  tickCompany(start, open);
  assert.equal(start.runs["hieu-iot:2026-12-29"].reports.review, undefined);
  assert.equal(start.soloHold["hieu-iot"], true);
});

test("daily loop still finishes after agents gained their own mind", () => {
  const state = runDay(freshState(false), "american-data-daily", "2026-12-29");
  assert.equal(state.runs["american-data-daily:2026-12-29"].step, "posted");
  assert.equal(state.minds["american-data-daily.create"].trace.some((step) => step.step === "self_check"), true);
  assert.equal(state.minds["american-data-daily.post"].selfCheck.uploaded, false);
});
