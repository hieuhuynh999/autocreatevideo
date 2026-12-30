import { CHANNELS, channelById } from "./catalog.ts";
import { refillIfNewDay, TOKENS_PER_USD, walletOf } from "./payroll.ts";
import {
  allSkillsUpdated,
  applyAgentFinding,
  applyChannelResearch,
  ensureSkillBooks,
  genreItems,
  RESEARCH_COST,
  restorePeaks,
  roleQuery,
} from "./skills.ts";
import type { AgentRole, ChannelId, ChannelResearch, CompanyState, ResearchItem } from "./types.ts";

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
    .replace(/&apos;/g, "'")
    .replace(/&#x27;/gi, "'")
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

function chargeAgentResearch(state: CompanyState, channelId: ChannelId, role: AgentRole): void {
  const wallet = walletOf(state, channelId, role);
  if (!wallet) return;
  const room = Math.max(0, wallet.salaryTokens - wallet.usedTokens);
  const tokens = Math.min(RESEARCH_COST, room);
  if (!tokens) return;
  wallet.usedTokens += tokens;
  wallet.usedUsd += tokens / TOKENS_PER_USD;
  state.payroll.spentUsdMonth += tokens / TOKENS_PER_USD;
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

  state.morningTasks = state.morningTasks ?? {};
  for (const channel of CHANNELS) {
    const feed = await readSource(fetchText, youtubeFeedUrl(channel.youtubeId));
    const feedItems = feed.ok ? parseRssItems(feed.text, `YouTube · ${channel.name}`) : [];
    let channelItems: ChannelResearch["items"] = [...feedItems];
    let channelError = feed.ok ? "" : `YouTube: ${feed.error}`;
    for (const agent of state.agents.filter((item) => item.channelId === channel.id)) {
      const roleSearch = roleQuery(channel.id, agent.role);
      let query = roleSearch;
      let news = await readSource(fetchText, googleNewsUrl(query));
      let items = [...(news.ok ? parseRssItems(news.text, `Google News · ${query}`) : []), ...feedItems];
      const roleIndex = ["create", "review", "compare", "post", "review-weekly"].indexOf(agent.role);
      const pickForRole = (pool: typeof items) => {
        const matched = genreItems(channel.id, pool);
        if (!matched.length) return null;
        return matched[Math.max(0, roleIndex) % matched.length];
      };
      let picked = pickForRole(items);
      const weakKids = channel.id === "be-vui-english" && picked && !/learn|english|abc|phonics|preschool|toddler|bé vui|be vui/i.test(picked.title);
      if ((!picked || weakKids) && channel.researchQuery !== roleSearch) {
        query = channel.researchQuery;
        news = await readSource(fetchText, googleNewsUrl(query));
        items = [...(news.ok ? parseRssItems(news.text, `Google News · ${query}`) : []), ...feedItems];
        picked = pickForRole(items);
      }
      const error = picked ? "" : news.ok ? "Không có skill mới đúng việc được giao" : `Google News: ${news.error}`;
      applyAgentFinding(state, agent.id, day, picked, error || channelError);
      if (picked) chargeAgentResearch(state, channel.id, agent.role);
      channelItems = [...channelItems, ...items];
      state.morningTasks[agent.id] = {
        agentId: agent.id,
        day,
        query,
        status: picked ? "done" : "kept",
        finding: picked?.title ?? "",
        source: picked?.source ?? "",
        at: new Date().toISOString(),
      };
      state.events = [
        {
          at: new Date().toISOString(),
          channelId: channel.id,
          step: "idle",
          message: picked
            ? `${agent.id} sáng nay tìm skill: ${picked.title}`
            : `${agent.id} giữ skill cũ: ${error || channelError}`,
        },
        ...state.events,
      ].slice(0, 80);
    }
    state.research[channel.id] = {
      channelId: channel.id,
      day,
      ok: channelItems.length > 0,
      query: channel.researchQuery,
      items: channelItems.slice(0, 8),
      error: channelItems.length ? "" : channelError || "Không có tin mới từ mạng",
      at: new Date().toISOString(),
    };
  }
  restorePeaks(state);
  if (allSkillsUpdated(state, day)) state.skillDay = day;
  return state;
}
