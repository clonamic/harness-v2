import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const HOOK_TIMEOUT_MS = 15_000;
const MAX_INPUT_BYTES = 1024 * 1024;
const MAX_OUTPUT_BYTES = 128 * 1024;
const MAX_STEP_BYTES = 256 * 1024;
const MAX_CACHE = 512;
const EDIT_TOOLS = new Set(["edit", "write", "patch"]);
const ALWAYS_ON_KEY = "clonamic-always-on";
const MODE_CMD = /^\s*[/$]?(?:[\w-]+:)?clonamic-mode(?:\s|$)/i;
const SETTING_CMD = /^\s*[/$]?(?:[\w-]+:)?clonamic-mode-setting(?:\s|$)/i;
const SESSION_KEY_RE = /^[\w-]{1,128}$/;
const FENCE_RE = /```[\s\S]*?```/g;
const MARKUP = /`[^`\n]*`|\]\([^)\s]*\)/.source;
// 경로가 아니면 다음 코드·링크 전까지 한 번에 소비한다. 첫 묶음만 본문이다.
const PARTS_RE = new RegExp(String.raw`${MARKUP}|\S*[/\\]\S*|((?:(?!${MARKUP})\S)+)`, "g");
const HANGUL_RE = /[가-힣ㄱ-ㅎㅏ-ㅣ]/g;
const LATIN_RE = /[A-Za-z]/g;
const KOREAN_SHARE = 0.3;
const STOP_REASON = "마지막 답이 한국어가 아니다. 같은 내용을 한국어로 다시 써라.";
const WARNED_SUFFIX = ".warned";
const WARNED_STALE_MS = 30 * 24 * 3600 * 1000;
const REINSTALL_TEXT = "플러그인을 지우고 다시 설치해 주세요.";
const HOOK_DUTIES_COMMON = {
  "session-start": "세션을 시작할 때 넣는 규칙 글",
  "prompt-submit": "매 턴 한 줄",
  stop: "끝 검사",
  "question-card": "질문 카드 검사",
};
const HOOK_DUTIES_CODING = {
  "prompt-submit": "clonamic-mode 켜고 끄기와 상태 줄",
  "after-edit": "꺼진 세션의 알림",
};

// Deduplicate stop checks across plugin instances in the same server process.
const handledStopMessages = new Set();

function harnessHome() {
  return path.resolve(process.env.CLONAMIC_HARNESS_HOME || path.join(os.homedir(), ".clonamic"));
}

function dutyOf(mode) {
  const table = PLUGIN_ID === "clonamic-harness-coding" ? HOOK_DUTIES_CODING : HOOK_DUTIES_COMMON;
  return table[mode] || mode;
}

function buildAdapterNotice(mode, detail) {
  const shortDetail = String(detail || "알 수 없는 오류").replace(/\s+/g, " ").trim().slice(0, 160);
  return `clonamic 하네스(${PLUGIN_ID}): 훅 실행이 실패했습니다(${shortDetail}). 빠진 것: ${dutyOf(mode)}. 작업은 막지 않았습니다. 되풀이되면 ${REINSTALL_TEXT}`;
}

function warnedPath(sessionID) {
  const key = SESSION_KEY_RE.test(sessionID) ? sessionID : "unknown";
  return path.join(harnessHome(), "harness", "sessions", `${key}.${PLUGIN_ID}${WARNED_SUFFIX}`);
}

function claimDiskWarned(mark) {
  const sessionsDir = path.dirname(mark);
  try {
    fs.mkdirSync(sessionsDir, { recursive: true });
    fs.writeFileSync(mark, "", { flag: "wx" });
  } catch (err) {
    return err.code !== "EEXIST";
  }
  try {
    const now = Date.now();
    for (const entry of fs.readdirSync(sessionsDir)) {
      if (!entry.endsWith(WARNED_SUFFIX)) continue;
      const full = path.join(sessionsDir, entry);
      try {
        if (now - fs.statSync(full).mtimeMs > WARNED_STALE_MS) fs.unlinkSync(full);
      } catch {}
    }
  } catch {}
  return true;
}

function isKoreanLanguageSetting() {
  try {
    const raw = fs.readFileSync(path.join(harnessHome(), "harness.json"), "utf8");
    const parsed = JSON.parse(raw.replace(/^\uFEFF/, ""));
    if (parsed && typeof parsed === "object" && parsed.language === "follow") {
      return false;
    }
  } catch {
    // Missing or unreadable settings fall back to default ("ko"), matching hooks/home.py.
  }
  return true;
}

function consumeAskedOtherLanguage(sessionID) {
  if (!SESSION_KEY_RE.test(sessionID)) return false;
  const mark = path.join(harnessHome(), "harness", "sessions", `${sessionID}.asked-other-language`);
  try {
    if (!fs.existsSync(mark)) return false;
    fs.unlinkSync(mark);
    return true;
  } catch {
    return false;
  }
}

// Synchronous mirror of hooks/hook.py stop() so ctx.session.synthetic beats the ~4ms idle boundary.
function shouldBlockStop(sessionID, lastAnswer, alreadyBlocked) {
  if (consumeAskedOtherLanguage(sessionID) || alreadyBlocked || !isKoreanLanguageSetting()) {
    return false;
  }
  const prose = lastAnswer.replace(FENCE_RE, "").replace(PARTS_RE, "$1");
  const hangul = (prose.match(HANGUL_RE) || []).length;
  const latin = (prose.match(LATIN_RE) || []).length;
  return hangul + latin >= 20 && hangul < KOREAN_SHARE * (hangul + latin);
}

function readJson(relPath) {
  try {
    return JSON.parse(fs.readFileSync(path.join(HERE, relPath), "utf8"));
  } catch {
    return null;
  }
}

function parseFrontmatter(raw) {
  const normalized = raw.replace(/\r\n/g, "\n");
  if (!normalized.startsWith("---\n")) {
    return { meta: {}, body: normalized };
  }
  const end = normalized.indexOf("\n---\n", 4);
  if (end === -1) {
    return { meta: {}, body: normalized };
  }
  const meta = {};
  for (const line of normalized.slice(4, end).split("\n")) {
    const idx = line.indexOf(": ");
    if (idx === -1) continue;
    const key = line.slice(0, idx).trim();
    let val = line.slice(idx + 2).trim();
    if (
      (val.startsWith('"') && val.endsWith('"')) ||
      (val.startsWith("'") && val.endsWith("'"))
    ) {
      val = val.slice(1, -1);
    }
    meta[key] = val;
  }
  const body = normalized.slice(end + 5).replace(/^\n+/, "");
  return { meta, body };
}

function discoverSkills() {
  const dir = path.join(HERE, "skills");
  if (!fs.existsSync(dir)) return [];
  const skills = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue;
    const file = path.join(dir, entry.name, "SKILL.md");
    if (!fs.existsSync(file)) continue;
    try {
      const { meta, body } = parseFrontmatter(fs.readFileSync(file, "utf8"));
      const userOnly = meta["disable-model-invocation"] === "true";
      skills.push({
        id: entry.name,
        name: meta.name || entry.name,
        description: meta.description || "",
        path: file,
        content: body,
        autoinvoke: !userOnly,
        userOnly,
      });
    } catch {
      // Skip unreadable skill files without blocking startup.
    }
  }
  return skills;
}

function discoverAgents() {
  const dir = path.join(HERE, "agents");
  if (!fs.existsSync(dir)) return [];
  const agents = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (!entry.isFile() || !entry.name.endsWith(".md")) continue;
    const file = path.join(dir, entry.name);
    const id = entry.name.slice(0, -3);
    try {
      const { meta, body } = parseFrontmatter(fs.readFileSync(file, "utf8"));
      agents.push({
        id: meta.name || id,
        name: meta.name || id,
        description: meta.description || "",
        system: body,
      });
    } catch {
      // Skip unreadable agent files without blocking startup.
    }
  }
  return agents;
}

function configuredModes() {
  const notice = readJson("notice.json");
  if (Array.isArray(notice?.modes) && notice.modes.length > 0) {
    return new Set(notice.modes);
  }
  const hooksCfg = readJson("hooks/hooks.json");
  const modes = new Set();
  const collect = (node) => {
    if (!node || typeof node !== "object") return;
    if (typeof node.command === "string") {
      const last = node.command.trim().split(/\s+/).at(-1);
      if (last) modes.add(last);
    }
    for (const val of Object.values(node)) collect(val);
  };
  collect(hooksCfg);
  return modes;
}

function boundedSetAdd(set, value) {
  set.delete(value);
  set.add(value);
  if (set.size > MAX_CACHE) set.delete(set.values().next().value);
}

function boundedMapSet(map, key, value) {
  map.delete(key);
  map.set(key, value);
  if (map.size > MAX_CACHE) map.delete(map.keys().next().value);
}

function runHook(mode, payload) {
  return new Promise((resolve) => {
    const empty = { blocked: false, reason: "", text: "", notice: "", fromHost: false };
    const fail = (detail) => ({ ...empty, notice: buildAdapterNotice(mode, detail) });
    let input;
    try {
      input = JSON.stringify(payload);
    } catch {
      return resolve(fail("입력 변환 실패"));
    }
    if (Buffer.byteLength(input) > MAX_INPUT_BYTES) return resolve(fail("입력 크기 초과"));

    let child;
    try {
      child = spawn("python3", ["-I", "./hooks/hook.py", mode], {
        cwd: HERE,
        env: { ...process.env, CLONAMIC_HARNESS_HOME: harnessHome() },
        stdio: ["pipe", "pipe", "pipe"],
      });
    } catch (err) {
      return resolve(fail(`python3 실행 실패: ${err.code || "오류"}`));
    }

    const stdoutChunks = [];
    const stderrChunks = [];
    let bytes = 0;
    let failure;
    function abort(detail) {
      if (failure) return;
      failure = fail(detail);
      child.stdin.destroy();
      try { child.kill("SIGKILL"); } catch {}
    }
    const timer = setTimeout(() => abort(`시간 초과(${HOOK_TIMEOUT_MS / 1000}초)`), HOOK_TIMEOUT_MS);
    timer.unref?.();

    function collect(stream, chunks) {
      stream.on("error", () => abort("출력 읽기 실패"));
      stream.on("data", (chunk) => {
        if (failure) return;
        bytes += chunk.length;
        if (bytes > MAX_OUTPUT_BYTES) return abort("출력 크기 초과");
        chunks.push(chunk);
      });
    }
    collect(child.stdout, stdoutChunks);
    collect(child.stderr, stderrChunks);
    child.on("error", (err) => {
      failure ??= fail(`python3 실행 실패: ${err.code || "오류"}`);
    });
    child.on("close", (code) => {
      clearTimeout(timer);
      if (failure) return resolve(failure);
      if (code !== 0) {
        // 스크립트를 열지 못해도 Python은 2로 끝난다. 경로가 든 오류 원문은 보내지 않는다.
        const kind = Buffer.concat(stderrChunks).toString("utf8").match(/^([A-Za-z]+Error):/m)?.[1];
        return resolve(fail(`종료 코드 ${code}${kind ? " · " + kind : ""}`));
      }
      const stdout = Buffer.concat(stdoutChunks).toString("utf8").trim();
      if (!stdout) {
        const required = mode === "session-start" || (mode === "prompt-submit" && PLUGIN_ID === "clonamic-harness-common");
        return resolve(required ? fail("훅 출력 누락") : empty);
      }
      try {
        const parsed = JSON.parse(stdout);
        const notice = typeof parsed.systemMessage === "string" ? parsed.systemMessage : "";
        const text = typeof parsed.additionalContext === "string" ? parsed.additionalContext : "";
        const reason = typeof parsed.reason === "string" ? parsed.reason.trim() : "";
        const blocked = mode === "question-card" && parsed.decision === "block" && !!reason;
        if (!text && !notice && !blocked) return resolve(fail("훅 출력 형식 오류"));
        resolve({ blocked, reason, text, notice, fromHost: Boolean(notice) });
      } catch {
        resolve(fail("훅 출력 JSON 파싱 실패"));
      }
    });

    child.stdin.on("error", () => abort("입력 전달 실패"));
    try {
      child.stdin.end(input);
    } catch {
      abort("입력 전달 실패");
    }
  });
}

function attachSkill(event, skillID) {
  event.prompt.skills ??= [];
  if (!event.prompt.skills.some((s) => s?.id === skillID)) {
    event.prompt.skills.push({ id: skillID });
  }
}

const META = readJson(".opencode-plugin/plugin.json") || {};
const PLUGIN_ID = META.name || path.basename(HERE);

export default {
  id: PLUGIN_ID,
  async setup(ctx) {
    if (!ctx || typeof ctx.session?.hook !== "function") return () => {};

    const modes = configuredModes();
    const skills = discoverSkills();
    const agents = discoverAgents();
    const skillIDs = new Set(skills.map((s) => s.id));
    const registrations = [];

    if (skills.length > 0 && typeof ctx.skill?.transform === "function") {
      registrations.push(
        await ctx.skill.transform((editor) => {
          for (const skill of skills) {
            editor.add({
              id: skill.id,
              name: skill.name,
              description: skill.description,
              path: skill.path,
              content: skill.content,
              autoinvoke: skill.autoinvoke,
            });
          }
        }),
      );
    }

    const userOnlySkills = skills.filter((s) => s.userOnly);
    if (userOnlySkills.length > 0 && typeof ctx.command?.transform === "function") {
      registrations.push(
        await ctx.command.transform((editor) => {
          for (const skill of userOnlySkills) {
            editor.add({
              name: skill.id,
              description: skill.description,
              execute: async ({ sessionID, prompt, delivery }) => {
                const raw = prompt?.text || "";
                const sep = raw && !raw.startsWith("\n") && !raw.startsWith("\r") ? " " : "";
                const text = raw ? `/${skill.id}${sep}${raw}` : `/${skill.id}`;
                const nextSkills = [...(prompt?.skills || [])];
                if (!nextSkills.some((s) => s?.id === skill.id)) {
                  nextSkills.push({ id: skill.id });
                }
                await ctx.session.prompt({
                  ...prompt,
                  sessionID,
                  text,
                  skills: nextSkills,
                  delivery,
                });
              },
            });
          }
        }),
      );
    }

    if (agents.length > 0 && typeof ctx.agent?.transform === "function") {
      registrations.push(
        await ctx.agent.transform((editor) => {
          for (const agentDef of agents) {
            editor.update(agentDef.id, (agent) => {
              agent.name = agentDef.name;
              agent.description = agentDef.description;
              agent.mode = "subagent";
              agent.system = agentDef.system;
            });
          }
        }),
      );
    }

    const mainSessionCache = new Map();
    let subscriptionFailures = 0;
    const startedSessions = new Set();
    const notifiedSessions = new Set();
    const fallbackAlwaysOnBySession = new Map();
    const turnContextBySession = new Map();
    const afterEditContextBySession = new Map();
    const blockedStopThisTurn = new Set();
    const steps = new Map();

    // host.py는 알림을 출력할 때 표시를 먼저 만든다. 전송 실패 시 양쪽 모두 예약을 풀어 준다.
    const sending = new Set();
    const pending = new Map();
    async function emitNotice(sessionID, notice, fromHost = false) {
      if (!sessionID || !notice || notifiedSessions.has(sessionID) || sending.has(sessionID)) return;
      const mark = warnedPath(sessionID);
      if (!fromHost && !claimDiskWarned(mark)) return;
      sending.add(sessionID);
      notice = notice.replaceAll(harnessHome() + path.sep, "").replaceAll(HERE + path.sep, "");
      console.warn(`[${PLUGIN_ID}] ${notice}`);
      try {
        await ctx.session.synthetic({
          sessionID,
          description: notice,
          text: `${notice}\n(이 알림 때문에 사용자의 원래 요청을 멈추지 말고 그대로 진행하되, 이 턴의 답 맨 끝에 위 첫 줄을 그대로 한 번만 붙여 주세요. 다음 턴에는 붙이지 마세요.)`,
          metadata: { source: PLUGIN_ID, kind: "hook-notice" },
          delivery: "steer",
          resume: false,
        });
        pending.delete(sessionID);
        boundedSetAdd(notifiedSessions, sessionID);
      } catch (err) {
        try { fs.unlinkSync(mark); } catch {}
        boundedMapSet(pending, sessionID, notice);
        console.warn(`[${PLUGIN_ID}] notice synthetic failed:`, err?.message || err);
      } finally {
        sending.delete(sessionID);
      }
    }

    const starting = new Map();
    async function startSession(sid) {
      let entries;
      try {
        entries = await ctx.session.instructions?.entry?.list?.({ sessionID: sid });
      } catch {}
      if (!Array.isArray(entries) || !entries.some((e) => e?.key === ALWAYS_ON_KEY)) {
        const res = await runHook("session-start", { session_id: sid });
        if (res.notice) await emitNotice(sid, res.notice, res.fromHost);
        if (!res.text) return;
        try {
          await ctx.session.instructions.entry.put({ sessionID: sid, key: ALWAYS_ON_KEY, value: res.text });
        } catch {
          boundedMapSet(fallbackAlwaysOnBySession, sid, res.text);
          return;
        }
      }
      boundedSetAdd(startedSessions, sid);
    }

    async function isMainSession(sessionID) {
      if (!sessionID) return false;
      if (mainSessionCache.has(sessionID)) return mainSessionCache.get(sessionID);
      try {
        const sess = await ctx.session.get({ sessionID });
        if (!sess || (!sess.id && sess.parentID === undefined)) return false;
        const main = sess.parentID == null;
        boundedMapSet(mainSessionCache, sessionID, main);
        return main;
      } catch {
        return false;
      }
    }

    if (modes.has("session-start") || modes.has("prompt-submit") || modes.has("stop") || modes.has("after-edit")) {
      registrations.push(
        await ctx.session.hook("prompt", async (event) => {
          const sid = event.sessionID;
          if (!(await isMainSession(sid))) return;

          if (modes.has("stop")) blockedStopThisTurn.delete(sid);
          if (modes.has("after-edit")) afterEditContextBySession.delete(sid);

          if (pending.has(sid)) await emitNotice(sid, pending.get(sid));
          if (modes.has("stop") && subscriptionFailures >= 3) {
            await emitNotice(sid, buildAdapterNotice("stop", "이벤트 구독 복구 중"));
          }
          if (modes.has("session-start") && !startedSessions.has(sid) && !fallbackAlwaysOnBySession.has(sid)) {
            if (!starting.has(sid)) {
              starting.set(sid, startSession(sid).finally(() => starting.delete(sid)));
            }
            await starting.get(sid);
          }

          if (modes.has("prompt-submit")) {
            const promptText = event.prompt?.text || "";
            const res = await runHook("prompt-submit", {
              session_id: sid,
              prompt: promptText,
            });
            if (res.notice) await emitNotice(sid, res.notice, res.fromHost);
            if (res.text) {
              boundedMapSet(turnContextBySession, sid, res.text);
            } else {
              turnContextBySession.delete(sid);
            }

            const firstLine = promptText.replace(/\r\n/g, "\n").split("\n", 1)[0];
            if (
              skillIDs.has("clonamic-mode") &&
              MODE_CMD.test(firstLine) &&
              res.text.startsWith("clonamic-mode:") &&
              !res.text.includes("직접 쳐야")
            ) {
              attachSkill(event, "clonamic-mode");
            }
            if (skillIDs.has("clonamic-mode-setting") && SETTING_CMD.test(firstLine)) {
              attachSkill(event, "clonamic-mode-setting");
            }
          }
        }),
      );
    }

    if (modes.has("session-start") || modes.has("prompt-submit") || modes.has("after-edit")) {
      registrations.push(
        await ctx.session.hook("context", async (event) => {
          const sid = event.sessionID;
          if (!(await isMainSession(sid))) return;
          const fallback = fallbackAlwaysOnBySession.get(sid);
          if (fallback) event.system.push({ type: "text", text: fallback });
          const turnText = turnContextBySession.get(sid);
          if (turnText) event.system.push({ type: "text", text: turnText });
          const editNotice = afterEditContextBySession.get(sid);
          if (editNotice) event.system.push({ type: "text", text: editNotice });
        }),
      );
    }

    if (modes.has("question-card") && typeof ctx.tool?.hook === "function") {
      registrations.push(
        await ctx.tool.hook("execute.before", async (event) => {
          if (event.tool !== "question") return;
          const sid = event.sessionID || "";
          const res = await runHook("question-card", {
            session_id: sid,
            tool_input: { questions: event.input?.questions || [] },
          });
          if (res.notice && (await isMainSession(sid))) {
            await emitNotice(sid, res.notice, res.fromHost);
          }
          if (res.blocked) {
            throw new Error(res.reason || "질문 카드는 한국어로 다시 써라.");
          }
        }),
      );
    }

    if (modes.has("after-edit") && typeof ctx.tool?.hook === "function") {
      registrations.push(
        await ctx.tool.hook("execute.after", async (event) => {
          if (event.status !== "completed" || !EDIT_TOOLS.has(event.tool)) return;
          const sid = event.sessionID;
          if (!(await isMainSession(sid))) return;
          const toolInput =
            event.tool === "patch"
              ? { command: (event.input?.patchText || "").match(/^\*\*\* .*$/gm)?.join("\n") || "" }
              : { file_path: event.input?.path || "" };
          const res = await runHook("after-edit", {
            session_id: sid,
            agent_id: null,
            tool_input: toolInput,
          });
          if (res.notice) await emitNotice(sid, res.notice, res.fromHost);
          if (res.text) {
            boundedMapSet(afterEditContextBySession, sid, res.text);
          }
        }),
      );
    }

    const controller = new AbortController();
    const { signal } = controller;

    async function checkStop(sid, msgID, step) {
      const main = mainSessionCache.has(sid) ? mainSessionCache.get(sid) : await isMainSession(sid);
      if (!main || signal.aborted) return;
      if (msgID) {
        if (handledStopMessages.has(msgID)) return;
        boundedSetAdd(handledStopMessages, msgID);
      }
      if (step.bytes > MAX_STEP_BYTES) {
        return emitNotice(sid, buildAdapterNotice("stop", "답변 크기 초과"));
      }
      if (!step.text.trim() || !shouldBlockStop(sid, step.text, blockedStopThisTurn.has(sid))) return;
      boundedSetAdd(blockedStopThisTurn, sid);
      await ctx.session.synthetic({
        sessionID: sid,
        text: STOP_REASON,
        description: "한국어 끝 검사",
        delivery: "steer",
      });
    }

    function handleEvent(ev) {
      const sid = ev.data?.sessionID;
      if (!sid) return;
      if (ev.type === "session.deleted") {
        mainSessionCache.delete(sid);
        startedSessions.delete(sid);
        notifiedSessions.delete(sid);
        pending.delete(sid);
        fallbackAlwaysOnBySession.delete(sid);
        turnContextBySession.delete(sid);
        afterEditContextBySession.delete(sid);
        blockedStopThisTurn.delete(sid);
        steps.delete(sid);
        if (modes.has("stop")) consumeAskedOtherLanguage(sid);
        return;
      }
      if (!modes.has("stop")) return;
      if (ev.type === "session.step.started") {
        boundedMapSet(steps, sid, { text: "", bytes: 0 });
        if (!mainSessionCache.has(sid)) void isMainSession(sid);
        return;
      }
      const step = steps.get(sid);
      if (!step) return;
      if (ev.type === "session.tool.called") {
        steps.delete(sid);
      } else if (ev.type === "session.text.ended") {
        const text = ev.data.text;
        if (typeof text !== "string" || step.bytes > MAX_STEP_BYTES) return;
        step.bytes += Buffer.byteLength(text);
        step.text = step.bytes <= MAX_STEP_BYTES ? step.text + text : "";
      } else if (ev.type === "session.step.ended") {
        steps.delete(sid);
        if (ev.data.finish !== "stop") return;
        // 한 세션의 조회나 재작성 전송이 다른 세션의 종료 처리를 늦추지 않게 한다.
        void checkStop(sid, ev.data.assistantMessageID, step).catch((err) => {
          console.warn(`[${PLUGIN_ID}] stop synthetic failed:`, err?.message || err);
        });
      }
    }

    async function consumeEvents() {
      if (typeof ctx.event?.subscribe !== "function") return;
      const types = ["session.deleted"];
      if (modes.has("stop")) {
        types.push("session.step.started", "session.tool.called", "session.text.ended", "session.step.ended");
      }
      const myDir = ctx.location?.directory;
      while (!signal.aborted) {
        try {
          for await (const ev of ctx.event.subscribe({ types, signal })) {
            if (signal.aborted) return;
            subscriptionFailures = 0;
            if (ev.location?.directory && myDir && ev.location.directory !== myDir) continue;
            handleEvent(ev);
          }
        } catch (err) {
          if (signal.aborted) return;
          console.warn(`[${PLUGIN_ID}] event subscription failed:`, err?.message || err);
        }
        if (signal.aborted) return;
        steps.clear();
        const wait = Math.min(30_000, 250 * 2 ** subscriptionFailures++);
        await delay(wait, undefined, { signal, ref: false }).catch(() => {});
      }
    }
    const consuming = consumeEvents();

    return async () => {
      controller.abort();
      await Promise.allSettled([
        consuming,
        ...registrations.map((reg) => reg?.dispose?.()),
      ]);
    };
  },
};
