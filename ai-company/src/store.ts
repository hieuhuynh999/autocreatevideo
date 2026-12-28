import { buildAgents, CHANNELS } from "./catalog.ts";
import { officeSnapshot } from "./office.ts";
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
  env: { LIVE_POST?: string };

  constructor(ctx: DurableObjectState, env: { LIVE_POST?: string }) {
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
