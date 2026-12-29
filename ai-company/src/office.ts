import { CHANNELS } from "./catalog.ts";
import { runOneStep, runWeeklyAll } from "./engine.ts";
import { refillIfNewDay } from "./payroll.ts";
import type { CompanyState, OfficeState, Shift } from "./types.ts";

export const OFFICE_TZ = "Asia/Ho_Chi_Minh";
export const SHIFT_START_HOUR = 8;
export const SHIFT_END_HOUR = 17;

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
  if (state.office.shift !== "open") {
    state.office.lastTickMinute = minuteKey;
    return state;
  }
  if (state.office.lastTickMinute === minuteKey && !state.previewOffice) {
    return state;
  }
  for (const channel of CHANNELS) {
    if (state.soloHold?.[channel.id]) continue;
    runOneStep(state, channel.id, parts.day);
  }
  if ((parts.hour > 16 || (parts.hour === 16 && parts.minute >= 0)) && state.weeklyDoneDay !== parts.day && parts.hour < SHIFT_END_HOUR) {
    runWeeklyAll(state, parts.day);
    state.weeklyDoneDay = parts.day;
  }
  state.office = officeSnapshot(state, now);
  state.office.lastTickMinute = minuteKey;
  return state;
}
