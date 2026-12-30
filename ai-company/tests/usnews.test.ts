import assert from "node:assert/strict";
import test from "node:test";
import { runCreate } from "../src/agents.ts";
import { emptyRun } from "../src/loop.ts";
import { fetchLatestUsNews, parseNewsItems, pickLatestStory } from "../src/usnews.ts";
import { freshState } from "../src/store.ts";
import { runDay } from "../src/engine.ts";

const TODAY = `<?xml version="1.0"?><rss><channel>
<item><title>Older Senate vote</title><link>https://example.com/old</link><pubDate>Tue, 29 Dec 2026 12:00:00 GMT</pubDate><description>The Senate voted earlier.</description></item>
<item><title>Latest chip bill reaches the House</title><link>https://example.com/new</link><pubDate>Tue, 29 Dec 2026 20:00:00 GMT</pubDate><description>The House took up the chip bill.</description></item>
<item><title>Yesterday weather note</title><link>https://example.com/yday</link><pubDate>Mon, 28 Dec 2026 20:00:00 GMT</pubDate><description>Rain yesterday.</description></item>
</channel></rss>`;

test("latest same-day story wins and yesterday is dropped", () => {
  const items = parseNewsItems(TODAY, "NPR");
  const latest = pickLatestStory(items, "2026-12-29");
  assert.equal(latest?.title, "Latest chip bill reaches the House");
  assert.equal(items.some((item) => item.title.includes("Yesterday")), true);
});

test("news titles decode apostrophes from the feed", () => {
  const items = parseNewsItems(
    `<rss><channel><item><title>Putin admits an &apos;unintentional&apos; incident</title><link>https://example.com/a</link><pubDate>Tue, 29 Dec 2026 12:00:00 GMT</pubDate><description>The outlet said it was unintentional.</description></item></channel></rss>`,
    "NPR",
  );
  assert.equal(items[0].title, "Putin admits an 'unintentional' incident");
});

test("Create waits until today's latest source is in", () => {
  const run = emptyRun("american-data-daily", "2026-12-29");
  const blocked = runCreate("american-data-daily", run);
  assert.equal(blocked.report.verdict, "fail");
  const created = runCreate("american-data-daily", run, undefined, "", {
    day: "2026-12-29",
    ok: true,
    title: "Latest chip bill reaches the House",
    source: "NPR",
    url: "https://example.com/new",
    summary: "The House took up the chip bill.",
    publishedAt: "Tue, 29 Dec 2026 20:00:00 GMT",
    error: "",
    at: "2026-12-29T20:05:00.000Z",
  });
  assert.equal(created.report.verdict, "pass");
  assert.equal(created.artifact?.title, "Latest chip bill reaches the House");
  assert.match(created.artifact?.source ?? "", /NPR/);
  assert.match(created.artifact?.script ?? "", /House took up the chip bill/);
});

test("fetch keeps the newest story from the feeds", async () => {
  const story = await fetchLatestUsNews("2026-12-29", async () => TODAY);
  assert.equal(story.ok, true);
  assert.equal(story.title, "Latest chip bill reaches the House");
});

test("AMERICAN DATA DAILY does not post without today's source", () => {
  const state = runDay(freshState(false), "american-data-daily", "2026-12-29");
  assert.equal(state.runs["american-data-daily:2026-12-29"].step, "create");
  assert.equal(state.runs["american-data-daily:2026-12-29"].reports.create?.verdict, "fail");
});
