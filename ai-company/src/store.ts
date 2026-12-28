import { buildAgents, CHANNELS } from "./catalog.ts";
import { runKey } from "./loop.ts";
import { alreadyMailed, buildPostMail, buildWeeklyMail, rememberMail, sendMail, type MailEnv } from "./mail.ts";
import { officeSnapshot, tickCompany, vnParts } from "./office.ts";
import { emptyPayroll } from "./payroll.ts";
import type { CompanyState } from "./types.ts";

export function freshState(livePost = false, now = new Date()): CompanyState {
  const office = officeSnapshot(
    {
      paused: false,
      livePost,
      channels: CHANNELS,
      agents: buildAgents(),
      runs: {},
      weekly: {},
      events: [],
      forceFail: {},
      mails: [],
      payroll: emptyPayroll("1970-01-01"),
      office: { day: "", clock: "", shift: "closed", weekday: "", preview: false, lastTickMinute: "" },
      previewOffice: false,
      weeklyDoneDay: "",
    },
    now,
  );
  return {
    paused: false,
    livePost,
    channels: CHANNELS,
    agents: buildAgents(),
    runs: {},
    weekly: {},
    events: [],
    forceFail: {},
    mails: [],
    payroll: emptyPayroll(office.day),
    office,
    previewOffice: false,
    weeklyDoneDay: "",
  };
}

export class CompanyStore {
  ctx: DurableObjectState;
  env: { LIVE_POST?: string } & MailEnv;

  constructor(ctx: DurableObjectState, env: { LIVE_POST?: string } & MailEnv) {
    this.ctx = ctx;
    this.env = env;
  }

  async load(): Promise<CompanyState> {
    const saved = await this.ctx.storage.get<CompanyState>("state");
    if (saved) {
      saved.livePost = this.env.LIVE_POST === "1";
      saved.channels = CHANNELS;
      saved.agents = buildAgents();
      saved.mails = saved.mails ?? [];
      saved.previewOffice = Boolean(saved.previewOffice);
      saved.weeklyDoneDay = saved.weeklyDoneDay ?? "";
      if (!saved.payroll || !saved.office) {
        const fresh = freshState(saved.livePost);
        saved.payroll = saved.payroll ?? fresh.payroll;
        saved.office = saved.office ?? fresh.office;
      }
      return saved;
    }
    return freshState(this.env.LIVE_POST === "1");
  }

  async save(state: CompanyState): Promise<void> {
    await this.ctx.storage.put("state", state);
    const current = await this.ctx.storage.getAlarm();
    if (current == null) await this.ctx.storage.setAlarm(Date.now() + 60_000);
  }

  async alarm(): Promise<void> {
    const state = await this.load();
    tickCompany(state);
    const day = vnParts().day;
    for (const channel of state.channels) {
      const run = state.runs[runKey(channel.id, day)];
      if (!run || (run.step !== "posted" && run.step !== "blocked")) continue;
      if (run.step === "blocked" && !run.reports.post) continue;
      const draft = buildPostMail(channel.id, run, state.livePost);
      if (!alreadyMailed(state, draft.key)) rememberMail(state, await sendMail(this.env, draft));
    }
    if (state.weeklyDoneDay === day) {
      const draft = buildWeeklyMail(state.weekly, day);
      if (!alreadyMailed(state, draft.key)) rememberMail(state, await sendMail(this.env, draft));
    }
    await this.ctx.storage.put("state", state);
    await this.ctx.storage.setAlarm(Date.now() + 60_000);
  }

  async fetch(request: Request): Promise<Response> {
    const url = new URL(request.url);
    const state = await this.load();
    if (request.method === "GET" && url.pathname === "/state") {
      return Response.json(state);
    }
    if (request.method === "POST" && url.pathname === "/save") {
      const body = (await request.json()) as CompanyState;
      await this.save(body);
      return Response.json({ ok: true });
    }
    return new Response("not found", { status: 404 });
  }
}
