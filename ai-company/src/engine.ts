import { runCompare, runCreate, runPost, runReview, runWeekly } from "./agents.ts";
import { CHANNELS } from "./catalog.ts";
import { applyReport, canPost, emptyRun, MAX_ATTEMPTS, runKey, shouldStop } from "./loop.ts";
import type { ChannelId, CompanyState, DayRun, LoopEvent } from "./types.ts";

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

export function runDay(state: CompanyState, channelId: ChannelId, date = todayNy()): CompanyState {
  if (state.paused) {
    pushEvent(state, channelId, "paused", "CEO đang pause. Vòng không chạy.");
    return state;
  }
  const key = runKey(channelId, date);
  let run = state.runs[key] ?? emptyRun(channelId, date);
  const brief = state.weekly[channelId];
  let guard = 0;
  while (guard < 12) {
    guard += 1;
    const stop = shouldStop(run, { maxAttempts: MAX_ATTEMPTS });
    if (stop === "already-posted") break;
    if (stop === "max-attempts") {
      run = { ...run, step: "blocked", blockedReason: "Hết hạn mức làm lại trong ngày. Post không nhận hàng." };
      pushEvent(state, channelId, "blocked", run.blockedReason ?? "blocked");
      break;
    }
    if (run.step === "idle" || run.step === "create") {
      const created = runCreate(channelId, run, brief);
      run = applyReport(run, created.report, created.artifact);
      pushEvent(state, channelId, run.step, created.report.summary);
      continue;
    }
    if (run.step === "review") {
      const failOnce = state.forceFail[channelId] === "review";
      const review = runReview(channelId, run.artifact, failOnce);
      if (failOnce) state.forceFail[channelId] = null;
      run = applyReport(run, review);
      pushEvent(state, channelId, run.step, review.summary);
      continue;
    }
    if (run.step === "compare") {
      const failOnce = state.forceFail[channelId] === "compare";
      const compare = runCompare(channelId, run.artifact, run.reports.review, failOnce);
      if (failOnce) state.forceFail[channelId] = null;
      run = applyReport(run, compare);
      pushEvent(state, channelId, run.step, compare.summary);
      if (compare.verdict === "fail") {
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
      }
      continue;
    }
    if (run.step === "post") {
      if (!canPost(run)) {
        run = { ...run, step: "review", blockedReason: "Post từ chối vì Review hoặc Compare chưa đạt." };
        pushEvent(state, channelId, "review", run.blockedReason ?? "post refused");
        continue;
      }
      const posted = runPost(channelId, run, state.livePost);
      run = applyReport(run, posted);
      pushEvent(state, channelId, run.step, posted.summary);
      break;
    }
    break;
  }
  state.runs[key] = run;
  return state;
}

export function runWeeklyAll(state: CompanyState, date = todayNy()): CompanyState {
  for (const channel of CHANNELS) {
    const runs = Object.values(state.runs).filter((run) => run.channelId === channel.id);
    const brief = runWeekly(channel.id, runs.length ? runs : [emptyRun(channel.id, date)]);
    state.weekly[channel.id] = brief;
    pushEvent(state, channel.id, "idle", brief.summary);
  }
  return state;
}
