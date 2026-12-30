import { agentId, CHANNELS } from "./catalog.ts";
import type { AgentRole, AgentWallet, ChannelId, CompanyState, Payroll } from "./types.ts";

export const MONTHLY_USD = 20;
export const DAYS_IN_PLAN = 30;
export const TOKENS_PER_USD = 2_000_000;

const ROLE_SHARE: Record<AgentRole, number> = {
  create: 0.35,
  review: 0.2,
  compare: 0.2,
  post: 0.1,
  "review-weekly": 0.15,
};

export const STEP_COST: Record<AgentRole, number> = {
  create: 40_000,
  review: 15_000,
  compare: 15_000,
  post: 8_000,
  "review-weekly": 25_000,
};

export function dailyCompanyUsd(): number {
  return MONTHLY_USD / DAYS_IN_PLAN;
}

export function dailyChannelUsd(): number {
  return dailyCompanyUsd() / CHANNELS.length;
}

export function salaryUsd(role: AgentRole): number {
  return dailyChannelUsd() * ROLE_SHARE[role];
}

export function salaryTokens(role: AgentRole): number {
  return Math.floor(salaryUsd(role) * TOKENS_PER_USD);
}

export function emptyPayroll(day: string, month = day.slice(0, 7)): Payroll {
  const wallets: Record<string, AgentWallet> = {};
  for (const channel of CHANNELS) {
    for (const role of Object.keys(ROLE_SHARE) as AgentRole[]) {
      const id = agentId(channel.id, role);
      wallets[id] = {
        agentId: id,
        channelId: channel.id,
        role,
        salaryTokens: salaryTokens(role),
        usedTokens: 0,
        salaryUsd: salaryUsd(role),
        usedUsd: 0,
      };
    }
  }
  return {
    month,
    day,
    monthlyUsd: MONTHLY_USD,
    daysInPlan: DAYS_IN_PLAN,
    tokensPerUsd: TOKENS_PER_USD,
    spentUsdMonth: 0,
    wallets,
  };
}

export function refillIfNewDay(state: CompanyState, day: string): void {
  const month = day.slice(0, 7);
  if (!state.payroll || state.payroll.day !== day) {
    const spent = state.payroll?.month === month ? state.payroll.spentUsdMonth : 0;
    state.payroll = emptyPayroll(day, month);
    state.payroll.spentUsdMonth = spent;
  }
}

export function walletOf(state: CompanyState, channelId: ChannelId, role: AgentRole): AgentWallet {
  return state.payroll.wallets[agentId(channelId, role)];
}

export function canSpend(state: CompanyState, channelId: ChannelId, role: AgentRole): boolean {
  const wallet = walletOf(state, channelId, role);
  return wallet.usedTokens + STEP_COST[role] <= wallet.salaryTokens;
}

export function spend(state: CompanyState, channelId: ChannelId, role: AgentRole): boolean {
  if (!canSpend(state, channelId, role)) return false;
  const wallet = walletOf(state, channelId, role);
  const tokens = STEP_COST[role];
  const usd = tokens / TOKENS_PER_USD;
  wallet.usedTokens += tokens;
  wallet.usedUsd += usd;
  state.payroll.spentUsdMonth += usd;
  return true;
}

export function remainingMonthUsd(state: CompanyState): number {
  return Math.max(0, MONTHLY_USD - state.payroll.spentUsdMonth);
}
