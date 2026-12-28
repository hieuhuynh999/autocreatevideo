import type { AgentReport, Artifact, DayRun, RunOptions, Step } from "./types.ts";

export const MAX_ATTEMPTS = 4;

export function runKey(channelId: string, date: string): string {
  return `${channelId}:${date}`;
}

export function emptyRun(channelId: DayRun["channelId"], date: string): DayRun {
  return {
    date,
    channelId,
    step: "idle",
    attempts: 0,
    artifact: null,
    reports: {},
    postedId: null,
    blockedReason: null,
  };
}

export function canPost(run: DayRun): boolean {
  const review = run.reports.review;
  const compare = run.reports.compare;
  const artifact = run.artifact;
  if (!artifact || !review || !compare) return false;
  return (
    review.verdict === "pass" &&
    compare.verdict === "pass" &&
    review.artifactId === artifact.id &&
    compare.artifactId === artifact.id
  );
}

export function nextStep(current: Step, verdict: "pass" | "fail"): Step {
  if (current === "create") return verdict === "pass" ? "review" : "create";
  if (current === "review") return verdict === "pass" ? "compare" : "create";
  if (current === "compare") return verdict === "pass" ? "post" : "review";
  if (current === "post") return verdict === "pass" ? "posted" : "blocked";
  return current;
}

export function applyReport(run: DayRun, report: AgentReport, artifact?: Artifact | null): DayRun {
  const next: DayRun = {
    ...run,
    reports: { ...run.reports, [report.role]: report },
    artifact: artifact === undefined ? run.artifact : artifact,
  };
  if (report.role === "create") {
    next.attempts = run.attempts + 1;
    next.step = nextStep("create", report.verdict === "pass" ? "pass" : "fail");
    if (report.verdict === "pass") {
      next.reports = { create: report };
    }
    return next;
  }
  if (report.role === "review") {
    next.step = nextStep("review", report.verdict === "pass" ? "pass" : "fail");
    if (report.verdict === "fail") {
      next.reports = { create: run.reports.create, review: report };
    }
    return next;
  }
  if (report.role === "compare") {
    next.step = nextStep("compare", report.verdict === "pass" ? "pass" : "fail");
    return next;
  }
  if (report.role === "post") {
    next.step = nextStep("post", report.verdict === "pass" ? "pass" : "fail");
    next.postedId = report.verdict === "pass" ? report.artifactId : null;
    next.blockedReason = report.verdict === "pass" ? null : report.summary;
    return next;
  }
  return next;
}

export function shouldStop(run: DayRun, options: RunOptions = {}): string | null {
  const maxAttempts = options.maxAttempts ?? MAX_ATTEMPTS;
  if (run.step === "posted") return "already-posted";
  if (run.attempts >= maxAttempts && run.step !== "post" && run.step !== "posted") {
    return "max-attempts";
  }
  return null;
}
