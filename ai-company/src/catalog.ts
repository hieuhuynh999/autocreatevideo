import type { AgentRole, AgentSeat, Channel, ChannelId } from "./types.ts";

export const CHANNELS: Channel[] = [
  {
    id: "american-data-daily",
    name: "AMERICAN DATA DAILY",
    handle: "@AMERICANDATADAILY",
    language: "en-US",
    pipeline: "us-daily",
    niche: "U.S. news and public data",
    youtubeId: "UCE056WfiFMV6k4N5irnIDnA",
    genre: "Tin tức và số liệu Mỹ",
    researchQuery: "United States news today",
  },
  {
    id: "be-vui-english",
    name: "Bé Vui English",
    handle: "@BeVuiEnglish",
    language: "en",
    pipeline: "cartoon",
    niche: "English for children",
    youtubeId: "UCaPmY_-r53SO7qrmvAPlr4g",
    genre: "Tiếng Anh cho trẻ em",
    researchQuery: "toddler English songs shorts",
  },
  {
    id: "hieu-iot",
    name: "Hiếu IoT",
    handle: "@hieuiot",
    language: "vi",
    pipeline: "hieu-iot",
    niche: "IoT lessons",
    youtubeId: "UC0pADHlLG9O7N79EIcpKAkQ",
    genre: "Bài học IoT",
    researchQuery: "ESP32 Arduino IoT lesson",
  },
];

const ROLE_META: Record<
  AgentRole,
  { name: string; room: string; personality: string[]; mission: string }
> = {
  create: {
    name: "Create",
    room: "Phòng Create",
    personality: ["curious", "fast", "source-first"],
    mission: "Chọn chủ đề, viết kịch bản, gọi workflow tạo video của kênh.",
  },
  review: {
    name: "Review",
    room: "Phòng Review",
    personality: ["strict", "precise", "calm"],
    mission: "Soát chất lượng. Chưa đạt thì trả về Create.",
  },
  compare: {
    name: "Compare",
    room: "Phòng Compare",
    personality: ["competitive", "observant", "plain-spoken"],
    mission: "So video với đối thủ cùng niche. Chưa đạt thì trả về Review.",
  },
  post: {
    name: "Post",
    room: "Phòng Post",
    personality: ["careful", "formal", "gatekeeper"],
    mission: "Chỉ nhận hàng đã qua Review và Compare. Đăng khi đủ quyền.",
  },
  "review-weekly": {
    name: "Review Weekly",
    room: "Phòng Review Weekly",
    personality: ["strategic", "patient", "evidence-based"],
    mission: "Mỗi tuần đánh giá kênh và giao hướng tuần sau cho Create.",
  },
};

export function agentId(channelId: ChannelId, role: AgentRole): string {
  return `${channelId}.${role}`;
}

export function buildAgents(): AgentSeat[] {
  const roles = Object.keys(ROLE_META) as AgentRole[];
  return CHANNELS.flatMap((channel) =>
    roles.map((role) => ({
      id: agentId(channel.id, role),
      channelId: channel.id,
      role,
      version: "1.0.0",
      ...ROLE_META[role],
    })),
  );
}

export function channelById(id: string): Channel | undefined {
  return CHANNELS.find((channel) => channel.id === id);
}
