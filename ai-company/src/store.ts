import { buildAgents, CHANNELS } from "./catalog.ts";
import type { CompanyState } from "./types.ts";

export function freshState(livePost = false): CompanyState {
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
