import { decodeXml, defaultFetchText, type FetchText } from "./research.ts";
import type { CompanyState, DayStory } from "./types.ts";

export const US_NEWS_FEEDS: { outlet: string; url: string }[] = [
  { outlet: "NPR", url: "https://feeds.npr.org/1001/rss.xml" },
  { outlet: "NPR Politics", url: "https://feeds.npr.org/1014/rss.xml" },
  { outlet: "NPR World", url: "https://feeds.npr.org/1004/rss.xml" },
  { outlet: "NPR Business", url: "https://feeds.npr.org/1006/rss.xml" },
  { outlet: "New York Times", url: "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml" },
  { outlet: "New York Times Politics", url: "https://rss.nytimes.com/services/xml/rss/nyt/Politics.xml" },
  { outlet: "New York Times World", url: "https://rss.nytimes.com/services/xml/rss/nyt/World.xml" },
  { outlet: "New York Times U.S.", url: "https://rss.nytimes.com/services/xml/rss/nyt/US.xml" },
  { outlet: "New York Times Business", url: "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml" },
  { outlet: "PBS NewsHour", url: "https://www.pbs.org/newshour/feeds/rss/headlines" },
];

export interface NewsItem {
  title: string;
  source: string;
  url: string;
  summary: string;
  publishedAt: string;
}

function nyDay(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/New_York",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(date);
}

function plain(text: string): string {
  return decodeXml(text.replace(/<[^>]+>/g, " ")).replace(/\s+/g, " ").trim();
}

export function parseNewsItems(xml: string, source: string): NewsItem[] {
  const blocks = xml.split(/<item[\s>]|<entry[\s>]/i).slice(1);
  const items: NewsItem[] = [];
  for (const block of blocks) {
    const title = plain((block.match(/<title[^>]*>([\s\S]*?)<\/title>/i) ?? [])[1] ?? "");
    const url =
      decodeXml((block.match(/<link[^>]*href="([^"]+)"/i) ?? [])[1] ?? "") ||
      plain((block.match(/<link[^>]*>([\s\S]*?)<\/link>/i) ?? [])[1] ?? "");
    const publishedAt =
      plain((block.match(/<pubDate[^>]*>([\s\S]*?)<\/pubDate>/i) ?? [])[1] ?? "") ||
      plain((block.match(/<published[^>]*>([\s\S]*?)<\/published>/i) ?? [])[1] ?? "") ||
      plain((block.match(/<updated[^>]*>([\s\S]*?)<\/updated>/i) ?? [])[1] ?? "");
    const summary = plain(
      (block.match(/<description[^>]*>([\s\S]*?)<\/description>/i) ?? [])[1] ??
        (block.match(/<summary[^>]*>([\s\S]*?)<\/summary>/i) ?? [])[1] ??
        "",
    ).slice(0, 280);
    if (!title || !publishedAt) continue;
    items.push({ title, source, url, summary, publishedAt });
  }
  return items;
}

export function pickLatestStory(items: NewsItem[], day: string): NewsItem | null {
  const sameDay = items.filter((item) => nyDay(item.publishedAt) === day);
  sameDay.sort((left, right) => Date.parse(right.publishedAt) - Date.parse(left.publishedAt));
  return sameDay[0] ?? null;
}

async function readFeed(fetchText: FetchText, url: string): Promise<{ ok: true; text: string } | { ok: false; error: string }> {
  try {
    return { ok: true, text: await fetchText(url) };
  } catch (error) {
    return { ok: false, error: error instanceof Error ? error.message : "fetch failed" };
  }
}

export async function fetchLatestUsNews(day: string, fetchText: FetchText = defaultFetchText): Promise<DayStory> {
  const items: NewsItem[] = [];
  const errors: string[] = [];
  const pages = await Promise.all(US_NEWS_FEEDS.map(async (feed) => ({ feed, page: await readFeed(fetchText, feed.url) })));
  for (const { feed, page } of pages) {
    if (!page.ok) {
      errors.push(`${feed.outlet}: ${page.error}`);
      continue;
    }
    items.push(...parseNewsItems(page.text, feed.outlet));
  }
  const latest = pickLatestStory(items, day);
  if (!latest) {
    return {
      day,
      ok: false,
      title: "",
      source: "",
      url: "",
      summary: "",
      publishedAt: "",
      error: errors.length ? `Chưa lấy được tin mới nhất hôm nay. ${errors.slice(0, 3).join(" · ")}` : "Chưa có tin mới nhất trong ngày từ NPR, New York Times hoặc PBS NewsHour.",
      at: new Date().toISOString(),
    };
  }
  return {
    day,
    ok: true,
    title: latest.title,
    source: latest.source,
    url: latest.url,
    summary: latest.summary,
    publishedAt: latest.publishedAt,
    error: "",
    at: new Date().toISOString(),
  };
}

export async function prepareUsNews(
  state: CompanyState,
  day: string,
  fetchText: FetchText = defaultFetchText,
  force = false,
): Promise<CompanyState> {
  const current = state.dayNews;
  const fresh = current?.day === day && current.ok && Date.now() - Date.parse(current.at) < 10 * 60 * 1000;
  if (!force && fresh) return state;
  state.dayNews = await fetchLatestUsNews(day, fetchText);
  state.events = [
    {
      at: new Date().toISOString(),
      channelId: "american-data-daily",
      step: "idle",
      message: state.dayNews.ok
        ? `AMERICAN DATA DAILY lấy tin mới nhất hôm nay: ${state.dayNews.source}: ${state.dayNews.title}`
        : state.dayNews.error,
    },
    ...state.events,
  ].slice(0, 80);
  return state;
}

export function usNewsReady(state: CompanyState, day: string): boolean {
  return Boolean(state.dayNews?.ok && state.dayNews.day === day && state.dayNews.title.trim());
}
