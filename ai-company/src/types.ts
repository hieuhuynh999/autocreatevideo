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
}

export interface RunOptions {
  forceFail?: "review" | "compare" | null;
  maxAttempts?: number;
}
