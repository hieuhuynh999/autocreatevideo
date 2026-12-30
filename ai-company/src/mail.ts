import { channelById, CHANNELS } from "./catalog.ts";
import type { ChannelId, CompanyState, DayRun, MailRecord, WeeklyBrief } from "./types.ts";

export const MAIL_TO = "huynhtronghieuiuh@gmail.com";

export interface MailEnv {
  MAIL_APP_PASSWORD?: string;
  MAIL_FROM?: string;
  MAIL_TO?: string;
}

export interface MailDraft {
  kind: MailRecord["kind"];
  channelId: ChannelId | "all";
  key: string;
  subject: string;
  body: string;
}

export function postMailKey(channelId: ChannelId, date: string): string {
  return `post:${channelId}:${date}`;
}

export function weeklyMailKey(weekOf: string): string {
  return `weekly:${weekOf}`;
}

export function alreadyMailed(state: CompanyState, key: string): boolean {
  return (state.mails ?? []).some((item) => item.key === key && item.ok);
}

export function replaceMail(state: CompanyState, record: MailRecord): void {
  state.mails = [record, ...(state.mails ?? []).filter((item) => item.key !== record.key)].slice(0, 40);
}

export function buildPostMail(channelId: ChannelId, run: DayRun, livePost: boolean): MailDraft {
  const channel = channelById(channelId);
  const name = channel?.name ?? channelId;
  const posted = run.step === "posted";
  const lines = [
    `Kênh: ${name} (${channel?.handle ?? channelId})`,
    `Ngày New York: ${run.date}`,
    `Kết quả Post: ${posted ? "ĐÃ NHẬN HÀNG" : "CHƯA ĐĂNG ĐƯỢC"}`,
    `Live Post: ${livePost ? "bật" : "tắt, bản xem thử không upload YouTube"}`,
    "",
    `Tiêu đề: ${run.artifact?.title ?? "chưa có"}`,
    `Hook: ${run.artifact?.hook ?? "chưa có"}`,
    `Nguồn: ${run.artifact?.source ?? "chưa có"}`,
    `Artifact: ${run.artifact?.id ?? "chưa có"}`,
    `Lần Create: ${run.attempts}`,
    "",
    `Review: ${run.reports.review?.summary ?? "chưa có"}`,
    `Compare: ${run.reports.compare?.summary ?? "chưa có"}`,
    `Post: ${run.reports.post?.summary ?? run.blockedReason ?? "chưa có"}`,
  ];
  return {
    kind: "post",
    channelId,
    key: postMailKey(channelId, run.date),
    subject: `[ĐĂNG] ${name} · ${run.date}`,
    body: lines.join("\n"),
  };
}

export function buildWeeklyMail(weekly: Record<string, WeeklyBrief>, weekOf: string): MailDraft {
  const lines = [`Review Weekly tuần ${weekOf}`, ""];
  for (const channel of CHANNELS) {
    const brief = weekly[channel.id];
    lines.push(`## ${channel.name}`);
    if (!brief) {
      lines.push("Chưa có bản review tuần.", "");
      continue;
    }
    lines.push(brief.summary);
    for (const item of brief.nextDirection) lines.push(`- ${item}`);
    lines.push("");
  }
  return {
    kind: "weekly",
    channelId: "all",
    key: weeklyMailKey(weekOf),
    subject: `[TUẦN] Review Weekly · 3 kênh · ${weekOf}`,
    body: lines.join("\n").trim() + "\n",
  };
}

function encodeSubject(subject: string): string {
  const bytes = new TextEncoder().encode(subject);
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return `=?UTF-8?B?${btoa(binary)}?=`;
}

function dotStuff(text: string): string {
  return text.replace(/\r?\n/g, "\r\n").replace(/^\./gm, "..").replace(/\r\n\./g, "\r\n..");
}

class SmtpSession {
  reader: ReadableStreamDefaultReader<Uint8Array>;
  writer: WritableStreamDefaultWriter<Uint8Array>;
  decoder = new TextDecoder();
  encoder = new TextEncoder();
  buffer = "";

  constructor(socket: { readable: ReadableStream<Uint8Array>; writable: WritableStream<Uint8Array> }) {
    this.reader = socket.readable.getReader();
    this.writer = socket.writable.getWriter();
  }

  async read(): Promise<string> {
    for (;;) {
      const lines = this.buffer.split("\r\n").filter(Boolean);
      const last = lines[lines.length - 1];
      if (last && /^\d{3} /.test(last)) {
        const out = this.buffer;
        this.buffer = "";
        return out;
      }
      const { value, done } = await this.reader.read();
      if (done) break;
      this.buffer += this.decoder.decode(value, { stream: true });
    }
    throw new Error("SMTP đóng kết nối trước khi trả lời xong.");
  }

  async cmd(command: string, expected: number): Promise<string> {
    await this.writer.write(this.encoder.encode(`${command}\r\n`));
    const reply = await this.read();
    if (!reply.startsWith(String(expected))) {
      throw new Error(`SMTP ${expected} nhưng nhận: ${reply.trim()}`);
    }
    return reply;
  }

  release(): void {
    this.reader.releaseLock();
    this.writer.releaseLock();
  }
}

export async function sendMail(env: MailEnv, draft: MailDraft): Promise<MailRecord> {
  const to = (env.MAIL_TO || MAIL_TO).trim();
  const from = (env.MAIL_FROM || MAIL_TO).trim();
  const password = (env.MAIL_APP_PASSWORD || "").replace(/\s+/g, "");
  const base: Omit<MailRecord, "ok" | "detail"> = {
    key: draft.key,
    kind: draft.kind,
    channelId: draft.channelId,
    to,
    subject: draft.subject,
    at: new Date().toISOString(),
  };
  if (!password) {
    return { ...base, ok: false, detail: "Chưa gửi mail: Worker chưa có MAIL_APP_PASSWORD." };
  }

  const { connect } = await import("cloudflare:sockets");
  const socket = connect(
    { hostname: "smtp.gmail.com", port: 465 },
    { secureTransport: "on", allowHalfOpen: false },
  );
  const smtp = new SmtpSession(socket);
  try {
    const greeting = await smtp.read();
    if (!greeting.startsWith("220")) throw new Error(`SMTP chào không hợp lệ: ${greeting.trim()}`);
    await smtp.cmd("EHLO youtube-ai-company", 250);
    await smtp.cmd("AUTH LOGIN", 334);
    await smtp.cmd(btoa(from), 334);
    await smtp.cmd(btoa(password), 235);
    await smtp.cmd(`MAIL FROM:<${from}>`, 250);
    await smtp.cmd(`RCPT TO:<${to}>`, 250);
    await smtp.cmd("DATA", 354);
    const message = [
      `From: ${from}`,
      `To: ${to}`,
      `Subject: ${encodeSubject(draft.subject)}`,
      "MIME-Version: 1.0",
      'Content-Type: text/plain; charset="UTF-8"',
      "Content-Transfer-Encoding: 8bit",
      "",
      draft.body,
    ].join("\r\n");
    await smtp.cmd(`${dotStuff(message)}\r\n.`, 250);
    await smtp.cmd("QUIT", 221);
    return { ...base, ok: true, detail: `Đã gửi mail tới ${to}` };
  } catch (error) {
    const detail = error instanceof Error ? error.message : "Gửi mail thất bại.";
    return { ...base, ok: false, detail };
  } finally {
    try {
      smtp.release();
    } catch {
      // Socket may already be closed after a failed handshake.
    }
    try {
      socket.close();
    } catch {
      // Ignore close errors after the SMTP session ends.
    }
  }
}

export function rememberMail(state: CompanyState, record: MailRecord): void {
  replaceMail(state, record);
}
