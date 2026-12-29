import { runReview } from "./agents.ts";
import { agentId, CHANNELS } from "./catalog.ts";
import { applyReport, canPost, emptyRun, MAX_ATTEMPTS, runKey, shouldStop } from "./loop.ts";
import { actAsAgent } from "./mind.ts";
import { refillIfNewDay } from "./payroll.ts";
import type { AgentRole, ChannelId, CompanyState, DayRun, LoopEvent } from "./types.ts";

function stamp(): string {
  return new Date().toISOString();
}

function pushEvent(state: CompanyState, channelId: ChannelId, step: DayRun["step"], message: string): void {
  const event: LoopEvent = { at: stamp(), channelId, step, message };
  state.events = [event, ...state.events].slice(0, 80);
}

export function todayNy(now = new Date()): string {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/New_York",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(now);
}

function blockedByPay(state: CompanyState, channelId: ChannelId, role: AgentRole, run: DayRun): boolean {
  const mind = state.minds?.[agentId(channelId, role)];
  if (!mind || mind.ok || !mind.memory.lastDecision.includes("hết lương token")) return false;
  const blocked = {
    ...run,
    step: "blocked" as const,
    blockedReason: mind.memory.lastDecision,
  };
  pushEvent(state, channelId, "blocked", blocked.blockedReason);
  state.runs[runKey(channelId, run.date)] = blocked;
  return true;
}

export function runOneStep(state: CompanyState, channelId: ChannelId, date: string): CompanyState {
  if (state.paused) {
    pushEvent(state, channelId, "paused", "CEO đang pause. Vòng không chạy.");
    return state;
  }
  refillIfNewDay(state, date);
  const key = runKey(channelId, date);
  let run = state.runs[key] ?? emptyRun(channelId, date);
  const stop = shouldStop(run, { maxAttempts: MAX_ATTEMPTS });
  if (stop === "already-posted") {
    state.runs[key] = run;
    return state;
  }
  if (stop === "max-attempts") {
    run = { ...run, step: "blocked", blockedReason: "Hết hạn mức làm lại trong ngày. Post không nhận hàng." };
    pushEvent(state, channelId, "blocked", run.blockedReason ?? "blocked");
    state.runs[key] = run;
    return state;
  }
  if (run.step === "idle" || run.step === "create") {
    actAsAgent(state, agentId(channelId, "create"), date, false);
    if (blockedByPay(state, channelId, "create", state.runs[key] ?? run)) return state;
    return state;
  }
  if (run.step === "review") {
    actAsAgent(state, agentId(channelId, "review"), date, false);
    if (blockedByPay(state, channelId, "review", state.runs[key] ?? run)) return state;
    return state;
  }
  if (run.step === "compare") {
    actAsAgent(state, agentId(channelId, "compare"), date, false);
    if (blockedByPay(state, channelId, "compare", state.runs[key] ?? run)) return state;
    run = state.runs[key] ?? run;
    const compare = run.reports.compare;
    if (compare?.verdict === "fail") {
      const reviewAgain = runReview(channelId, run.artifact, false);
      if (reviewAgain.verdict === "pass") {
        run = applyReport(run, {
          ...reviewAgain,
          verdict: "fail",
          summary: "Review nhận hàng Compare trả về. Video cần Create làm lại.",
          details: [...compare.details, "Review trả tiếp về Create"],
        });
        pushEvent(state, channelId, run.step, run.reports.review?.summary ?? "Review trả về Create");
      } else {
        run = applyReport(run, reviewAgain);
        pushEvent(state, channelId, run.step, reviewAgain.summary);
      }
      state.runs[key] = run;
    }
    return state;
  }
  if (run.step === "post") {
    if (!canPost(run)) {
      run = { ...run, step: "review", blockedReason: "Post từ chối vì Review hoặc Compare chưa đạt." };
      pushEvent(state, channelId, "review", run.blockedReason ?? "post refused");
      state.runs[key] = run;
      return state;
    }
    actAsAgent(state, agentId(channelId, "post"), date, false);
    if (blockedByPay(state, channelId, "post", state.runs[key] ?? run)) return state;
    return state;
  }
  state.runs[key] = run;
  return state;
}

export function runDay(state: CompanyState, channelId: ChannelId, date = todayNy()): CompanyState {
  if (state.paused) {
    pushEvent(state, channelId, "paused", "CEO đang pause. Vòng không chạy.");
    return state;
  }
  let guard = 0;
  while (guard < 16) {
    guard += 1;
    const before = state.runs[runKey(channelId, date)];
    runOneStep(state, channelId, date);
    const run = state.runs[runKey(channelId, date)];
    if (!run || run.step === "posted" || run.step === "blocked") break;
    if (channelId === "american-data-daily" && run.reports.create?.verdict === "fail") break;
    if (before && before.step === run.step && before.attempts === run.attempts && run.step !== "compare") break;
  }
  return state;
}

export function runWeeklyAll(state: CompanyState, date = todayNy()): CompanyState {
  refillIfNewDay(state, date);
  for (const channel of CHANNELS) {
    actAsAgent(state, agentId(channel.id, "review-weekly"), date, false);
  }
  return state;
}
