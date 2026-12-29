import { channelById } from "./catalog.ts";
import type { AgentSeat, CompanyState } from "./types.ts";

export function replyToAgent(state: CompanyState, agent: AgentSeat, message: string): string {
  const channel = channelById(agent.channelId);
  const book = state.skills?.[agent.id];
  const inbox = state.inbox?.[agent.id];
  const mind = state.minds?.[agent.id];
  const when =
    agent.channelId === "american-data-daily"
      ? "18:00 giờ Việt Nam, lúc sáng bên Mỹ, làm video tin tức Mỹ trong ngày"
      : "07:00 cập nhật skill, 08:00 giờ Việt Nam làm video rồi đăng";
  const input = inbox
    ? `Input đang giữ từ ${inbox.fromAgentId}: ${inbox.title || inbox.note}.`
    : agent.role === "create" && agent.channelId === "american-data-daily"
      ? state.dayNews?.ok
        ? `Tôi lấy tin mới nhất hôm nay trước khi làm video: ${state.dayNews.source}: ${state.dayNews.title}.`
        : "Tôi chờ lấy tin mới nhất hôm nay rồi mới làm video."
      : agent.role === "create"
        ? "Tôi nhận skill sáng nay và hướng tuần."
        : "Tôi chưa nhận output từ phòng trước.";
  const skill = book?.lastFinding ? `Skill ${book.level}: ${book.lastFinding}.` : "Skill hôm nay chưa cập nhật.";
  const news =
    agent.channelId === "american-data-daily"
      ? state.dayNews?.ok
        ? `Tin làm video hôm nay: ${state.dayNews.source}: ${state.dayNews.title}.`
        : "Chưa chọn tin làm video. Tôi lấy tin mới nhất trong ngày trước, rồi mới làm video."
      : "";
  const last = mind?.memory.lastDecision ? `Việc gần nhất: ${mind.memory.lastDecision}` : "Hôm nay tôi chưa chạy việc.";
  const asked = message.trim().slice(0, 400);
  return [
    `${agent.name}, ${agent.room}, kênh ${channel?.name ?? agent.channelId}.`,
    agent.mission,
    `Lịch của tôi: ${when}. 07:00 tôi cập nhật skill. Post trên web này ghi nhận, chưa upload YouTube.`,
    input,
    news,
    skill,
    last,
    asked ? `Bạn hỏi: ${asked}` : "",
  ]
    .filter(Boolean)
    .join(" ");
}

export function rememberChat(state: CompanyState, agentId: string, from: "ceo" | "agent", text: string): void {
  state.chats = state.chats ?? {};
  const line = { from, text, at: new Date().toISOString() };
  state.chats[agentId] = [...(state.chats[agentId] ?? []), line].slice(-20);
}
