import { buildAgents, CHANNELS } from "./catalog.ts";
import { refreshProgress, standingOf } from "./goals.ts";
import { runKey } from "./loop.ts";
import { alreadyMailed, buildPostMail, buildWeeklyMail, rememberMail, sendMail, type MailEnv } from "./mail.ts";
import { officeSnapshot, tickCompany, vnParts } from "./office.ts";
import { emptyPayroll } from "./payroll.ts";
import { updateSkillsIfNeeded } from "./research.ts";
import { prepareUsNews } from "./usnews.ts";
import { ensureMinds } from "./mind.ts";
import { ensureSkillBooks, seedSkillBooks } from "./skills.ts";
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
      skills: seedSkillBooks(),
      skillDay: "",
      research: {},
      progress: {},
      standing: {
        status: "working",
        summary: "Đang cập nhật skill mỗi ngày để đạt mục tiêu kênh.",
        rewardNote: "Khi đạt mục tiêu, CEO sẽ xét thưởng.",
        riskNote: "Nếu không đạt mục tiêu, khả năng công ty sẽ giải thể.",
        deadline: "2027-01-21",
      },
      minds: {},
      lastIndependent: null,
      soloHold: {},
      inbox: {},
      morningTasks: {},
      scheduleDone: {},
      chats: {},
      dayNews: null,
    },
    now,
  );
  const state: CompanyState = {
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
    skills: seedSkillBooks(),
    skillDay: "",
    research: {},
      progress: {},
      minds: {},
      lastIndependent: null,
      soloHold: {},
      inbox: {},
      morningTasks: {},
      scheduleDone: {},
      chats: {},
      dayNews: null,
      standing: standingOf(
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
        payroll: emptyPayroll(office.day),
        office,
        previewOffice: false,
        weeklyDoneDay: "",
        skills: seedSkillBooks(),
        skillDay: "",
        research: {},
        progress: {},
        minds: {},
        lastIndependent: null,
        soloHold: {},
        inbox: {},
        morningTasks: {},
        scheduleDone: {},
        chats: {},
        dayNews: null,
        standing: {
          status: "working",
          summary: "",
          rewardNote: "",
          riskNote: "",
          deadline: "2027-01-21",
        },
      },
      office.day,
    ),
  };
  return state;
}

export function hydrateState(state: CompanyState): CompanyState {
  state.mails = state.mails ?? [];
  state.previewOffice = Boolean(state.previewOffice);
  state.weeklyDoneDay = state.weeklyDoneDay ?? "";
  state.skillDay = state.skillDay ?? "";
  state.research = state.research ?? {};
  state.progress = state.progress ?? {};
  ensureSkillBooks(state);
  ensureMinds(state);
  state.lastIndependent = state.lastIndependent ?? null;
  state.soloHold = state.soloHold ?? {};
  state.inbox = state.inbox ?? {};
  state.scheduleDone = state.scheduleDone ?? {};
  state.chats = state.chats ?? {};
  state.morningTasks = state.morningTasks ?? {};
  state.dayNews = state.dayNews ?? null;
  if (!state.standing) state.standing = standingOf(state, state.office?.day || "");
  return state;
}

export async function runDailyLearning(state: CompanyState, day: string, force = false): Promise<CompanyState> {
  hydrateState(state);
  const lastAttempt = Object.values(state.research)[0]?.at;
  const recentlyTried = lastAttempt ? Date.now() - Date.parse(lastAttempt) < 10 * 60 * 1000 : false;
  const skillsReady = state.skillDay === day;
  if (force || !skillsReady) {
    if (force || !recentlyTried) await updateSkillsIfNeeded(state, day, undefined, force);
  }
  const progressReady = CHANNELS.every((channel) => state.progress[channel.id]?.day === day);
  if (force || !progressReady) await refreshProgress(state, day);
  return state;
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
      hydrateState(saved);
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
    const day = vnParts().day;
    if (vnParts().hour >= 7) await runDailyLearning(state, day);
    if (vnParts().hour >= 18) await prepareUsNews(state, day, undefined, true);
    tickCompany(state);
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
