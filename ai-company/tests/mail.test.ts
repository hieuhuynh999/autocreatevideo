import assert from "node:assert/strict";
import test from "node:test";
import { runDay, runWeeklyAll } from "../src/engine.ts";
import { alreadyMailed, buildPostMail, buildWeeklyMail, MAIL_TO, replaceMail, sendMail } from "../src/mail.ts";
import { freshState } from "../src/store.ts";

test("mail recipient is the channel report address", () => {
  assert.equal(MAIL_TO, "huynhtronghieuiuh@gmail.com");
});

test("post mail is built only from a finished post run", () => {
  const start = freshState(false);
  start.dayNews = {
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
  const state = runDay(start, "american-data-daily", "2026-12-28");
  const run = state.runs["american-data-daily:2026-12-28"];
  const draft = buildPostMail("american-data-daily", run, false);
  assert.equal(run.step, "posted");
  assert.equal(draft.kind, "post");
  assert.equal(draft.key, "post:american-data-daily:2026-12-28");
  assert.match(draft.subject, /\[ĐĂNG\] AMERICAN DATA DAILY/);
  assert.match(draft.body, /không upload YouTube/);
  assert.doesNotMatch(draft.body, /Phòng Create/);
});

test("weekly mail covers all three channels", () => {
  const state = runWeeklyAll(freshState(false), "2026-12-28");
  const draft = buildWeeklyMail(state.weekly, "2026-12-28");
  assert.equal(draft.kind, "weekly");
  assert.match(draft.body, /AMERICAN DATA DAILY/);
  assert.match(draft.body, /Bé Vui English/);
  assert.match(draft.body, /Hiếu IoT/);
});

test("successful mail is not sent twice for the same key", () => {
  const state = freshState(false);
  state.mails = [
    {
      key: "post:american-data-daily:2026-12-28",
      kind: "post",
      channelId: "american-data-daily",
      to: MAIL_TO,
      subject: "[ĐĂNG] AMERICAN DATA DAILY · 2026-12-28",
      ok: true,
      detail: "Đã gửi mail",
      at: "2026-12-28T00:00:00.000Z",
    },
  ];
  assert.equal(alreadyMailed(state, "post:american-data-daily:2026-12-28"), true);
  assert.equal(alreadyMailed(state, "weekly:2026-12-28"), false);
});

test("retry replaces the previous mail record for the same key", () => {
  const state = freshState(false);
  replaceMail(state, {
    key: "weekly:2026-12-28",
    kind: "weekly",
    channelId: "all",
    to: MAIL_TO,
    subject: "[TUẦN] Review Weekly · 3 kênh · 2026-12-28",
    ok: false,
    detail: "Chưa gửi mail: Worker chưa có MAIL_APP_PASSWORD.",
    at: "2026-12-28T00:00:00.000Z",
  });
  replaceMail(state, {
    key: "weekly:2026-12-28",
    kind: "weekly",
    channelId: "all",
    to: MAIL_TO,
    subject: "[TUẦN] Review Weekly · 3 kênh · 2026-12-28",
    ok: true,
    detail: "Đã gửi mail",
    at: "2026-12-28T00:01:00.000Z",
  });
  assert.equal(state.mails.length, 1);
  assert.equal(state.mails[0]?.ok, true);
});

test("missing app password skips sending", async () => {
  const draft = buildWeeklyMail({}, "2026-12-28");
  const result = await sendMail({}, draft);
  assert.equal(result.ok, false);
  assert.match(result.detail, /MAIL_APP_PASSWORD/);
  assert.equal(result.to, MAIL_TO);
});
