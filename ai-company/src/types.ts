export type ChannelId = "american-data-daily" | "be-vui-english" | "hieu-iot";
export type AgentRole = "create" | "review" | "compare" | "post" | "review-weekly";
export type Step = "idle" | "create" | "review" | "compare" | "post" | "posted" | "blocked" | "paused";
export type Verdict = "pass" | "fail" | "pending";

export interface Channel {
  id: ChannelId;
  name: string;
  handle: string;
  language: string;
  pipeline: string;
  niche: string;
  youtubeId: string;
  genre: string;
  researchQuery: string;
}

export interface AgentSeat {
  id: string;
  channelId: ChannelId;
  role: AgentRole;
  name: string;
  room: string;
  personality: string[];
  mission: string;
  version: string;
}

export interface Artifact {
  id: string;
  channelId: ChannelId;
  title: string;
  script: string;
  source: string;
  durationSec: number;
  hook: string;
  createdAt: string;
  revision: number;
}

export interface AgentReport {
  role: AgentRole;
  agentId: string;
  verdict: Verdict;
  summary: string;
  details: string[];
  artifactId: string | null;
  at: string;
}

export interface LoopEvent {
  at: string;
  channelId: ChannelId;
  step: Step;
  message: string;
}

export interface DayRun {
  date: string;
  channelId: ChannelId;
  step: Step;
  attempts: number;
  artifact: Artifact | null;
  reports: Partial<Record<AgentRole, AgentReport>>;
  postedId: string | null;
  blockedReason: string | null;
}

export interface WeeklyBrief {
  channelId: ChannelId;
  weekOf: string;
  summary: string;
  nextDirection: string[];
  at: string;
}

export interface MailRecord {
  key: string;
  kind: "post" | "weekly";
  channelId: ChannelId | "all";
  to: string;
  subject: string;
  ok: boolean;
  detail: string;
  at: string;
}

export type Shift = "before" | "open" | "closed";
export type AgentDuty = "working" | "waiting" | "resting" | "blocked";

export interface AgentWallet {
  agentId: string;
  channelId: ChannelId;
  role: AgentRole;
  salaryTokens: number;
  usedTokens: number;
  salaryUsd: number;
  usedUsd: number;
}

export interface Payroll {
  month: string;
  day: string;
  monthlyUsd: number;
  daysInPlan: number;
  tokensPerUsd: number;
  spentUsdMonth: number;
  wallets: Record<string, AgentWallet>;
}

export interface OfficeState {
  day: string;
  clock: string;
  shift: Shift;
  weekday: string;
  preview: boolean;
  lastTickMinute: string;
}

export interface SkillItem {
  id: string;
  name: string;
  level: number;
  peak: number;
  note: string;
  source: string;
  updatedDay: string;
}

export interface AgentSkillBook {
  agentId: string;
  channelId: ChannelId;
  role: AgentRole;
  genre: string;
  level: number;
  peak: number;
  skills: SkillItem[];
  lastUpdateDay: string;
  lastSource: string;
  lastFinding: string;
  lastError: string;
}

export interface ResearchItem {
  title: string;
  source: string;
  url: string;
}

export interface ChannelResearch {
  channelId: ChannelId;
  day: string;
  ok: boolean;
  query: string;
  items: ResearchItem[];
  error: string;
  at: string;
}

export interface GoalMark {
  id: string;
  label: string;
  current: number | null;
  target: number | null;
  unit: string;
  met: boolean;
  note: string;
}

export interface ChannelProgress {
  channelId: ChannelId;
  day: string;
  subscribers: number | null;
  recentViews: number[];
  recentTitles: string[];
  shortsOver500: number | null;
  medianViews: number | null;
  source: string;
  error: string;
  goals: GoalMark[];
  skillsUpdated: number;
  skillsTotal: number;
}

export type CompanyStandingStatus = "working" | "reward" | "risk";

export interface CompanyStanding {
  status: CompanyStandingStatus;
  summary: string;
  rewardNote: string;
  riskNote: string;
  deadline: string;
}

export interface TraceStep {
  step: "plan" | "tool" | "memory" | "self_check" | "guardrail";
  name?: string;
  detail: string;
}

export interface AgentMind {
  agentId: string;
  channelId: ChannelId;
  role: AgentRole;
  plan: string[];
  trace: TraceStep[];
  selfCheck: Record<string, boolean>;
  memory: { lastDecision: string; lastArtifactId: string; runs: number };
  independent: boolean;
  ok: boolean;
  at: string;
}

export interface Handoff {
  channelId: ChannelId;
  fromAgentId: string;
  toAgentId: string;
  artifactId: string;
  title: string;
  note: string;
  verdict: Verdict;
  at: string;
}

export interface MorningTask {
  agentId: string;
  day: string;
  query: string;
  status: "done" | "kept";
  finding: string;
  source: string;
  at: string;
}

export interface DayStory {
  day: string;
  ok: boolean;
  title: string;
  source: string;
  url: string;
  summary: string;
  publishedAt: string;
  error: string;
  at: string;
}

export interface CompanyState {
  paused: boolean;
  livePost: boolean;
  channels: Channel[];
  agents: AgentSeat[];
  runs: Record<string, DayRun>;
  weekly: Record<string, WeeklyBrief>;
  events: LoopEvent[];
  forceFail: Partial<Record<ChannelId, "review" | "compare" | null>>;
  mails: MailRecord[];
  payroll: Payroll;
  office: OfficeState;
  previewOffice: boolean;
  weeklyDoneDay: string;
  skills: Record<string, AgentSkillBook>;
  skillDay: string;
  research: Record<string, ChannelResearch>;
  progress: Record<string, ChannelProgress>;
  standing: CompanyStanding;
  minds: Record<string, AgentMind>;
  lastIndependent: { agentId: string; othersUnchanged: boolean; at: string } | null;
  soloHold: Partial<Record<ChannelId, boolean>>;
  inbox: Record<string, Handoff>;
  morningTasks: Record<string, MorningTask>;
  scheduleDone: Partial<Record<ChannelId, string>>;
  chats: Record<string, { from: "ceo" | "agent"; text: string; at: string }[]>;
  dayNews: DayStory | null;
}

export interface RunOptions {
  forceFail?: "review" | "compare" | null;
  maxAttempts?: number;
}
