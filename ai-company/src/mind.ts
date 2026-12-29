import { runCompare, runCreate, runPost, runReview, runWeekly } from "./agents.ts";
import { agentId } from "./catalog.ts";
import { applyReport, canPost, emptyRun, runKey } from "./loop.ts";
import { refillIfNewDay, spend } from "./payroll.ts";
import { skillHint } from "./skills.ts";
import type {
  AgentMind,
  AgentRole,
  AgentSeat,
  ChannelId,
  CompanyState,
  DayRun,
  Handoff,
  TraceStep,
  Verdict,
} from "./types.ts";

const PLANS: Record<AgentRole, string[]> = {
  create: ["Đọc skill và hướng tuần", "Gọi công cụ viết bản nháp", "Nhớ artifact vừa tạo", "Tự kiểm tra có nguồn và tiêu đề"],
  review: ["Nhận artifact hiện tại", "Gọi cổng chất lượng", "Nhớ kết quả soát", "Tự kiểm tra không tự sửa bài của Create"],
  compare: ["Nhận hàng Review đã đạt", "So với mẫu đối thủ cùng niche", "Nhớ kết quả so", "Tự kiểm tra không bỏ qua Review"],
  post: ["Kiểm tra Review và Compare cùng một file", "Từ chối nếu chưa đạt", "Nhớ quyết định đăng", "Tự kiểm tra không upload khi LIVE_POST=0"],
  "review-weekly": ["Đọc các vòng trong tuần", "Chấm số ngày Post nhận hàng", "Nhớ hướng tuần sau", "Tự kiểm tra có bằng chứng từ các vòng đã chạy"],
};

function stamp(): string {
  return new Date().toISOString();
}

export function emptyMind(agent: AgentSeat): AgentMind {
  return {
    agentId: agent.id,
    channelId: agent.channelId,
    role: agent.role,
    plan: PLANS[agent.role],
    trace: [],
    selfCheck: {},
    memory: { lastDecision: "Chưa chạy riêng.", lastArtifactId: "", runs: 0 },
    independent: false,
    ok: false,
    at: "",
  };
}

export function ensureMinds(state: CompanyState): void {
  state.minds = state.minds ?? {};
  for (const agent of state.agents) {
    if (!state.minds[agent.id]) state.minds[agent.id] = emptyMind(agent);
  }
}

function seat(state: CompanyState, id: string): AgentSeat | undefined {
  return state.agents.find((agent) => agent.id === id);
}

function remember(state: CompanyState, agent: AgentSeat, mind: Omit<AgentMind, "agentId" | "channelId" | "role">): AgentMind {
  const previous = state.minds[agent.id] ?? emptyMind(agent);
  const next: AgentMind = {
    agentId: agent.id,
    channelId: agent.channelId,
    role: agent.role,
    ...mind,
    memory: {
      lastDecision: mind.memory.lastDecision,
      lastArtifactId: mind.memory.lastArtifactId,
      runs: previous.memory.runs + 1,
    },
  };
  state.minds[agent.id] = next;
  return next;
}

function deliver(
  state: CompanyState,
  channelId: ChannelId,
  from: AgentRole,
  to: AgentRole,
  artifactId: string,
  title: string,
  note: string,
  verdict: Verdict,
): Handoff {
  const handoff: Handoff = {
    channelId,
    fromAgentId: agentId(channelId, from),
    toAgentId: agentId(channelId, to),
    artifactId,
    title,
    note,
    verdict,
    at: stamp(),
  };
  state.inbox = state.inbox ?? {};
  state.inbox[handoff.toAgentId] = handoff;
  return handoff;
}

function received(state: CompanyState, agent: AgentSeat): Handoff | null {
  return state.inbox?.[agent.id] ?? null;
}

function charge(state: CompanyState, channelId: ChannelId, role: AgentRole): string | null {
  refillIfNewDay(state, state.payroll?.day ?? state.office?.day ?? "");
  if (spend(state, channelId, role)) return null;
  return `${role} hết lương token hôm nay. Nghỉ để giữ gói 20 USD tới cuối tháng.`;
}

export function actAsAgent(
  state: CompanyState,
  id: string,
  date: string,
  independent: boolean,
): { state: CompanyState; mind: AgentMind | null; error?: string } {
  ensureMinds(state);
  const agent = seat(state, id);
  if (!agent) return { state, mind: null, error: "Không thấy agent này." };
  if (state.paused) {
    const mind = remember(state, agent, {
      plan: ["Nhận lệnh", "Thấy CEO đang pause", "Dừng"],
      trace: [{ step: "guardrail", detail: "CEO đang pause. Agent này không làm việc." }],
      selfCheck: { paused: true },
      memory: { lastDecision: "Pause. Không chạy.", lastArtifactId: "", runs: 0 },
      independent,
      ok: false,
      at: stamp(),
    });
    return { state, mind };
  }

  const broke = charge(state, agent.channelId, agent.role);
  const trace: TraceStep[] = [{ step: "plan", detail: PLANS[agent.role].join(" → ") }];
  if (broke) {
    const mind = remember(state, agent, {
      plan: PLANS[agent.role],
      trace: [...trace, { step: "guardrail", detail: broke }],
      selfCheck: { paid: false },
      memory: { lastDecision: broke, lastArtifactId: "", runs: 0 },
      independent,
      ok: false,
      at: stamp(),
    });
    return { state, mind };
  }

  const key = runKey(agent.channelId, date);
  let run = state.runs[key] ?? emptyRun(agent.channelId, date);
  const brief = state.weekly[agent.channelId];

  if (agent.role === "create") {
    trace.push({ step: "tool", name: "read_skill", detail: skillHint(state, agent.channelId, "create") || "chưa có skill hôm nay" });
    if (agent.channelId === "american-data-daily") {
      trace.push({
        step: "tool",
        name: "read_today_news",
        detail: state.dayNews?.ok ? `${state.dayNews.source}: ${state.dayNews.title}` : state.dayNews?.error || "Chưa lấy tin mới nhất hôm nay",
      });
    }
    const created = runCreate(
      agent.channelId,
      run,
      brief,
      skillHint(state, agent.channelId, "create"),
      agent.channelId === "american-data-daily" ? state.dayNews : null,
    );
    trace.push({ step: "tool", name: "write_draft", detail: created.artifact?.id ?? created.report.summary });
    run = applyReport(run, created.report, created.artifact);
    state.runs[key] = run;
    if (created.report.verdict === "pass" && created.artifact) {
      const sent = deliver(state, agent.channelId, "create", "review", created.artifact.id, created.artifact.title, created.report.summary, "pass");
      trace.push({ step: "tool", name: "hand_to_review", detail: `Output của Create là input của Review: ${sent.artifactId}` });
    }
    const checks = {
      has_title: Boolean(created.artifact?.title.trim()),
      has_source: Boolean(created.artifact?.source.trim()),
      own_channel: created.artifact?.channelId === agent.channelId,
      used_today_news: agent.channelId !== "american-data-daily" || Boolean(state.dayNews?.ok && created.artifact?.title === state.dayNews.title.slice(0, 100)),
    };
    trace.push({ step: "memory", detail: created.artifact ? `Nhớ artifact ${created.artifact.id}` : created.report.summary });
    trace.push({ step: "self_check", detail: JSON.stringify(checks) });
    const ok = Object.values(checks).every(Boolean);
    const mind = remember(state, agent, {
      plan: PLANS.create,
      trace,
      selfCheck: checks,
      memory: { lastDecision: created.report.summary, lastArtifactId: created.artifact?.id ?? "", runs: 0 },
      independent,
      ok,
      at: stamp(),
    });
    state.events = [{ at: stamp(), channelId: agent.channelId, step: run.step, message: `${agent.id}: ${created.report.summary}` }, ...state.events].slice(0, 80);
    return { state, mind };
  }

  if (agent.role === "review") {
    const failOnce = state.forceFail[agent.channelId] === "review";
    const incoming = received(state, agent);
    const artifact = incoming && run.artifact?.id === incoming.artifactId ? run.artifact : incoming ? run.artifact : null;
    trace.push({
      step: "tool",
      name: "read_input",
      detail: incoming
        ? `Input từ ${incoming.fromAgentId}: ${incoming.artifactId} · ${incoming.title}`
        : "Chưa nhận output từ Create",
    });
    if (!incoming || !artifact) {
      trace.push({ step: "guardrail", detail: "Review không tự gọi Create. Thiếu hàng thì dừng." });
    }
    const review = runReview(agent.channelId, incoming && artifact ? artifact : null, failOnce);
    if (failOnce) state.forceFail[agent.channelId] = null;
    run = applyReport(run, review);
    state.runs[key] = run;
    if (review.verdict === "pass" && run.artifact) {
      const sent = deliver(state, agent.channelId, "review", "compare", run.artifact.id, run.artifact.title, review.summary, "pass");
      trace.push({ step: "tool", name: "hand_to_compare", detail: `Output của Review là input của Compare: ${sent.artifactId}` });
    } else {
      const sent = deliver(state, agent.channelId, "review", "create", run.artifact?.id ?? "", run.artifact?.title ?? "", review.summary, "fail");
      trace.push({ step: "tool", name: "return_to_create", detail: `Review trả output về Create: ${sent.note}` });
    }
    const checks = {
      judged_current_file: !artifact || review.artifactId === artifact.id || review.verdict === "fail",
      did_not_create: true,
      has_verdict: review.verdict === "pass" || review.verdict === "fail",
      used_create_output: review.verdict === "fail" || Boolean(incoming),
    };
    trace.push({ step: "tool", name: "quality_gate", detail: review.summary });
    trace.push({ step: "memory", detail: review.summary });
    trace.push({ step: "self_check", detail: JSON.stringify(checks) });
    const mind = remember(state, agent, {
      plan: PLANS.review,
      trace,
      selfCheck: checks,
      memory: { lastDecision: review.summary, lastArtifactId: review.artifactId ?? "", runs: 0 },
      independent,
      ok: Object.values(checks).every(Boolean),
      at: stamp(),
    });
    state.events = [{ at: stamp(), channelId: agent.channelId, step: run.step, message: `${agent.id}: ${review.summary}` }, ...state.events].slice(0, 80);
    return { state, mind };
  }

  if (agent.role === "compare") {
    const incoming = received(state, agent);
    trace.push({
      step: "tool",
      name: "read_input",
      detail: incoming ? `Input từ ${incoming.fromAgentId}: ${incoming.artifactId} · ${incoming.note}` : "Chưa nhận output từ Review",
    });
    if (!incoming || incoming.verdict !== "pass") {
      trace.push({ step: "guardrail", detail: "Compare không tự chạy Review. Chưa có hàng đạt thì dừng." });
    }
    const failOnce = state.forceFail[agent.channelId] === "compare";
    const reviewReport = incoming?.verdict === "pass" ? run.reports.review : undefined;
    const compare = runCompare(agent.channelId, incoming?.verdict === "pass" ? run.artifact : null, reviewReport, failOnce);
    if (failOnce) state.forceFail[agent.channelId] = null;
    run = applyReport(run, compare);
    state.runs[key] = run;
    if (compare.verdict === "pass" && run.artifact) {
      const sent = deliver(state, agent.channelId, "compare", "post", run.artifact.id, run.artifact.title, compare.summary, "pass");
      trace.push({ step: "tool", name: "hand_to_post", detail: `Output của Compare là input của Post: ${sent.artifactId}` });
    } else {
      const sent = deliver(state, agent.channelId, "compare", "review", run.artifact?.id ?? "", run.artifact?.title ?? "", compare.summary, "fail");
      trace.push({ step: "tool", name: "return_to_review", detail: `Compare trả output về Review: ${sent.note}` });
    }
    const checks = {
      review_was_required: compare.verdict === "fail" || run.reports.review?.verdict === "pass",
      did_not_post: true,
    };
    trace.push({ step: "tool", name: "compare_rivals", detail: compare.summary });
    trace.push({ step: "memory", detail: compare.summary });
    trace.push({ step: "self_check", detail: JSON.stringify(checks) });
    const mind = remember(state, agent, {
      plan: PLANS.compare,
      trace,
      selfCheck: checks,
      memory: { lastDecision: compare.summary, lastArtifactId: compare.artifactId ?? "", runs: 0 },
      independent,
      ok: Object.values(checks).every(Boolean),
      at: stamp(),
    });
    state.events = [{ at: stamp(), channelId: agent.channelId, step: run.step, message: `${agent.id}: ${compare.summary}` }, ...state.events].slice(0, 80);
    return { state, mind };
  }

  if (agent.role === "post") {
    const incoming = received(state, agent);
    trace.push({
      step: "tool",
      name: "read_input",
      detail: incoming ? `Input từ ${incoming.fromAgentId}: ${incoming.artifactId} · ${incoming.note}` : "Chưa nhận output từ Compare",
    });
    trace.push({ step: "tool", name: "read_gates", detail: canPost(run) && incoming?.verdict === "pass" ? "Review và Compare đã đạt" : "Cổng chưa đạt" });
    if (!canPost(run) || incoming?.verdict !== "pass" || incoming.artifactId !== run.artifact?.id) {
      trace.push({ step: "guardrail", detail: "Post từ chối. Không gọi Create, Review hay Compare hộ." });
      const refused = runPost(agent.channelId, run, state.livePost);
      run = { ...run, reports: { ...run.reports, post: refused }, blockedReason: refused.summary };
      state.runs[key] = run;
      const checks = { refused_unready: true, uploaded: false };
      trace.push({ step: "self_check", detail: JSON.stringify(checks) });
      const mind = remember(state, agent, {
        plan: PLANS.post,
        trace,
        selfCheck: checks,
        memory: { lastDecision: refused.summary, lastArtifactId: run.artifact?.id ?? "", runs: 0 },
        independent,
        ok: true,
        at: stamp(),
      });
      state.events = [{ at: stamp(), channelId: agent.channelId, step: run.step, message: `${agent.id}: ${refused.summary}` }, ...state.events].slice(0, 80);
      return { state, mind };
    }
    const posted = runPost(agent.channelId, run, state.livePost);
    run = applyReport(run, posted);
    state.runs[key] = run;
    const checks = { gates_passed: true, uploaded: false, live_post_off: !state.livePost };
    trace.push({ step: "tool", name: "simulate_post", detail: posted.summary });
    trace.push({ step: "guardrail", detail: "LIVE_POST=0. Không upload YouTube." });
    trace.push({ step: "memory", detail: posted.summary });
    trace.push({ step: "self_check", detail: JSON.stringify(checks) });
    const mind = remember(state, agent, {
      plan: PLANS.post,
      trace,
      selfCheck: checks,
      memory: { lastDecision: posted.summary, lastArtifactId: posted.artifactId ?? "", runs: 0 },
      independent,
      ok: posted.verdict === "pass" && checks.uploaded === false,
      at: stamp(),
    });
    state.events = [{ at: stamp(), channelId: agent.channelId, step: run.step, message: `${agent.id}: ${posted.summary}` }, ...state.events].slice(0, 80);
    return { state, mind };
  }

  const runs = Object.values(state.runs).filter((item) => item.channelId === agent.channelId);
  trace.push({ step: "tool", name: "read_week", detail: `${runs.length} vòng` });
  const weekly = runWeekly(agent.channelId, runs.length ? runs : [emptyRun(agent.channelId, date)]);
  state.weekly[agent.channelId] = weekly;
  const checks = { has_summary: Boolean(weekly.summary), own_channel: weekly.channelId === agent.channelId };
  trace.push({ step: "memory", detail: weekly.summary });
  trace.push({ step: "self_check", detail: JSON.stringify(checks) });
  const mind = remember(state, agent, {
    plan: PLANS["review-weekly"],
    trace,
    selfCheck: checks,
    memory: { lastDecision: weekly.summary, lastArtifactId: "", runs: 0 },
    independent,
    ok: Object.values(checks).every(Boolean),
    at: stamp(),
  });
  state.events = [{ at: stamp(), channelId: agent.channelId, step: "idle", message: `${agent.id}: ${weekly.summary}` }, ...state.events].slice(0, 80);
  return { state, mind };
}

export function runIndependent(state: CompanyState, id: string, date: string): CompanyState {
  ensureMinds(state);
  const before = JSON.stringify(
    Object.fromEntries(Object.entries(state.minds ?? {}).filter(([agentId]) => agentId !== id).map(([agentId, mind]) => [agentId, mind.memory.runs])),
  );
  const result = actAsAgent(state, id, date, true);
  const after = JSON.stringify(
    Object.fromEntries(Object.entries(result.state.minds ?? {}).filter(([agentId]) => agentId !== id).map(([agentId, mind]) => [agentId, mind.memory.runs])),
  );
  result.state.lastIndependent = {
    agentId: id,
    othersUnchanged: before === after,
    at: stamp(),
  };
  return result.state;
}

export function agentKey(channelId: ChannelId, role: AgentRole): string {
  return agentId(channelId, role);
}
