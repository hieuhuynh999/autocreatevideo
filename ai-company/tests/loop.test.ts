import assert from "node:assert/strict";
import test from "node:test";
import { runCompare, runCreate, runPost, runReview, runWeekly } from "../src/agents.ts";
import { applyReport, canPost, emptyRun, nextStep } from "../src/loop.ts";

test("review fail returns to create", () => {
  assert.equal(nextStep("review", "fail"), "create");
});

test("compare fail returns to review", () => {
  assert.equal(nextStep("compare", "fail"), "review");
});

test("post stays closed until review and compare pass the same artifact", () => {
  let run = emptyRun("american-data-daily", "2026-12-28");
  const created = runCreate("american-data-daily", run);
  run = applyReport(run, created.report, created.artifact);
  assert.equal(canPost(run), false);
  const review = runReview("american-data-daily", run.artifact, false);
  run = applyReport(run, review);
  assert.equal(canPost(run), false);
  const compare = runCompare("american-data-daily", run.artifact, run.reports.review, false);
  run = applyReport(run, compare);
  assert.equal(canPost(run), true);
});

test("forced review fail sends the loop back to create", () => {
  let run = emptyRun("be-vui-english", "2026-12-28");
  const created = runCreate("be-vui-english", run);
  run = applyReport(run, created.report, created.artifact);
  const review = runReview("be-vui-english", run.artifact, true);
  run = applyReport(run, review);
  assert.equal(review.verdict, "fail");
  assert.equal(run.step, "create");
});

test("forced compare fail sends the loop back to review", () => {
  let run = emptyRun("hieu-iot", "2026-12-28");
  const created = runCreate("hieu-iot", run);
  run = applyReport(run, created.report, created.artifact);
  run = applyReport(run, runReview("hieu-iot", run.artifact, false));
  const compare = runCompare("hieu-iot", run.artifact, run.reports.review, true);
  run = applyReport(run, compare);
  assert.equal(compare.verdict, "fail");
  assert.equal(run.step, "review");
  assert.equal(canPost(run), false);
});

test("post refuses live youtube on the preview build", () => {
  let run = emptyRun("american-data-daily", "2026-12-28");
  const created = runCreate("american-data-daily", run);
  run = applyReport(run, created.report, created.artifact);
  run = applyReport(run, runReview("american-data-daily", run.artifact, false));
  run = applyReport(run, runCompare("american-data-daily", run.artifact, run.reports.review, false));
  const posted = runPost("american-data-daily", run, true);
  assert.equal(posted.verdict, "fail");
});

test("weekly brief uses the channel day runs", () => {
  const brief = runWeekly("american-data-daily", [emptyRun("american-data-daily", "2026-12-28")]);
  assert.equal(brief.channelId, "american-data-daily");
  assert.equal(brief.nextDirection.length > 0, true);
});
