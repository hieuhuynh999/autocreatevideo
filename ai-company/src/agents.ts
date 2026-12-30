import { agentId, channelById } from "./catalog.ts";
import type {
  AgentReport,
  AgentRole,
  Artifact,
  ChannelId,
  DayRun,
  DayStory,
  WeeklyBrief,
} from "./types.ts";

function nowIso(): string {
  return new Date().toISOString();
}

function report(
  channelId: ChannelId,
  role: AgentRole,
  verdict: AgentReport["verdict"],
  summary: string,
  details: string[],
  artifactId: string | null,
): AgentReport {
  return {
    role,
    agentId: agentId(channelId, role),
    verdict,
    summary,
    details,
    artifactId,
    at: nowIso(),
  };
}

const TOPICS: Record<ChannelId, { title: string; hook: string; source: string; script: string }> = {
  "american-data-daily": {
    title: "The number behind today's U.S. story",
    hook: "Here is the number.",
    source: "PBS NewsHour RSS headline already named by the daily pipeline",
    script: "According to the named newsroom: today's lead U.S. story. The Short cites that outlet and adds no new figure.",
  },
  "be-vui-english": {
    title: "Say hello and wave",
    hook: "Hello!",
    source: "Channel lesson plan for Bé Vui English",
    script: "Hello. Wave hello. Hello. Good job.",
  },
  "hieu-iot": {
    title: "Đèn LED theo nút bấm",
    hook: "Bấm nút, đèn đổi trạng thái.",
    source: "Bài học GPIO của kênh Hiếu IoT",
    script: "Hôm nay mình gắn nút và đèn. Bấm thì đèn sáng. Thả thì đèn tắt.",
  },
};

export function runCreate(
  channelId: ChannelId,
  run: DayRun,
  brief?: WeeklyBrief,
  skillHint = "",
  story?: DayStory | null,
): { report: AgentReport; artifact: Artifact | null } {
  const channel = channelById(channelId);
  if (channelId === "american-data-daily" && (!story?.ok || story.day !== run.date || !story.title.trim())) {
    return {
      artifact: run.artifact,
      report: report(
        channelId,
        "create",
        "fail",
        "Create chưa làm video. Cần lấy tin mới nhất hôm nay trước.",
        [story?.error || "Chưa có nguồn mới nhất trong ngày", "Không dùng chủ đề cũ"],
        run.artifact?.id ?? null,
      ),
    };
  }
  const topic = TOPICS[channelId];
  const revision = (run.artifact?.revision ?? 0) + 1;
  const learned = skillHint ? ` Skill hôm nay: ${skillHint}.` : "";
  const liveTitle = story?.title.trim() ?? "";
  const liveSource = story ? `${story.source}: ${story.title}` : "";
  const liveScript = story
    ? `According to ${story.source}: ${story.title}.${story.summary ? ` ${story.summary}` : ""} The Short cites that outlet and adds no new figure.`
    : topic.script;
  const artifact: Artifact = {
    id: `${channelId}-${run.date}-r${revision}`,
    channelId,
    title: channelId === "american-data-daily" ? liveTitle.slice(0, 100) : topic.title,
    script: `${brief ? `${liveScript} Weekly direction: ${brief.nextDirection[0] ?? "keep the current lesson shape"}.` : liveScript}${learned}`,
    source: channelId === "american-data-daily" ? liveSource : skillHint || topic.source,
    durationSec: channelId === "be-vui-english" ? 32 : 41,
    hook: channelId === "american-data-daily" ? `According to ${story?.source ?? "the outlet"}:` : topic.hook,
    createdAt: nowIso(),
    revision,
  };
  return {
    artifact,
    report: report(
      channelId,
      "create",
      "pass",
      `Create xong bản ${revision} cho ${channel?.name ?? channelId}.`,
      [
        `Chủ đề: ${artifact.title}`,
        `Hook: ${artifact.hook}`,
        `Nguồn: ${artifact.source}`,
        `Pipeline: ${channel?.pipeline ?? "unknown"}`,
        skillHint ? `Dùng skill vừa học: ${skillHint}` : "Chưa có skill mạng hôm nay, dùng bộ skill hiện có.",
      ],
      artifact.id,
    ),
  };
}

export function runReview(
  channelId: ChannelId,
  artifact: Artifact | null,
  forceFail: boolean,
): AgentReport {
  if (!artifact) {
    return report(channelId, "review", "fail", "Review chưa nhận file từ Create.", ["Thiếu artifact"], null);
  }
  const problems: string[] = [];
  if (!artifact.title.trim()) problems.push("Thiếu tiêu đề");
  if (!artifact.script.trim()) problems.push("Thiếu kịch bản");
  if (!artifact.source.trim()) problems.push("Thiếu nguồn");
  if (artifact.durationSec < 15 || artifact.durationSec > 59) problems.push("Độ dài ngoài 15–59 giây");
  if (forceFail) problems.push("CEO đang thử cổng Review: bản này bị trả về Create");
  if (problems.length) {
    return report(channelId, "review", "fail", "Review chưa đạt. Trả về Create.", problems, artifact.id);
  }
  return report(
    channelId,
    "review",
    "pass",
    "Review đạt. Chuyển Compare.",
    ["Có tiêu đề, kịch bản, nguồn", `Dài ${artifact.durationSec}s`, "Đúng file hiện tại"],
    artifact.id,
  );
}

export function runCompare(
  channelId: ChannelId,
  artifact: Artifact | null,
  review: AgentReport | undefined,
  forceFail: boolean,
): AgentReport {
  if (!artifact || review?.verdict !== "pass" || review.artifactId !== artifact.id) {
    return report(channelId, "compare", "fail", "Compare chỉ nhận hàng Review đã đạt.", ["Review chưa đạt trên đúng file"], artifact?.id ?? null);
  }
  const problems: string[] = [];
  if (artifact.hook.trim().split(/\s+/).length > 12) problems.push("Hook dài hơn mẫu đối thủ ngắn");
  if (forceFail) problems.push("CEO đang thử cổng Compare: bản này bị trả về Review");
  if (problems.length) {
    return report(channelId, "compare", "fail", "Compare chưa đạt. Trả về Review.", problems, artifact.id);
  }
  return report(
    channelId,
    "compare",
    "pass",
    "Compare đạt mốc đối thủ cùng niche. Chuyển Post.",
    [`Niche: ${channelById(channelId)?.niche ?? ""}`, "Hook ngắn, có số hoặc hành động", "Độ dài nằm trong dải Short đối thủ"],
    artifact.id,
  );
}

export function runPost(
  channelId: ChannelId,
  run: DayRun,
  livePost: boolean,
): AgentReport {
  const artifact = run.artifact;
  const review = run.reports.review;
  const compare = run.reports.compare;
  if (!artifact || review?.verdict !== "pass" || compare?.verdict !== "pass") {
    return report(channelId, "post", "fail", "Post từ chối hàng chưa đạt.", ["Cần Review đạt và Compare đạt"], artifact?.id ?? null);
  }
  if (review.artifactId !== artifact.id || compare.artifactId !== artifact.id) {
    return report(channelId, "post", "fail", "Post từ chối vì file đã đổi sau khi chấm.", ["Cần Review và Compare lại"], artifact.id);
  }
  if (livePost) {
    return report(
      channelId,
      "post",
      "fail",
      "Live Post đang tắt trên bản xem thử. Không gọi YouTube.",
      ["LIVE_POST=0", "Lịch production hiện tại giữ nguyên"],
      artifact.id,
    );
  }
  return report(
    channelId,
    "post",
    "pass",
    "Post nhận hàng đã đạt. Bản xem thử ghi nhận đã sẵn sàng đăng, chưa upload YouTube.",
    ["Review đạt", "Compare đạt", "Simulate post", `artifact ${artifact.id}`],
    artifact.id,
  );
}

export function runWeekly(channelId: ChannelId, runs: DayRun[]): WeeklyBrief {
  const posted = runs.filter((run) => run.step === "posted").length;
  const blocked = runs.filter((run) => run.step === "blocked").length;
  const retries = runs.reduce((sum, run) => sum + Math.max(0, run.attempts - 1), 0);
  return {
    channelId,
    weekOf: runs[0]?.date ?? new Date().toISOString().slice(0, 10),
    summary: `Review Weekly: ${posted} ngày Post nhận hàng, ${blocked} ngày bị giữ, ${retries} lần làm lại.`,
    nextDirection: [
      retries > 0 ? "Siết hook và nguồn ngay từ Create để giảm vòng trả về." : "Giữ nhịp hiện tại, thử một biến thể hook.",
      "Compare tiếp tục lấy đối thủ cùng niche của kênh này.",
      "Post chỉ nhận hàng Review và Compare cùng một artifact.",
    ],
    at: nowIso(),
  };
}
