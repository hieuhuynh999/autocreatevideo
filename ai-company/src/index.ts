import { channelById } from "./catalog.ts";
import { DASHBOARD_HTML } from "./dashboard.ts";
import { runDay, runWeeklyAll } from "./engine.ts";
import { runKey } from "./loop.ts";
import {
  alreadyMailed,
  buildPostMail,
  buildWeeklyMail,
  rememberMail,
  sendMail,
  type MailEnv,
} from "./mail.ts";
import { rememberChat, replyToAgent } from "./chat.ts";
import { officeSnapshot, shiftOf, tickCompany, vnParts } from "./office.ts";
import { remainingMonthUsd } from "./payroll.ts";
import { runIndependent } from "./mind.ts";
import { CompanyStore, freshState, hydrateState, runDailyLearning } from "./store.ts";
import { prepareUsNews } from "./usnews.ts";
import type { ChannelId, CompanyState } from "./types.ts";

export { CompanyStore };

interface Env extends MailEnv {
  COMPANY: DurableObjectNamespace;
  LIVE_POST?: string;
}

function store(env: Env): DurableObjectStub {
  return env.COMPANY.get(env.COMPANY.idFromName("ceo"));
}

function normalize(state: CompanyState): CompanyState {
  return hydrateState(state);
}

async function readState(env: Env): Promise<CompanyState> {
  const response = await store(env).fetch("https://company/state");
  return normalize((await response.json()) as CompanyState);
}

async function writeState(env: Env, state: CompanyState): Promise<void> {
  await store(env).fetch("https://company/save", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(state),
  });
}

function present(state: CompanyState) {
  const office = officeSnapshot(state);
  return {
    ...state,
    office,
    today: office.day,
    remainMonthUsd: remainingMonthUsd(state),
  };
}

async function mailPostIfNeeded(env: Env, state: CompanyState, channelId: ChannelId): Promise<void> {
  const date = vnParts().day;
  const run = state.runs[runKey(channelId, date)];
  if (!run || (run.step !== "posted" && run.step !== "blocked")) return;
  if (run.step === "blocked" && !run.reports.post) return;
  const draft = buildPostMail(channelId, run, state.livePost);
  if (alreadyMailed(state, draft.key)) return;
  rememberMail(state, await sendMail(env, draft));
}

async function mailWeeklyIfNeeded(env: Env, state: CompanyState): Promise<void> {
  const weekOf = vnParts().day;
  const draft = buildWeeklyMail(state.weekly, weekOf);
  if (alreadyMailed(state, draft.key)) return;
  rememberMail(state, await sendMail(env, draft));
}

async function mailFinished(env: Env, state: CompanyState): Promise<void> {
  for (const channel of state.channels) {
    await mailPostIfNeeded(env, state, channel.id);
  }
  if (state.weeklyDoneDay === vnParts().day) await mailWeeklyIfNeeded(env, state);
}

async function tickAndSave(env: Env): Promise<CompanyState> {
  const state = await readState(env);
  if (!state.channels) {
    const fresh = freshState(env.LIVE_POST === "1");
    if (vnParts().hour >= 7) await runDailyLearning(fresh, vnParts().day);
    if (vnParts().hour >= 18) await prepareUsNews(fresh, vnParts().day, undefined, true);
    tickCompany(fresh);
    await mailFinished(env, fresh);
    await writeState(env, fresh);
    return fresh;
  }
  if (vnParts().hour >= 7) await runDailyLearning(state, vnParts().day);
  if (vnParts().hour >= 18) await prepareUsNews(state, vnParts().day, undefined, true);
  tickCompany(state);
  await mailFinished(env, state);
  await writeState(env, state);
  return state;
}

function closedMessage(_state: CompanyState): string | null {
  return null;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    if (url.pathname === "/" || url.pathname === "/dashboard") {
      return new Response(DASHBOARD_HTML, { headers: { "content-type": "text/html; charset=utf-8" } });
    }
    if (url.pathname === "/api/state" || (request.method === "POST" && url.pathname === "/api/tick")) {
      const state = await tickAndSave(env);
      return Response.json(present(state));
    }
    if (request.method === "POST" && url.pathname === "/api/run") {
      const body = (await request.json()) as { channelId?: string; forceFail?: "review" | "compare" };
      const channel = channelById(body.channelId ?? "");
      if (!channel) return Response.json({ error: "unknown channel" }, { status: 400 });
      const state = await readState(env);
      if (body.forceFail) {
        state.forceFail[channel.id] = body.forceFail;
        delete state.runs[runKey(channel.id, vnParts().day)];
        if (shiftOf(new Date(), state.previewOffice) !== "open") state.previewOffice = true;
        state.events = [{ at: new Date().toISOString(), channelId: channel.id, step: "review", message: body.forceFail === "review" ? "CEO thử Review chưa đạt. Dây chuyền sẽ trả về Create từng phòng." : "CEO thử Compare chưa đạt. Dây chuyền sẽ trả về Review từng phòng." }, ...state.events].slice(0, 80);
        await writeState(env, state);
        return Response.json(present(state));
      }
      const closed = closedMessage(state);
      if (closed) {
        state.events = [{ at: new Date().toISOString(), channelId: channel.id, step: "paused", message: closed }, ...state.events].slice(0, 80);
        await writeState(env, state);
        return Response.json(present(state));
      }
      if (channel.id === "american-data-daily") await prepareUsNews(state, vnParts().day, undefined, true);
      const next = runDay(state, channel.id as ChannelId, vnParts().day);
      await mailPostIfNeeded(env, next, channel.id as ChannelId);
      await writeState(env, next);
      return Response.json(present(next));
    }
    if (request.method === "POST" && url.pathname === "/api/agent") {
      const body = (await request.json()) as { agentId?: string };
      const state = await readState(env);
      const agent = state.agents.find((item) => item.id === body.agentId);
      if (!agent) return Response.json({ error: "unknown agent" }, { status: 400 });
      const closed = closedMessage(state);
      if (closed) {
        state.events = [{ at: new Date().toISOString(), channelId: agent.channelId, step: "paused", message: closed }, ...state.events].slice(0, 80);
        await writeState(env, state);
        return Response.json(present(state));
      }
      if (agent.channelId === "american-data-daily" && agent.role === "create") {
        await prepareUsNews(state, vnParts().day, undefined, true);
      }
      const next = runIndependent(state, agent.id, vnParts().day);
      if (agent.role === "post") await mailPostIfNeeded(env, next, agent.channelId);
      if (agent.role === "review-weekly" && next.channels.every((channel) => next.weekly[channel.id])) {
        next.weeklyDoneDay = vnParts().day;
        await mailWeeklyIfNeeded(env, next);
      }
      await writeState(env, next);
      return Response.json(present(next));
    }
    if (request.method === "POST" && url.pathname === "/api/chat") {
      const body = (await request.json()) as { agentId?: string; message?: string };
      const state = await readState(env);
      const agent = state.agents.find((item) => item.id === body.agentId);
      const message = (body.message ?? "").trim().slice(0, 400);
      if (!agent || !message) return Response.json({ error: "missing chat" }, { status: 400 });
      rememberChat(state, agent.id, "ceo", message);
      rememberChat(state, agent.id, "agent", replyToAgent(state, agent, message));
      await writeState(env, state);
      return Response.json(present(state));
    }
    if (request.method === "POST" && url.pathname === "/api/weekly") {
      const state = await readState(env);
      const closed = closedMessage(state);
      if (closed) {
        state.events = [{ at: new Date().toISOString(), channelId: "american-data-daily", step: "paused", message: closed }, ...state.events].slice(0, 80);
        await writeState(env, state);
        return Response.json(present(state));
      }
      const next = runWeeklyAll(state, vnParts().day);
      next.weeklyDoneDay = vnParts().day;
      await mailWeeklyIfNeeded(env, next);
      await writeState(env, next);
      return Response.json(present(next));
    }
    if (request.method === "POST" && url.pathname === "/api/preview") {
      const body = (await request.json()) as { preview?: boolean };
      const state = await readState(env);
      state.previewOffice = Boolean(body.preview);
      if (state.previewOffice) {
        if (vnParts().hour >= 7) await runDailyLearning(state, vnParts().day);
        if (vnParts().hour >= 18) await prepareUsNews(state, vnParts().day, undefined, true);
        tickCompany(state);
      }
      await mailFinished(env, state);
      await writeState(env, state);
      return Response.json(present(state));
    }
    if (request.method === "POST" && url.pathname === "/api/reset") {
      const fresh = freshState(env.LIVE_POST === "1");
      await writeState(env, fresh);
      return Response.json(present(fresh));
    }
    if (url.pathname === "/favicon.ico") {
      return new Response(null, { status: 204 });
    }
    if (request.method === "POST" && url.pathname === "/api/skills") {
      const state = await readState(env);
      await runDailyLearning(state, vnParts().day, true);
      await writeState(env, state);
      return Response.json(present(state));
    }
    if (request.method === "POST" && url.pathname === "/api/pause") {
      const body = (await request.json()) as { paused?: boolean };
      const state = await readState(env);
      state.paused = Boolean(body.paused);
      if (state.paused) {
        state.events = [{ at: new Date().toISOString(), channelId: "american-data-daily", step: "paused", message: "CEO đang pause. Vòng không chạy." }, ...state.events].slice(0, 80);
      }
      await writeState(env, state);
      return Response.json(present(state));
    }
    return new Response("not found", { status: 404 });
  },

};
