import { runDay, runWeeklyAll } from "./engine.ts";
import { usNewsReady } from "./usnews.ts";
import { refillIfNewDay } from "./payroll.ts";
import type { ChannelId, CompanyState, OfficeState, Shift } from "./types.ts";

export const OFFICE_TZ = "Asia/Ho_Chi_Minh";
export const SHIFT_START_HOUR = 7;
export const SHIFT_END_HOUR = 19;
export const MORNING_CHANNELS: ChannelId[] = ["be-vui-english", "hieu-iot"];
export const EVENING_CHANNELS: ChannelId[] = ["american-data-daily"];

export function vnParts(now = new Date()): { day: string; clock: string; hour: number; minute: number; weekday: string; month: string } {
  const day = new Intl.DateTimeFormat("en-CA", {
    timeZone: OFFICE_TZ,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(now);
  const clock = new Intl.DateTimeFormat("en-GB", {
    timeZone: OFFICE_TZ,
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).format(now);
  const weekday = new Intl.DateTimeFormat("vi-VN", { timeZone: OFFICE_TZ, weekday: "long" }).format(now);
  const [hour, minute] = clock.split(":").map(Number);
  return { day, clock, hour, minute, weekday, month: day.slice(0, 7) };
}

export function shiftOf(now = new Date(), preview = false): Shift {
  if (preview) return "open";
  const { hour } = vnParts(now);
  if (hour < SHIFT_START_HOUR) return "before";
  if (hour >= SHIFT_END_HOUR) return "closed";
  return "open";
}

export function dueChannels(now = new Date()): ChannelId[] {
  const { hour } = vnParts(now);
  const due: ChannelId[] = [];
  if (hour >= 8) due.push(...MORNING_CHANNELS);
  if (hour >= 18) due.push(...EVENING_CHANNELS);
  return due;
}

export function officeSnapshot(state: CompanyState, now = new Date()): OfficeState {
  const parts = vnParts(now);
  return {
    day: parts.day,
    clock: parts.clock,
    shift: shiftOf(now, state.previewOffice),
    weekday: parts.weekday,
    preview: Boolean(state.previewOffice),
    lastTickMinute: state.office?.lastTickMinute ?? "",
  };
}

export function tickCompany(state: CompanyState, now = new Date()): CompanyState {
  const parts = vnParts(now);
  refillIfNewDay(state, parts.day);
  state.office = officeSnapshot(state, now);
  const minuteKey = `${parts.day} ${parts.clock}`;
  if (state.paused) {
    state.office.lastTickMinute = minuteKey;
    return state;
  }
  state.scheduleDone = state.scheduleDone ?? {};
  for (const channelId of dueChannels(now)) {
    if (state.scheduleDone[channelId] === parts.day) continue;
    if (channelId === "american-data-daily" && !usNewsReady(state, parts.day)) continue;
    runDay(state, channelId, parts.day);
    if (channelId === "american-data-daily" && state.runs[`${channelId}:${parts.day}`]?.step !== "posted") continue;
    state.scheduleDone[channelId] = parts.day;
  }
  if (parts.hour >= 18 && state.weeklyDoneDay !== parts.day && vnParts(now).weekday.toLowerCase().includes("chủ nhật")) {
    runWeeklyAll(state, parts.day);
    state.weeklyDoneDay = parts.day;
  }
  state.office = officeSnapshot(state, now);
  state.office.lastTickMinute = minuteKey;
  return state;
}
