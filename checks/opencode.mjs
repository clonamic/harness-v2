// checks/run.py가 임시 하네스 집과 배포본 경로를 준다. 서버 이벤트만 대신 보낸다.
import assert from "node:assert/strict";
import { EventEmitter, on } from "node:events";
import fs from "node:fs";
import { setImmediate as flush, setTimeout as delay } from "node:timers/promises";
import { pathToFileURL } from "node:url";

const plugin = (await import(pathToFileURL(process.argv[2]))).default;
const events = new EventEmitter();
const hooks = new Map();
const calls = [];
let subscriptions = 0;
const ctx = {
  session: {
    get: async ({ sessionID }) => {
      if (sessionID === "unknown") throw Error("조회 실패");
      if (sessionID === "empty") return undefined;
      return { parentID: sessionID === "child" ? "main" : null };
    },
    instructions: { entry: { list: async () => [], put: async () => {} } },
    hook: async (name, fn) => {
      hooks.set(name, fn);
      return { dispose: () => hooks.delete(name) };
    },
    synthetic: async (payload) => { calls.push(payload); },
  },
  event: {
    async *subscribe({ types, signal }) {
      subscriptions++;
      for await (const [ev] of on(events, "event", { signal })) {
        if (ev.type === "disconnect") throw Error("구독 끊김");
        if (types.includes(ev.type)) yield ev;
      }
    },
  },
};

let id = 0;
async function step(sessionID, text, tool = false) {
  const data = { sessionID, text, assistantMessageID: String(++id), finish: "stop" };
  const emit = (type) => events.emit("event", { type: "session." + type, data });
  emit("step.started");
  if (tool) emit("tool.called");
  emit("text.ended");
  emit("step.ended");
  await flush();
}

const cleanup = await plugin.setup(ctx);
const english = "All three items are done and verified.";
const prompt = (text) => hooks.get("prompt")({ sessionID: "main", prompt: { text } });
for (const [text, expected] of JSON.parse(fs.readFileSync(0, "utf8"))) {
  const start = performance.now();
  await step("case" + id, text);
  assert.equal(calls.length, Number(expected));
  assert.ok(performance.now() - start < 1000);
  calls.length = 0;
}
await prompt("영어로만 답해 줘.");
await step("main", english);
await step("child", english);
await step("unknown", english);
await step("empty", english);
await step("main", english, true);
assert.equal(calls.length, 0);
await prompt("요약해 줘.");
await step("main", english);
await step("main", english);
assert.equal(calls.length, 1);
assert.equal(calls[0].description, "한국어 끝 검사");
await step("large", "가".repeat(100000));
assert.match(calls.at(-1).description, /답변 크기 초과/);
await prompt("a".repeat(1024 * 1024 + 1));
assert.match(calls.at(-1).description, /입력 크기 초과/);

// 한 세션의 전송이 끝나기 전에 다른 세션도 끝 검사를 받아야 한다.
let release;
const waiting = new Promise((resolve) => { release = resolve; });
ctx.session.synthetic = async (payload) => {
  calls.push(payload);
  if (payload.sessionID === "slow") await waiting;
};
await step("slow", english);
await step("fast", english);
assert.deepEqual(calls.slice(-2).map((call) => call.sessionID), ["slow", "fast"]);
release();

events.emit("event", { type: "disconnect" });
for (let n = 0; n < 100 && subscriptions < 2; n++) await delay(20);
assert.equal(subscriptions, 2);
await step("back", english);
assert.equal(calls.at(-1).sessionID, "back");
await cleanup();
assert.equal(hooks.size, 0);
assert.equal(events.listenerCount("event"), 0);
await delay(300);
assert.equal(subscriptions, 2);
