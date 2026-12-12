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
const NOT_PROSE_RE = /`[^`\n]*`|\]\([^)\s]*\)|\b[a-z][a-z0-9+.-]*:\/\/\S+|\S*[/\\]\S*/g;
const HANGUL_RE = /[가-힣ㄱ-ㅎㅏ-ㅣ]/g;
const LATIN_RE = /[A-Za-z]/g;
const KOREAN_SHARE = 0.3;
const STOP_REASON = "마지막 답이 한국어가 아니다. 같은 내용을 한국어로 다시 써라.";

// Deduplicate stop checks across plugin instances in the same server process.
const handledStopMessages = new Set();

function harnessHome() {
  return process.env.CLONAMIC_HARNESS_HOME || path.join(os.homedir(), ".clonamic");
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
  const prose = lastAnswer.replace(FENCE_RE, "").replace(NOT_PROSE_RE, "");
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
    const empty = { blocked: false, reason: "", text: "", notice: "" };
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
    } catch {
      finish(empty);
      return;
    }

    const stdoutChunks = [];
    const stderrChunks = [];
    const timer = setTimeout(() => {
      try {
        child.kill("SIGKILL");
      } catch {}
      finish(empty);
    }, HOOK_TIMEOUT_MS);
    if (timer.unref) timer.unref();

    child.stdout.on("data", (chunk) => stdoutChunks.push(chunk));
    child.stderr.on("data", (chunk) => stderrChunks.push(chunk));
    child.on("error", () => {
      clearTimeout(timer);
      finish(empty);
    });
    child.on("close", (code) => {
      clearTimeout(timer);
      const stdout = Buffer.concat(stdoutChunks).toString("utf8").trim();
      const stderr = Buffer.concat(stderrChunks).toString("utf8").trim();
      if (code === 2) {
        finish({ blocked: true, reason: stderr, text: "", notice: "" });
        return;
      }
      if (code !== 0 || !stdout) {
        finish(empty);
        return;
      }
      try {
        const parsed = JSON.parse(stdout);
        const notice = typeof parsed.systemMessage === "string" ? parsed.systemMessage : "";
        if (notice) console.warn(`[${PLUGIN_ID}] ${notice}`);
        const text = typeof parsed.additionalContext === "string" ? parsed.additionalContext : "";
        finish({ blocked: false, reason: "", text, notice });
      } catch {
        finish(empty);
      }
    });

    try {
      child.stdin.on("error", () => {});
      child.stdin.end(JSON.stringify(payload ?? {}));
    } catch {
      clearTimeout(timer);
      finish(empty);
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
    const fallbackAlwaysOnBySession = new Map();
    const turnContextBySession = new Map();
    const afterEditContextBySession = new Map();
    const blockedStopThisTurn = new Set();
    const stepSawTool = new Set();
    const stepTextBySession = new Map();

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
          const res = await runHook("question-card", {
            session_id: event.sessionID || "",
            tool_input: event.input || {},
          });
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
