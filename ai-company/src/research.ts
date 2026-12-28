import { CHANNELS, channelById } from "./catalog.ts";
import { refillIfNewDay, TOKENS_PER_USD, walletOf } from "./payroll.ts";
import {
  allSkillsUpdated,
  applyChannelResearch,
  ensureSkillBooks,
  RESEARCH_COST,
  restorePeaks,
} from "./skills.ts";
import type { ChannelId, ChannelResearch, CompanyState, ResearchItem } from "./types.ts";

export type FetchText = (url: string) => Promise<string>;

const UA = "Mozilla/5.0 YouTubeAICompany/1.0";

export async function defaultFetchText(url: string): Promise<string> {
  const response = await fetch(url, {
    headers: { "User-Agent": UA, Accept: "application/rss+xml, application/xml, text/xml, text/html" },
  });
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.text();
}

export function googleNewsUrl(query: string): string {
  return `https://news.google.com/rss/search?q=${encodeURIComponent(query)}&hl=en-US&gl=US&ceid=US:en`;
}

export function youtubeFeedUrl(channelId: string): string {
  return `https://www.youtube.com/feeds/videos.xml?channel_id=${channelId}`;
}

export function decodeXml(text: string): string {
  return text
    .replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, "$1")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .trim();
}

export function parseRssItems(xml: string, source: string, limit = 8): ResearchItem[] {
  const blocks = xml.split(/<item[\s>]|<entry[\s>]/i).slice(1);
  const items: ResearchItem[] = [];
  for (const block of blocks) {
    const title = decodeXml((block.match(/<title[^>]*>([\s\S]*?)<\/title>/i) ?? [])[1] ?? "");
    const link =
      decodeXml((block.match(/<link[^>]*href="([^"]+)"/i) ?? [])[1] ?? "") ||
      decodeXml((block.match(/<link[^>]*>([\s\S]*?)<\/link>/i) ?? [])[1] ?? "");
    if (!title || title.toLowerCase() === "google news") continue;
    const itemSource = /youtube/i.test(title) || /youtube\.com|youtu\.be/i.test(link) ? "YouTube" : source;
    items.push({ title, source: itemSource, url: link });
    if (items.length >= limit) break;
  }
  return items;
}

export function parseYoutubeViews(xml: string): { titles: string[]; views: number[] } {
  const titles = [...xml.matchAll(/<media:title>([\s\S]*?)<\/media:title>/gi)].map((match) => decodeXml(match[1]));
  const views = [...xml.matchAll(/views="(\d+)"/gi)].map((match) => Number(match[1]));
  return { titles, views };
}

export function parseSubscriberCount(html: string): number | null {
  const labeled = html.match(/([\d,.]+)\s+subscribers/i);
  if (labeled) {
    const value = Number(labeled[1].replace(/,/g, ""));
    return Number.isFinite(value) ? value : null;
  }
  const compact = html.match(/"subscriberCountText":\{[^}]*"simpleText":"([^"]+)"/);
  if (!compact) return null;
  const raw = compact[1].replace(/subscribers?/i, "").trim();
  const mult = raw.toLowerCase().endsWith("k") ? 1000 : raw.toLowerCase().endsWith("m") ? 1_000_000 : 1;
  const value = Number(raw.replace(/[^\d.]/g, "")) * mult;
  return Number.isFinite(value) ? Math.round(value) : null;
}

async function readSource(fetchText: FetchText, url: string): Promise<{ ok: true; text: string } | { ok: false; error: string }> {
  try {
    return { ok: true, text: await fetchText(url) };
  } catch (error) {
    return { ok: false, error: error instanceof Error ? error.message : "fetch failed" };
  }
}

export async function fetchChannelResearch(
  channelId: ChannelId,
  day: string,
  fetchText: FetchText = defaultFetchText,
): Promise<ChannelResearch> {
  const channel = channelById(channelId);
  const query = channel?.researchQuery ?? channelId;
  const newsUrl = googleNewsUrl(query);
  const feedUrl = youtubeFeedUrl(channel?.youtubeId ?? "");
  const [news, feed] = await Promise.all([readSource(fetchText, newsUrl), readSource(fetchText, feedUrl)]);
  const items: ResearchItem[] = [];
  if (news.ok) items.push(...parseRssItems(news.text, `Google News · ${query}`));
  if (feed.ok) items.push(...parseRssItems(feed.text, `YouTube · ${channel?.name ?? channelId}`));
  const errors = [news.ok ? "" : `Google News: ${news.error}`, feed.ok ? "" : `YouTube: ${feed.error}`].filter(Boolean);
  return {
    channelId,
    day,
    ok: items.length > 0,
    query,
    items,
    error: items.length ? "" : errors.join(" · ") || "Không có tin mới từ mạng",
    at: new Date().toISOString(),
  };
}

function chargeResearch(state: CompanyState, channelId: ChannelId): void {
  for (const role of ["create", "review", "compare", "post", "review-weekly"] as const) {
    const wallet = walletOf(state, channelId, role);
    if (!wallet) continue;
    const room = Math.max(0, wallet.salaryTokens - wallet.usedTokens);
    const tokens = Math.min(RESEARCH_COST, room);
    if (!tokens) continue;
    wallet.usedTokens += tokens;
    wallet.usedUsd += tokens / TOKENS_PER_USD;
    state.payroll.spentUsdMonth += tokens / TOKENS_PER_USD;
  }
}

export async function updateSkillsIfNeeded(
  state: CompanyState,
  day: string,
  fetchText: FetchText = defaultFetchText,
  force = false,
): Promise<CompanyState> {
  ensureSkillBooks(state);
  restorePeaks(state);
  refillIfNewDay(state, day);
  state.research = state.research ?? {};
  if (!force && state.skillDay === day && allSkillsUpdated(state, day)) return state;
  if (state.paused && !force) return state;

  for (const channel of CHANNELS) {
    const research = await fetchChannelResearch(channel.id, day, fetchText);
    state.research[channel.id] = research;
    applyChannelResearch(state, channel.id, research, day);
    if (research.ok) chargeResearch(state, channel.id);
    const message = research.ok
      ? `Cập nhật skill từ mạng: ${research.items[0]?.title ?? research.query}`
      : `Giữ skill hôm nay vì mạng lỗi: ${research.error}`;
    state.events = [
      { at: new Date().toISOString(), channelId: channel.id, step: "idle", message },
      ...state.events,
    ].slice(0, 80);
  }
  restorePeaks(state);
  if (allSkillsUpdated(state, day)) state.skillDay = day;
  return state;
}
