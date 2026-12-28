import { channelById } from "./catalog.ts";
import { DASHBOARD_HTML } from "./dashboard.ts";
import { runDay, runWeeklyAll, todayNy } from "./engine.ts";
import { runKey } from "./loop.ts";
import {
  alreadyMailed,
  buildPostMail,
  buildWeeklyMail,
  rememberMail,
  sendMail,
  type MailEnv,
} from "./mail.ts";
import { CompanyStore, freshState } from "./store.ts";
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
  state.mails = state.mails ?? [];
  return state;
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

function withToday(state: CompanyState) {
  return { ...state, today: todayNy() };
}

async function mailPostIfNeeded(env: Env, state: CompanyState, channelId: ChannelId): Promise<void> {
  const date = todayNy();
  const run = state.runs[runKey(channelId, date)];
  if (!run || (run.step !== "posted" && run.step !== "blocked")) return;
  if (run.step === "blocked" && !run.reports.post) return;
  const draft = buildPostMail(channelId, run, state.livePost);
  if (alreadyMailed(state, draft.key)) return;
  rememberMail(state, await sendMail(env, draft));
}

async function mailWeeklyIfNeeded(env: Env, state: CompanyState): Promise<void> {
  const weekOf = todayNy();
  const draft = buildWeeklyMail(state.weekly, weekOf);
  if (alreadyMailed(state, draft.key)) return;
  rememberMail(state, await sendMail(env, draft));
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    if (url.pathname === "/" || url.pathname === "/dashboard") {
      return new Response(DASHBOARD_HTML, { headers: { "content-type": "text/html; charset=utf-8" } });
    }
    if (url.pathname === "/api/state") {
      const state = await readState(env);
      if (!state.channels) {
        const fresh = freshState(env.LIVE_POST === "1");
        await writeState(env, fresh);
        return Response.json(withToday(fresh));
      }
      return Response.json(withToday(state));
    }
    if (request.method === "POST" && url.pathname === "/api/run") {
      const body = (await request.json()) as { channelId?: string; forceFail?: "review" | "compare" };
      const channel = channelById(body.channelId ?? "");
      if (!channel) return Response.json({ error: "unknown channel" }, { status: 400 });
      const state = await readState(env);
      if (body.forceFail) state.forceFail[channel.id] = body.forceFail;
      const next = runDay(state, channel.id as ChannelId);
      await mailPostIfNeeded(env, next, channel.id as ChannelId);
      await writeState(env, next);
      return Response.json(withToday(next));
    }
    if (request.method === "POST" && url.pathname === "/api/weekly") {
      const state = await readState(env);
      const next = runWeeklyAll(state);
      await mailWeeklyIfNeeded(env, next);
      await writeState(env, next);
      return Response.json(withToday(next));
    }
    if (request.method === "POST" && url.pathname === "/api/reset") {
      const fresh = freshState(env.LIVE_POST === "1");
      await writeState(env, fresh);
      return Response.json(withToday(fresh));
    }
    if (url.pathname === "/favicon.ico") {
      return new Response(null, { status: 204 });
    }
    if (request.method === "POST" && url.pathname === "/api/pause") {
      const body = (await request.json()) as { paused?: boolean };
      const state = await readState(env);
      state.paused = Boolean(body.paused);
      if (state.paused) {
        state.events = [{ at: new Date().toISOString(), channelId: "american-data-daily", step: "paused", message: "CEO đang pause. Vòng không chạy." }, ...state.events].slice(0, 80);
      }
      await writeState(env, state);
      return Response.json(withToday(state));
    }
    return new Response("not found", { status: 404 });
  },
};
