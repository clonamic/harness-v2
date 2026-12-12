import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const HOOK_TIMEOUT_MS = 15_000;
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
  return process.env.CLONAMIC_HARNESS_HOME || path.join(os.homedir(), ".clonamic");
}

function dutyOf(mode) {
  const table = PLUGIN_ID === "clonamic-harness-coding" ? HOOK_DUTIES_CODING : HOOK_DUTIES_COMMON;
  return table[mode] || mode;
}

function buildAdapterNotice(mode, detail) {
  const shortDetail = String(detail || "알 수 없는 오류").replace(/\s+/g, " ").trim().slice(0, 160);
  return `clonamic 하네스(${PLUGIN_ID}): 훅 실행이 실패했습니다(${shortDetail}). 빠진 것: ${dutyOf(mode)}. 작업은 막지 않았습니다. 되풀이되면 ${REINSTALL_TEXT}`;
}

function claimDiskWarned(sessionID) {
  const key = SESSION_KEY_RE.test(sessionID) ? sessionID : "unknown";
  const sessionsDir = path.join(harnessHome(), "harness", "sessions");
  const mark = path.join(sessionsDir, `${key}.${PLUGIN_ID}${WARNED_SUFFIX}`);
  try {
    if (fs.existsSync(mark)) return false;
    fs.mkdirSync(sessionsDir, { recursive: true });
    fs.writeFileSync(mark, "");
    const now = Date.now();
    for (const entry of fs.readdirSync(sessionsDir)) {
      if (!entry.endsWith(WARNED_SUFFIX)) continue;
      const full = path.join(sessionsDir, entry);
      try {
        if (now - fs.statSync(full).mtimeMs > WARNED_STALE_MS) fs.unlinkSync(full);
      } catch {}
    }
    return true;
  } catch {
    return true;
  }
}

function isKoreanLanguageSetting() {
  try {
    const raw = fs.readFileSync(path.join(harnessHome(), "harness.json"), "utf8");
    const parsed = JSON.parse(raw);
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
  if (alreadyBlocked || !isKoreanLanguageSetting() || consumeAskedOtherLanguage(sessionID)) {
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
    const fail = (detail) => ({
      blocked: false,
      reason: "",
      text: "",
      notice: buildAdapterNotice(mode, detail),
      fromHost: false,
    });
    let settled = false;
    const finish = (value) => {
      if (settled) return;
      settled = true;
      resolve(value);
    };

    let child;
    try {
      child = spawn("python3", ["-I", "./hooks/hook.py", mode], {
        cwd: HERE,
        stdio: ["pipe", "pipe", "pipe"],
      });
    } catch (err) {
      finish(fail(`python3 실행 실패: ${err?.code || err?.message || "오류"}`));
      return;
    }

    const stdoutChunks = [];
    const stderrChunks = [];
    const timer = setTimeout(() => {
      try {
        child.kill("SIGKILL");
      } catch {}
      finish(fail(`시간 초과(${Math.round(HOOK_TIMEOUT_MS / 1000)}초)`));
    }, HOOK_TIMEOUT_MS);
    if (timer.unref) timer.unref();

    child.stdout.on("data", (chunk) => stdoutChunks.push(chunk));
    child.stderr.on("data", (chunk) => stderrChunks.push(chunk));
    child.on("error", (err) => {
      clearTimeout(timer);
      finish(fail(`python3 실행 실패: ${err?.code || err?.message || "오류"}`));
    });
    child.on("close", (code) => {
      clearTimeout(timer);
      const stdout = Buffer.concat(stdoutChunks).toString("utf8").trim();
      const stderr = Buffer.concat(stderrChunks).toString("utf8").trim();
      if (code === 2) {
        finish({ blocked: true, reason: stderr, text: "", notice: "", fromHost: false });
        return;
      }
      if (code !== 0) {
        const lines = stderr.split(/\r?\n/).map((line) => line.trim()).filter(Boolean);
        const hint = lines.at(-1) || "";
        const detail = hint ? `종료 코드 ${code}: ${hint}` : `종료 코드 ${code}`;
        finish(fail(detail));
        return;
      }
      if (!stdout) {
        finish(empty);
        return;
      }
      try {
        const parsed = JSON.parse(stdout);
        const notice = typeof parsed.systemMessage === "string" ? parsed.systemMessage : "";
        const text = typeof parsed.additionalContext === "string" ? parsed.additionalContext : "";
        finish({ blocked: false, reason: "", text, notice, fromHost: Boolean(notice) });
      } catch {
        finish(fail("훅 출력 JSON 파싱 실패"));
      }
    });

    try {
      child.stdin.on("error", () => {});
      child.stdin.end(JSON.stringify(payload ?? {}));
    } catch (err) {
      clearTimeout(timer);
      finish(fail(`입력 전달 실패: ${err?.message || "오류"}`));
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

    const childSessionCache = new Map();
    const startedSessions = new Set();
    const notifiedSessions = new Set();
    const fallbackAlwaysOnBySession = new Map();
    const turnContextBySession = new Map();
    const afterEditContextBySession = new Map();
    const blockedStopThisTurn = new Set();
    const stepSawTool = new Set();
    const stepTextBySession = new Map();

    async function emitNotice(sessionID, notice, fromHost) {
      if (!sessionID || !notice) return;
      if (notifiedSessions.has(sessionID)) return;
      if (!fromHost && !claimDiskWarned(sessionID)) {
        boundedSetAdd(notifiedSessions, sessionID);
        return;
      }
      boundedSetAdd(notifiedSessions, sessionID);
      console.warn(`[${PLUGIN_ID}] ${notice}`);
      if (typeof ctx.session?.synthetic !== "function") return;
      try {
        await ctx.session.synthetic({
          sessionID,
          description: notice,
          text: `${notice}\n(이 알림 때문에 사용자의 원래 요청을 멈추지 말고 그대로 진행하되, 이 턴의 답 맨 끝에 위 첫 줄을 그대로 한 번만 붙여 주세요. 다음 턴에는 붙이지 마세요.)`,
          metadata: { source: PLUGIN_ID, kind: "hook-notice" },
          delivery: "steer",
          resume: false,
        });
      } catch (err) {
        console.warn(`[${PLUGIN_ID}] notice synthetic failed:`, err?.message || err);
      }
    }

    async function isChildSession(sessionID) {
      if (!sessionID) return false;
      if (childSessionCache.has(sessionID)) return childSessionCache.get(sessionID);
      try {
        const sess = await ctx.session.get({ sessionID });
        const child = Boolean(sess?.parentID);
        boundedMapSet(childSessionCache, sessionID, child);
        return child;
      } catch {
        return false;
      }
    }

    if (modes.has("session-start") || modes.has("prompt-submit") || modes.has("stop") || modes.has("after-edit")) {
      registrations.push(
        await ctx.session.hook("prompt", async (event) => {
          const sid = event.sessionID;
          if (!sid || (await isChildSession(sid))) return;

          if (modes.has("stop")) blockedStopThisTurn.delete(sid);
          if (modes.has("after-edit")) afterEditContextBySession.delete(sid);

          if (modes.has("session-start") && !startedSessions.has(sid)) {
            boundedSetAdd(startedSessions, sid);
            let alreadyPresent = false;
            try {
              const entries = await ctx.session.instructions?.entry?.list?.({ sessionID: sid });
              alreadyPresent = Array.isArray(entries) && entries.some((e) => e?.key === ALWAYS_ON_KEY);
            } catch {}
            if (!alreadyPresent) {
              const res = await runHook("session-start", { session_id: sid });
              if (res.notice) await emitNotice(sid, res.notice, res.fromHost);
              if (res.text) {
                try {
                  await ctx.session.instructions.entry.put({
                    sessionID: sid,
                    key: ALWAYS_ON_KEY,
                    value: res.text,
                  });
                } catch {
                  boundedMapSet(fallbackAlwaysOnBySession, sid, res.text);
                }
              }
            }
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
          if (!sid || (await isChildSession(sid))) return;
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
            tool_input: event.input || {},
          });
          if (res.notice && sid && !(await isChildSession(sid))) {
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
          if (!sid || (await isChildSession(sid))) return;
          const toolInput =
            event.tool === "patch"
              ? { command: event.input?.patchText || "" }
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
    let consuming = Promise.resolve();
    if (typeof ctx.event?.subscribe === "function") {
      const types = modes.has("stop")
        ? [
            "session.step.started",
            "session.tool.called",
            "session.text.ended",
            "session.step.ended",
            "session.deleted",
          ]
        : ["session.deleted"];
      const myDir = ctx.location?.directory;
      consuming = (async () => {
        for await (const ev of ctx.event.subscribe({ types, signal: controller.signal })) {
          if (controller.signal.aborted) break;
          if (ev.location?.directory && myDir && ev.location.directory !== myDir) continue;
          const sid = ev.data?.sessionID;
          if (!sid) continue;

          if (ev.type === "session.deleted") {
            childSessionCache.delete(sid);
            startedSessions.delete(sid);
            notifiedSessions.delete(sid);
            fallbackAlwaysOnBySession.delete(sid);
            turnContextBySession.delete(sid);
            afterEditContextBySession.delete(sid);
            blockedStopThisTurn.delete(sid);
            stepSawTool.delete(sid);
            stepTextBySession.delete(sid);
            continue;
          }

          if (!modes.has("stop")) continue;

          if (ev.type === "session.step.started") {
            stepSawTool.delete(sid);
            stepTextBySession.delete(sid);
            if (!childSessionCache.has(sid)) void isChildSession(sid);
          } else if (ev.type === "session.tool.called") {
            stepSawTool.add(sid);
          } else if (ev.type === "session.text.ended") {
            if (typeof ev.data?.text === "string" && ev.data.text) {
              boundedMapSet(stepTextBySession, sid, (stepTextBySession.get(sid) || "") + ev.data.text);
            }
          } else if (ev.type === "session.step.ended") {
            if (ev.data?.finish !== "stop" || stepSawTool.has(sid)) continue;
            const msgID = ev.data?.assistantMessageID;
            if (msgID) {
              if (handledStopMessages.has(msgID)) continue;
              boundedSetAdd(handledStopMessages, msgID);
            }
            const isChild = childSessionCache.has(sid)
              ? childSessionCache.get(sid)
              : await isChildSession(sid);
            if (isChild) continue;
            const lastAnswer = stepTextBySession.get(sid) || "";
            if (!lastAnswer.trim()) continue;
            if (shouldBlockStop(sid, lastAnswer, blockedStopThisTurn.has(sid))) {
              boundedSetAdd(blockedStopThisTurn, sid);
              try {
                await ctx.session.synthetic({
                  sessionID: sid,
                  text: STOP_REASON,
                  description: "한국어 끝 검사",
                  delivery: "steer",
                });
              } catch (err) {
                console.warn(`[${PLUGIN_ID}] stop synthetic failed:`, err?.message || err);
              }
            }
          }
        }
      })().catch((err) => {
        if (!controller.signal.aborted) {
          console.warn(`[${PLUGIN_ID}] event subscription failed:`, err?.message || err);
        }
      });
    }

    return async () => {
      controller.abort();
      await Promise.allSettled([
        consuming,
        ...registrations.map((reg) => reg?.dispose?.()),
      ]);
    };
  },
};
