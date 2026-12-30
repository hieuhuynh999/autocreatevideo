import { CHANNELS, channelById } from "./catalog.ts";
import { defaultFetchText, parseSubscriberCount, parseYoutubeViews, youtubeFeedUrl, type FetchText } from "./research.ts";
import { allSkillsUpdated, ensureSkillBooks, skillsWentBackward } from "./skills.ts";
import type { ChannelId, ChannelProgress, CompanyStanding, CompanyState, GoalMark } from "./types.ts";

export const ADD_DEADLINE = "2027-01-21";
export const ADD_WINDOW_START = "2026-12-22";

function median(values: number[]): number | null {
  if (!values.length) return null;
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[mid] : Math.round((sorted[mid - 1] + sorted[mid]) / 2);
}

function mark(id: string, label: string, current: number | null, target: number | null, unit: string, note: string): GoalMark {
  return {
    id,
    label,
    current,
    target,
    unit,
    met: current != null && target != null ? current >= target : false,
    note,
  };
}

export function emptyProgress(channelId: ChannelId, day: string): ChannelProgress {
  return {
    channelId,
    day,
    subscribers: null,
    recentViews: [],
    recentTitles: [],
    shortsOver500: null,
    medianViews: null,
    source: "",
    error: "",
    goals: [],
    skillsUpdated: 0,
    skillsTotal: 5,
  };
}

function goalsFor(channelId: ChannelId, progress: ChannelProgress, day: string, skillsUpdated: number): GoalMark[] {
  const skillGoal = mark(
    "skills",
    "5 robot cập nhật skill hôm nay",
    skillsUpdated,
    5,
    "robot",
    "Mỗi ngày lên Google News và feed YouTube theo thể loại kênh. Skill chỉ tiến lên.",
  );
  if (channelId === "american-data-daily") {
    return [
      mark("subs", "Subscriber mốc 30 ngày", progress.subscribers, 40, "subscriber", "Mốc 22/12/2026–21/01/2027. Số công khai trên trang kênh."),
      mark("views", "View Shorts mốc 30 ngày", null, 32134, "view", "Cần số Studio. Feed công khai chỉ cho view video gần đây, chưa thay số Shorts 30 ngày."),
      mark("hits", "Short mới trên 500 view", progress.shortsOver500, 3, "video", "Đếm trên feed YouTube công khai gần đây."),
      mark("median", "Trung vị view video gần đây", progress.medianViews, 120, "view", "Trung vị feed công khai. Mốc Short tin mới là 120 view."),
      skillGoal,
    ];
  }
  return [
    mark(
      "public-subs",
      "Subscriber công khai",
      progress.subscribers,
      null,
      "subscriber",
      "Chưa có mốc số 30 ngày trong repo. Mục tiêu đứng: video tốt hơn và doanh thu kênh.",
    ),
    mark(
      "public-median",
      "Trung vị view video gần đây",
      progress.medianViews,
      null,
      "view",
      "Số lấy từ feed YouTube công khai, không phải Studio.",
    ),
    skillGoal,
    mark(
      "better",
      "Cập nhật skill để video tốt hơn",
      skillsUpdated,
      5,
      "robot",
      day <= ADD_DEADLINE ? "Làm liên tục tới khi đạt mục tiêu kênh." : "Hết cửa sổ 30 ngày của công ty.",
    ),
  ];
}

async function readText(fetchText: FetchText, url: string): Promise<string | null> {
  try {
    return await fetchText(url);
  } catch {
    return null;
  }
}

export async function refreshProgress(
  state: CompanyState,
  day: string,
  fetchText: FetchText = defaultFetchText,
): Promise<CompanyState> {
  ensureSkillBooks(state);
  state.progress = state.progress ?? {};
  for (const channel of CHANNELS) {
    const previous = state.progress[channel.id] ?? emptyProgress(channel.id, day);
    const page = await readText(fetchText, `https://www.youtube.com/channel/${channel.youtubeId}`);
    const feed = await readText(fetchText, youtubeFeedUrl(channel.youtubeId));
    const parsed = feed ? parseYoutubeViews(feed) : { titles: previous.recentTitles, views: previous.recentViews };
    const subscribers = page ? parseSubscriberCount(page) : previous.subscribers;
    const views = parsed.views.length ? parsed.views : previous.recentViews;
    const titles = parsed.titles.length ? parsed.titles : previous.recentTitles;
    const skillsUpdated = Object.values(state.skills).filter(
      (book) => book.channelId === channel.id && book.lastUpdateDay === day && !book.lastError,
    ).length;
    const next: ChannelProgress = {
      channelId: channel.id,
      day,
      subscribers: subscribers ?? previous.subscribers,
      recentViews: views,
      recentTitles: titles,
      shortsOver500: views.length ? views.filter((value) => value >= 500).length : previous.shortsOver500,
      medianViews: median(views) ?? previous.medianViews,
      source: page || feed ? "Trang kênh và feed YouTube công khai" : previous.source,
      error: page || feed ? "" : "Chưa đọc được số công khai. Giữ số lần trước nếu có.",
      goals: [],
      skillsUpdated,
      skillsTotal: 5,
    };
    next.goals = goalsFor(channel.id, next, day, skillsUpdated);
    state.progress[channel.id] = next;
  }
  state.standing = standingOf(state, day);
  return state;
}

export function standingOf(state: CompanyState, day: string): CompanyStanding {
  ensureSkillBooks(state);
  const backward = skillsWentBackward(state);
  const add = state.progress?.["american-data-daily"];
  const addMarks = add?.goals.filter((goal) => goal.target != null && goal.id !== "skills") ?? [];
  const addMet = addMarks.length > 0 && addMarks.every((goal) => goal.met);
  const skillsToday = allSkillsUpdated(state, day);
  const previous = new Date(`${day}T00:00:00Z`);
  previous.setUTCDate(previous.getUTCDate() - 1);
  const yesterday = previous.toISOString().slice(0, 10);
  const missedDaily = Boolean(state.skillDay && state.skillDay < yesterday);
  const deadlinePassed = day > ADD_DEADLINE;

  if (backward) {
    return {
      status: "risk",
      summary: "Có skill bị thấp hơn mức đã đạt. Công ty đang kéo lại mức cũ, không được đi lùi.",
      rewardNote: "CEO xét thưởng khi mục tiêu kênh đạt và skill không đi lùi.",
      riskNote: "Skill đi lùi là tín hiệu công ty có thể bị giải thể.",
      deadline: ADD_DEADLINE,
    };
  }
  if (deadlinePassed && !addMet) {
    return {
      status: "risk",
      summary: `Hết hạn ${ADD_DEADLINE} mà mốc AMERICAN DATA DAILY chưa đủ. Công ty đang ở nguy cơ giải thể.`,
      rewardNote: "Thưởng chỉ xét khi mục tiêu đạt.",
      riskNote: "Nếu không đạt mục tiêu, khả năng công ty sẽ giải thể.",
      deadline: ADD_DEADLINE,
    };
  }
  if (addMet && skillsToday) {
    return {
      status: "reward",
      summary: "Mốc công khai AMERICAN DATA DAILY đã đạt và 15 robot đã cập nhật skill hôm nay. Đủ điều kiện để CEO xét thưởng.",
      rewardNote: "CEO xét thưởng khi mục tiêu đạt. Bản này không tự ghi số tiền thưởng.",
      riskNote: "Giữ skill mỗi ngày, không đi lùi, để không mất điều kiện thưởng.",
      deadline: ADD_DEADLINE,
    };
  }
  return {
    status: missedDaily ? "risk" : "working",
    summary: missedDaily
      ? "Có ngày chưa cập nhật skill đủ 15 robot. Công ty phải học lại ngay để không đi lùi mục tiêu."
      : "Đang cập nhật skill mỗi ngày và chạy dây chuyền để đạt mục tiêu kênh.",
    rewardNote: "Khi đạt mục tiêu, CEO sẽ xét thưởng.",
    riskNote: `Nếu không đạt mục tiêu trước hoặc vào hạn ${ADD_DEADLINE}, khả năng công ty sẽ giải thể.`,
    deadline: ADD_DEADLINE,
  };
}

export function channelName(channelId: ChannelId): string {
  return channelById(channelId)?.name ?? channelId;
}
