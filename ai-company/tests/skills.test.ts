import assert from "node:assert/strict";
import test from "node:test";
import { standingOf } from "../src/goals.ts";
import { parseRssItems, parseSubscriberCount, parseYoutubeViews, updateSkillsIfNeeded } from "../src/research.ts";
import { applyChannelResearch, genreItems, raiseSkill, seedSkillBooks, skillsWentBackward } from "../src/skills.ts";
import { freshState } from "../src/store.ts";

const NEWS = `<?xml version="1.0"?><rss><channel>
<title>Google News</title>
<item><title>US news today: Congress vote</title><link>https://example.com/a</link></item>
<item><title>Best kids English learning shorts</title><link>https://example.com/b</link></item>
<item><title>ESP32 Arduino IoT lesson</title><link>https://example.com/c</link></item>
</channel></rss>`;

const FEED = `<?xml version="1.0"?><feed>
<entry><title>Brooks headline</title><media:title>Brooks headline</media:title><media:statistics views="19"/></entry>
<entry><title>Chip bill</title><media:title>Chip bill</media:title><media:statistics views="85"/></entry>
</feed>`;

test("rss parser keeps titles and skips the feed name", () => {
  const items = parseRssItems(NEWS, "Google News");
  assert.equal(items.length, 3);
  assert.equal(items[0].title.includes("Congress"), true);
});

test("youtube feed parser reads public views", () => {
  const parsed = parseYoutubeViews(FEED);
  assert.deepEqual(parsed.views, [19, 85]);
});

test("subscriber parser reads public channel text", () => {
  assert.equal(parseSubscriberCount("14 subscribers"), 14);
});

test("skill level never goes backward", () => {
  const skill = seedSkillBooks()["american-data-daily.create"].skills[0];
  const raised = raiseSkill(skill, 2, "new hook", "Google News", "2026-12-28");
  const held = raiseSkill(raised, 0, "", "", "2026-12-29");
  const blockedDrop = raiseSkill(held, -5, "weak", "none", "2026-12-30");
  assert.equal(raised.level, 12);
  assert.equal(held.level, 12);
  assert.equal(blockedDrop.level, 12);
  assert.equal(blockedDrop.peak, 12);
});

test("failed web update keeps yesterday skill", () => {
  const state = freshState(false);
  const book = state.skills["hieu-iot.review"];
  book.skills[0].level = 18;
  book.skills[0].peak = 18;
  book.level = 18;
  book.peak = 18;
  applyChannelResearch(
    state,
    "hieu-iot",
    { channelId: "hieu-iot", day: "2026-12-28", ok: false, query: "ESP32", items: [], error: "offline", at: "" },
    "2026-12-28",
  );
  assert.equal(state.skills["hieu-iot.review"].level, 18);
  assert.equal(skillsWentBackward(state), false);
});

test("daily research raises every agent and does not drop on a weaker day", async () => {
  const state = freshState(false);
  const fetchText = async (url: string) => (url.includes("youtube.com/feeds") ? FEED : NEWS);
  await updateSkillsIfNeeded(state, "2026-12-28", fetchText, true);
  const first = state.skills["be-vui-english.create"].level;
  assert.equal(first > 10, true);
  assert.equal(Object.values(state.skills).every((book) => book.lastUpdateDay === "2026-12-28"), true);
  assert.equal(state.morningTasks["american-data-daily.create"].query.includes("hook script"), true);
  assert.equal(state.morningTasks["hieu-iot.review"].query.includes("quality source check"), true);
  assert.equal(state.morningTasks["be-vui-english.post"].status, "done");
  await updateSkillsIfNeeded(state, "2026-12-29", async () => {
    throw new Error("offline");
  }, true);
  assert.equal(state.skills["be-vui-english.create"].level, first);
  assert.equal(skillsWentBackward(state), false);
});

test("genre filter keeps kids English items and drops off-topic school policy", () => {
  const kept = genreItems("be-vui-english", [
    { title: "What do Americans think about language learning in U.S. schools?", source: "Google News", url: "" },
    { title: "ABC Phonics Song | Learn Letter Sounds A–Z | Kids", source: "Google News", url: "" },
    { title: "Apple | Quả táo | Bé Vui English", source: "YouTube · Bé Vui English", url: "" },
    { title: "Nepali Children’s Song Crosses 1 Billion Views on YouTube", source: "Google News", url: "" },
  ]);
  assert.equal(kept.some((item) => item.title.includes("Phonics")), true);
  assert.equal(kept.some((item) => item.title.includes("Bé Vui")), true);
  assert.equal(kept.some((item) => item.title.includes("Americans think")), false);
  assert.equal(kept.some((item) => item.title.includes("Nepali")), false);
});

test("missed daily skill update puts the company at risk", () => {
  const state = freshState(false);
  state.skillDay = "2026-12-26";
  const standing = standingOf(state, "2026-12-28");
  assert.equal(standing.status, "risk");
});
