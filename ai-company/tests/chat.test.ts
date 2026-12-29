import assert from "node:assert/strict";
import test from "node:test";
import { rememberChat, replyToAgent } from "../src/chat.ts";
import { freshState } from "../src/store.ts";

test("chat stays with the chosen agent", () => {
  const state = freshState(false);
  const agent = state.agents.find((item) => item.id === "hieu-iot.review");
  assert.ok(agent);
  const reply = replyToAgent(state, agent, "Hôm nay bạn làm gì?");
  rememberChat(state, agent.id, "ceo", "Hôm nay bạn làm gì?");
  rememberChat(state, agent.id, "agent", reply);
  assert.match(reply, /hieu-iot|Hiếu IoT|Review/);
  assert.match(reply, /08:00/);
  assert.match(reply, /07:00/);
  assert.equal(state.chats["american-data-daily.create"], undefined);
  assert.equal(state.chats["hieu-iot.review"].length, 2);
});
