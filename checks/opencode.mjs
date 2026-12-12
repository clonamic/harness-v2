// checks/run.py가 임시 하네스 집과 배포본 경로를 준다. 서버 이벤트만 대신 보낸다.
import assert from "node:assert/strict";
import { EventEmitter, on } from "node:events";
import fs from "node:fs";
import { setImmediate as flush } from "node:timers/promises";
import { pathToFileURL } from "node:url";

const plugin = (await import(pathToFileURL(process.argv[2]))).default;
const events = new EventEmitter();
const hooks = new Map();
const calls = [];
const ctx = {
  session: {
    get: async ({ sessionID }) => ({ parentID: sessionID === "child" ? "main" : null }),
    instructions: { entry: { list: async () => [], put: async () => {} } },
    hook: async (name, fn) => {
      hooks.set(name, fn);
      return { dispose: () => hooks.delete(name) };
    },
    synthetic: async (payload) => { calls.push(payload); },
  },
  event: {
    async *subscribe({ types, signal }) {
      for await (const [ev] of on(events, "event", { signal })) {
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
await step("main", english, true);
assert.equal(calls.length, 0);
await prompt("요약해 줘.");
await step("main", english);
await step("main", english);
assert.equal(calls.length, 1);
assert.equal(calls[0].description, "한국어 끝 검사");
await cleanup();
assert.equal(hooks.size, 0);
assert.equal(events.listenerCount("event"), 0);
