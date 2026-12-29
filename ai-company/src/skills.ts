import { agentId, CHANNELS, channelById } from "./catalog.ts";
import type {
  AgentRole,
  AgentSkillBook,
  ChannelId,
  ChannelResearch,
  CompanyState,
  ResearchItem,
  SkillItem,
} from "./types.ts";

export const SKILL_START = 10;
export const RESEARCH_COST = 2_000;

const ROLE_SKILLS: Record<AgentRole, { id: string; name: string }[]> = {
  create: [
    { id: "hook", name: "Hook mở đầu" },
    { id: "topic", name: "Chọn chủ đề thể loại" },
    { id: "script", name: "Kịch bản video" },
  ],
  review: [
    { id: "quality", name: "Cổng chất lượng" },
    { id: "safety", name: "An toàn nội dung" },
    { id: "accuracy", name: "Đúng nguồn và bài học" },
  ],
  compare: [
    { id: "rivals", name: "Theo dõi đối thủ cùng niche" },
    { id: "format", name: "So format Short" },
  ],
  post: [
    { id: "title", name: "Tiêu đề và đóng gói" },
    { id: "gate", name: "Cổng đăng bài" },
  ],
  "review-weekly": [
    { id: "growth", name: "Đọc tăng trưởng kênh" },
    { id: "revenue", name: "Hướng doanh thu kênh" },
  ],
};

const GENRE_NOTES: Record<ChannelId, string> = {
  "american-data-daily": "Một Short một câu chuyện Mỹ, nêu nguồn, không bịa số.",
  "be-vui-english": "Câu ngắn, lặp lại, hình rõ, tiếng Anh cho trẻ em.",
  "hieu-iot": "Một bài IoT, hành động nhìn thấy được, tiếng Việt.",
};

function seedSkill(id: string, name: string, genreNote: string): SkillItem {
  return {
    id,
    name,
    level: SKILL_START,
    peak: SKILL_START,
    note: genreNote,
    source: "Bộ skill gốc của phòng",
    updatedDay: "",
  };
}

export function seedSkillBooks(): Record<string, AgentSkillBook> {
  const books: Record<string, AgentSkillBook> = {};
  for (const channel of CHANNELS) {
    for (const role of Object.keys(ROLE_SKILLS) as AgentRole[]) {
      const id = agentId(channel.id, role);
      const skills = ROLE_SKILLS[role].map((skill) => seedSkill(skill.id, skill.name, GENRE_NOTES[channel.id]));
      books[id] = {
        agentId: id,
        channelId: channel.id,
        role,
        genre: channel.genre,
        level: SKILL_START,
        peak: SKILL_START,
        skills,
        lastUpdateDay: "",
        lastSource: "",
        lastFinding: "",
        lastError: "",
      };
    }
  }
  return books;
}

export function ensureSkillBooks(state: CompanyState): void {
  const seeded = seedSkillBooks();
  state.skills = state.skills ?? {};
  for (const [id, book] of Object.entries(seeded)) {
    const current = state.skills[id];
    if (!current) {
      state.skills[id] = book;
      continue;
    }
    current.peak = Math.max(current.peak ?? current.level ?? SKILL_START, current.level ?? SKILL_START);
    current.level = Math.max(current.level ?? SKILL_START, current.peak);
    current.genre = current.genre || book.genre;
    current.skills = (current.skills?.length ? current.skills : book.skills).map((skill, index) => {
      const fallback = book.skills[index] ?? book.skills[0];
      const level = Math.max(skill.level ?? SKILL_START, skill.peak ?? SKILL_START, SKILL_START);
      return {
        id: skill.id || fallback.id,
        name: skill.name || fallback.name,
        level,
        peak: Math.max(skill.peak ?? level, level),
        note: skill.note || fallback.note,
        source: skill.source || fallback.source,
        updatedDay: skill.updatedDay || "",
      };
    });
    current.lastError = current.lastError ?? "";
  }
}

export function raiseSkill(skill: SkillItem, gain: number, note: string, source: string, day: string): SkillItem {
  const nextLevel = Math.max(skill.level, skill.peak, Math.min(100, skill.level + Math.max(0, gain)));
  return {
    ...skill,
    level: nextLevel,
    peak: Math.max(skill.peak, nextLevel),
    note: note || skill.note,
    source: source || skill.source,
    updatedDay: day,
  };
}

function bookLevel(skills: SkillItem[]): number {
  if (!skills.length) return SKILL_START;
  return Math.round(skills.reduce((sum, skill) => sum + skill.level, 0) / skills.length);
}

const GENRE_KEYS: Record<ChannelId, string[]> = {
  "american-data-daily": ["u.s", "us ", "united states", "america", "trump", "congress", "washington", "fed", "news"],
  "be-vui-english": ["kid", "child", "toddler", "preschool", "english", "abc", "phonics", "song", "nursery", "youtube"],
  "hieu-iot": ["esp32", "arduino", "iot", "sensor", "wifi", "gpio", "mqtt", "raspberry"],
};

const ROLE_ORDER: AgentRole[] = ["create", "review", "compare", "post", "review-weekly"];

export function genreItems(channelId: ChannelId, items: ResearchItem[]): ResearchItem[] {
  const keys = GENRE_KEYS[channelId];
  const matched = items.filter((item) => {
    const title = ` ${item.title.toLowerCase()} `;
    return item.source.startsWith("YouTube") || keys.some((key) => title.includes(key));
  });
  const pool = matched.length ? matched : items;
  if (channelId !== "be-vui-english") return pool;
  return pool.filter((item) => {
    const title = item.title.toLowerCase();
    if (/\b(hindi|urdu|nepali)\b/.test(title)) return false;
    return /english|abc|phonics|nursery|bé vui|be vui|kids|toddler|preschool|song/.test(title);
  });
}

function pickFinding(items: ResearchItem[], role: AgentRole, channelId: ChannelId): ResearchItem | null {
  const pool = genreItems(channelId, items);
  if (!pool.length) return null;
  const index = Math.max(0, ROLE_ORDER.indexOf(role));
  return pool[index % pool.length];
}

export function applyChannelResearch(
  state: CompanyState,
  channelId: ChannelId,
  research: ChannelResearch,
  day: string,
): void {
  ensureSkillBooks(state);
  const channel = channelById(channelId);
  for (const role of Object.keys(ROLE_SKILLS) as AgentRole[]) {
    const id = agentId(channelId, role);
    const book = state.skills[id];
    if (!research.ok || !research.items.length) {
      book.lastError = research.error || "Chưa lấy được nguồn mạng hôm nay. Giữ nguyên skill, không đi lùi.";
      continue;
    }
    const finding = pickFinding(research.items, role, channelId);
    if (!finding) {
      book.lastError = "Nguồn mạng trống. Giữ nguyên skill, không đi lùi.";
      continue;
    }
    const already = book.lastFinding === finding.title && book.lastUpdateDay === day;
    const gain = already ? 0 : 1;
    book.skills = book.skills.map((skill, index) =>
      raiseSkill(
        skill,
        index === 0 ? gain : Math.max(0, gain - (index > 1 ? 1 : 0)),
        `${channel?.genre ?? ""}: ${finding.title}`,
        finding.source,
        day,
      ),
    );
    const nextLevel = bookLevel(book.skills);
    book.level = Math.max(book.level, book.peak, nextLevel);
    book.peak = Math.max(book.peak, book.level);
    book.lastUpdateDay = day;
    book.lastSource = finding.source;
    book.lastFinding = finding.title;
    book.lastError = "";
  }
}

export function skillsWentBackward(state: CompanyState): boolean {
  ensureSkillBooks(state);
  return Object.values(state.skills).some(
    (book) => book.level < book.peak || book.skills.some((skill) => skill.level < skill.peak),
  );
}

export function restorePeaks(state: CompanyState): void {
  ensureSkillBooks(state);
  for (const book of Object.values(state.skills)) {
    book.skills = book.skills.map((skill) => ({
      ...skill,
      level: Math.max(skill.level, skill.peak),
      peak: Math.max(skill.level, skill.peak),
    }));
    book.level = Math.max(book.level, book.peak, bookLevel(book.skills));
    book.peak = Math.max(book.peak, book.level);
  }
}

export function allSkillsUpdated(state: CompanyState, day: string): boolean {
  ensureSkillBooks(state);
  return Object.values(state.skills).every((book) => book.lastUpdateDay === day && !book.lastError);
}

export function roleQuery(channelId: ChannelId, role: AgentRole): string {
  const genre = channelById(channelId)?.researchQuery ?? channelId;
  if (role === "create") return `${genre} hook script`;
  if (role === "review") return `${genre} quality source check`;
  if (role === "compare") return `${genre} YouTube shorts`;
  if (role === "post") return `${genre} YouTube title`;
  return `${genre} channel growth`;
}

export function applyAgentFinding(
  state: CompanyState,
  agentIdValue: string,
  day: string,
  finding: ResearchItem | null,
  error: string,
): void {
  ensureSkillBooks(state);
  const book = state.skills[agentIdValue];
  if (!book) return;
  if (!finding) {
    book.lastError = error || "Chưa lấy được nguồn mạng hôm nay. Giữ nguyên skill, không đi lùi.";
    return;
  }
  const already = book.lastFinding === finding.title && book.lastUpdateDay === day;
  const gain = already ? 0 : 1;
  const channel = channelById(book.channelId);
  book.skills = book.skills.map((skill, index) =>
    raiseSkill(
      skill,
      index === 0 ? gain : Math.max(0, gain - (index > 1 ? 1 : 0)),
      `${channel?.genre ?? ""}: ${finding.title}`,
      finding.source,
      day,
    ),
  );
  const nextLevel = bookLevel(book.skills);
  book.level = Math.max(book.level, book.peak, nextLevel);
  book.peak = Math.max(book.peak, book.level);
  book.lastUpdateDay = day;
  book.lastSource = finding.source;
  book.lastFinding = finding.title;
  book.lastError = "";
}

export function skillHint(state: CompanyState, channelId: ChannelId, role: AgentRole): string {
  const book = state.skills?.[agentId(channelId, role)];
  if (!book?.lastFinding) return "";
  return `Skill ${book.level}: ${book.lastFinding}`;
}
