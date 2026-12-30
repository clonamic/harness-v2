"""하네스 설정. 설정 파일을 읽고, 따지고, 풀고, 쓰는 일은 모두 이 파일이 한다.

    python3 -I scripts/settings.py show                                          모든 환경의 지금 매핑
    python3 -I scripts/settings.py grade harness-high                            기본 등급
    python3 -I scripts/settings.py effort-max max                                최대 추론 강도 상한 (xhigh, max)
    python3 -I scripts/settings.py cell harness-custom "깊은 작업" model-max 최고    한 등급의 한 칸
    python3 -I scripts/settings.py model model-high 이름 [--host 환경]             환경이 부르는 모델 이름
    python3 -I scripts/settings.py refresh                                       설치된 환경 CLI에서 모델별 허용 강도 갱신
    python3 -I scripts/settings.py language follow                               답의 언어 (ko, follow)
    python3 -I scripts/settings.py tone follow                                   답의 말투 (polite, follow)
    python3 -I scripts/settings.py confirm off                                   시작 확인 (big, off)
    python3 -I scripts/settings.py reset                                         기본값으로

설정 파일은 <하네스 집>/harness.json이다. 하네스 집은 CLONAMIC_HARNESS_HOME, 없으면 ~/.clonamic이다.
손으로 고쳐도 된다. 열쇠는 일곱이고 모두 없어도 된다.

    {
      "grade": "harness-custom",
      "effort_max": "max",
      "cells": {"harness-custom": {"깊은 설계": {"model": "model-max", "effort": "최고"}}},
      "models": {"<환경>": {"model-max": "<그 환경에서 부르는 이름>"}},
      "language": "follow",
      "tone": "follow",
      "confirm": "off"
    }

    grade       기본 등급. 등급 표의 넷과 harness-custom 가운데 하나다.
    effort_max  최고 자리의 추론 강도 상한. 기본은 xhigh이고 max까지 올릴 수 있다(ultra 등은 자동 차단).
    cells       등급 → 자리 → 그 칸의 model과 effort. 어느 등급이든 칸 하나만 바꿀 수 있다.
                harness-custom에서 비운 칸은 기본 등급의 칸이다.
    models      환경 → 모델의 공통 이름 → 그 환경에서 부르는 이름. 적힌 그대로 쓴다.
    language, tone, confirm
                답의 언어, 말투, 시작 확인. 쓸 수 있는 값과 기본값은 꾸러미의 hooks/home.py에 있다.
                훅이 이 값으로 상시 글과 매 턴 한 줄을 고르고, 끝 검사를 켜거나 끈다.

- 없는 열쇠는 기본값이다. 기본값은 꾸러미의 grades.json(등급 표, 자리, 티어 최소 강도, 상한)과 hosts.json(환경별 대응)에 있다.
- 추론 강도는 티어 최소 강도(model-lite는 high, 그 위 티어는 medium)를 먼저 적용한 뒤,
  모델별 허용 강도(동적 캐시 efforts.json → model-efforts → effort-patterns → effort-values)와 effort_max 상한 안으로 맞춘다.
- hosts.json에는 그 환경이 하위 에이전트를 띄울 때 호출마다 받는 것(subagent-accepts, 없으면 모델과 강도 둘 다),
  주 세션에 권하는 모델(session-models), 모델별 허용 강도(model-efforts, effort-patterns, list-efforts)도 있다.
  받지 않는 것이 있거나 권하는 모델이 있거나 티어 하한·모델 상한으로 강도를 조정했으면 매핑의 표 아래에 한 줄씩 적는다.
- 못 쓰는 값은 무시하고 기본값을 쓴다. 무엇을 무시했는지는 매핑 아래에 적는다.
- 쓸 때는 위의 일곱 열쇠만 바꾸고 다른 열쇠는 그대로 둔다. 기본값과 같은 값은 적지 않는다.
- show와 mapping은 읽기만 한다. CLI 동적 강도 캐시(<하네스 집>/harness/efforts.json)는 refresh나 설정 화면에서 갱신한다.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True  # 꾸러미 폴더에 __pycache__를 남기지 않는다
ROOT = Path(__file__).resolve().parents[3]  # 꾸러미 폴더
sys.path.insert(0, str(ROOT / "hooks"))  # 훅과 같은 표로 따진다. 명령의 -I는 이 폴더를 모듈 찾는 길에 넣지 않는다
import home  # noqa: E402

HOME = home.HOME
FILE = home.SETTINGS
EFFORTS_CACHE = HOME / "harness" / "efforts.json"  # 환경 → 모델 → CLI에서 찾은 허용 강도 목록
CHOICES = home.CHOICES  # 열쇠 → 쓸 수 있는 값. 첫 값이 기본값이다
KEYS = ("grade", "effort_max", "cells", "models", *CHOICES)  # 이 파일이 맡는 열쇠
MEANS = {  # 값마다 하는 일. 보여 줄 때 쓴다
    "language": {"ko": "답을 한국어로 쓴다", "follow": "답을 사용자가 쓴 언어로 쓴다. 끝 검사와 질문 카드 검사를 하지 않는다"},
    "tone": {"polite": "존댓말로 쓴다", "follow": "사용자가 반말이면 반말로 쓴다"},
    "confirm": {"big": "큰 쓰기 작업은 시작 확인을 받는다", "off": "의도 줄을 보여 주고 기다리지 않고 시작한다. 멈추는 문 셋은 그대로다"},
}
EFFORT_MAX_MEANS = {
    "xhigh": "최고 자리의 강도 상한을 xhigh로 제한한다",
    "max": "최고 자리에 max까지 허용한다 (모델이 지원하는 최고값으로 자동 보정)",
}
ALL_LEVELS = ("low", "medium", "high", "xhigh", "max", "ultra")
SUFFIX_RE = re.compile(r"^(.+)-(low|medium|high|xhigh|max|ultra)$")


def read(path, default):
    try:
        return json.loads(path.read_bytes())
    except FileNotFoundError:  # 꾸러미 밖에서 돌리면 환경을 모른다. 공통 이름만 보여 준다
        return default


TABLE = json.loads((ROOT / "grades.json").read_bytes())
HOSTS = read(ROOT / "hosts.json", {})  # 환경 → 그 환경의 기본 대응
THIS = read(ROOT / "host.json", {}).get("host")  # 이 꾸러미의 환경
CUSTOM = TABLE["custom"]
GRADES = [*TABLE["grades"], CUSTOM]
SLOTS = [slot["name"] for slot in TABLE["slots"]]
CELL = {"model": TABLE["models"], "effort": TABLE["efforts"]}  # 한 칸에 적는 것과 그 값
CELL_NAMES = {"model": "모델", "effort": "강도"}
EFFORT_ORDER = list(TABLE["effort-order"])
TIER_MIN = dict(TABLE["tier-min-effort"])
EFFORT_MAX_DEFAULT = TABLE["effort-max"]["default"]
EFFORT_MAX_CHOICES = list(TABLE["effort-max"]["choices"])


def grade_name(word):
    """접두어가 없어도 읽는다. 모르는 등급이면 None이다."""
    name = "harness-" + str(word).removeprefix("harness-")
    return name if name in GRADES else None


def is_name(value):
    """환경이 부르는 모델 이름으로 쓸 수 있는가. 적힌 그대로 쓰므로 한 줄짜리 글이기만 하면 된다."""
    return isinstance(value, str) and bool(value.strip()) and value.isprintable() and len(value) <= 200


def valid(data):
    """파일, 명령, 화면에서 온 설정 → (쓸 수 있는 것만 남긴 설정, 무시한 항목마다 한 줄)."""
    settings, notes = {"cells": {}, "models": {}}, []

    def ignore(where, value, why):
        notes.append(f"{where}: {json.dumps(value, ensure_ascii=False)} — {why}")

    def known(where, node, names, why):
        """node에서 이름을 아는 열쇠만 돌려준다. 나머지는 무시한 것으로 적는다."""
        if not isinstance(node, dict):
            ignore(where, node, "열쇠와 값의 묶음이 아니다")
            node = {}
        for key, value in node.items():
            if key in names:
                yield key, value
            else:
                ignore(f"{where}.{key}", value, why)

    if "grade" in data:
        if grade_name(data["grade"]):
            settings["grade"] = grade_name(data["grade"])
        else:
            ignore("grade", data["grade"], "모르는 등급이다")
    if "effort_max" in data:
        if data["effort_max"] in EFFORT_MAX_CHOICES:
            settings["effort_max"] = data["effort_max"]
        else:
            ignore("effort_max", data["effort_max"], f"쓸 수 있는 값은 {', '.join(EFFORT_MAX_CHOICES)}이다")
    for grade, row in known("cells", data.get("cells", {}), GRADES, "모르는 등급이다"):
        for slot, cell in known(f"cells.{grade}", row, SLOTS, "모르는 자리다"):
            for key, value in known(f"cells.{grade}.{slot}", cell, CELL, "model과 effort만 적는다"):
                if value in CELL[key]:
                    settings["cells"].setdefault(grade, {}).setdefault(slot, {})[key] = value
                else:
                    ignore(f"cells.{grade}.{slot}.{key}", value, "모르는 이름이다")
    chosen, wrong = home.choices(data)
    settings |= {key: value for key, value in chosen.items() if key in data}
    for key, value in wrong:
        ignore(key, value, f"쓸 수 있는 값은 {', '.join(CHOICES[key])}이다")
    for host, names in known("models", data.get("models", {}), HOSTS, "모르는 환경이다"):
        for model, value in known(f"models.{host}", names, CELL["model"], "모르는 모델 이름이다"):
            if is_name(value):
                settings["models"].setdefault(host, {})[model] = value
            else:
                ignore(f"models.{host}.{model}", value, "한 줄짜리 글이 아니다")
    return settings, notes


def on_disk():
    """설정 파일에 적힌 그대로. 파일이 없으면 {}, 읽지 못하면 None이다."""
    if not FILE.exists():
        return {}
    try:
        data = json.loads(FILE.read_bytes())
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def load():
    """설정 파일 → (설정, 무시한 항목, 파일이 없거나 읽지 못했으면 그 까닭). 읽기만 한다."""
    data = on_disk()
    if data is None:
        return valid({})[0], [f"{FILE.name}: JSON 객체로 읽지 못해 파일 전체를 무시했다"], "설정 파일을 읽지 못했다"
    return *valid(data), "" if FILE.exists() else "설정 파일이 없다"


def load_efforts():
    """동적 강도 캐시(<하네스 집>/harness/efforts.json)를 읽는다. 없거나 깨졌으면 {}이다."""
    try:
        raw = json.loads(EFFORTS_CACHE.read_bytes())
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    clean = {}
    for host, models in raw.items():
        if not isinstance(host, str) or not isinstance(models, dict):
            continue
        good = {}
        for name, values in models.items():
            if isinstance(name, str) and isinstance(values, list):
                picked = [v for v in values if isinstance(v, str) and v.strip()]
                if picked:
                    good[name] = picked
        if good:
            clean[host] = good
    return clean


def extract_efforts(facts):
    """환경의 list-efforts 명령으로 모델별 허용 강도를 읽는다. 없거나 실패하면 {}이다."""
    how = facts.get("list-efforts")
    if not isinstance(how, dict) or not how.get("command"):
        return {}
    try:
        found = subprocess.run(how["command"], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return {}
    if found.returncode != 0 or not found.stdout.strip():
        return {}
    fmt = how.get("format")
    if fmt == "json-models":
        try:
            payload = json.loads(found.stdout)
        except ValueError:
            return {}
        models = payload.get("models") if isinstance(payload, dict) else None
        if not isinstance(models, list):
            return {}
        out = {}
        for item in models:
            if not isinstance(item, dict):
                continue
            slug = item.get("slug")
            levels = item.get("supported_reasoning_levels")
            if not isinstance(slug, str) or not slug.strip() or not isinstance(levels, list):
                continue
            effs = list(dict.fromkeys(
                entry["effort"] for entry in levels
                if isinstance(entry, dict) and isinstance(entry.get("effort"), str) and entry["effort"].strip()
            ))
            if effs:
                out[slug] = effs
        return out
    if fmt == "json-variants":
        try:
            payload = json.loads(found.stdout)
        except ValueError:
            return {}
        items = payload.get("data") if isinstance(payload, dict) else payload
        if not isinstance(items, list):
            return {}
        out = {}
        for item in items:
            if not isinstance(item, dict):
                continue
            mid = item.get("id")
            pid = item.get("providerID")
            variants = item.get("variants")
            if not isinstance(mid, str) or not mid.strip() or not isinstance(variants, list):
                continue
            full = f"{pid}/{mid}" if isinstance(pid, str) and pid.strip() else mid
            effs = list(dict.fromkeys(
                entry["id"] for entry in variants
                if isinstance(entry, dict) and isinstance(entry.get("id"), str) and entry["id"].strip()
            ))
            if effs:
                out[full] = effs
        return out
    if fmt == "suffix-lines":
        grouped = {}
        for line in found.stdout.splitlines():
            parts = line.split()
            if not parts:
                continue
            matched = SUFFIX_RE.match(parts[0])
            if matched:
                grouped.setdefault(matched.group(1), set()).add(matched.group(2))
        return {
            base: [level for level in ALL_LEVELS if level in levels]
            for base, levels in grouped.items()
            if levels
        }
    return {}


def refresh_efforts(hosts_map=None):
    """이 컴퓨터에 설치된 환경의 list-efforts를 실행해 efforts.json 캐시를 갱신한다."""
    source = HOSTS if hosts_map is None else hosts_map
    cached = load_efforts()
    updated = dict(cached)
    counts = {}
    for host, facts in source.items():
        if "list-efforts" not in facts:
            continue
        cmd = facts.get("detect", {}).get("command", "")
        if cmd and not shutil.which(cmd):
            continue
        found = extract_efforts(facts)
        if found:
            updated[host] = found
            counts[host] = len(found)
    if updated != cached and updated:
        write(EFFORTS_CACHE, updated)
    return counts, updated


def allowed_efforts(host, facts, tier, model_value, cached):
    """모델별 허용 강도 목록과 판별에 사용한 모델 이름을 돌려준다.

    우선순위: 동적 캐시(efforts.json) → model-efforts → effort-patterns → effort-values.
    모델 이름이 호스트 기본 별칭 그대로이고 session-models에 대응 이름이 있으면 보조 후보로 함께 본다.
    """
    candidates = []
    if model_value:
        candidates.append(model_value)
    session_model = (facts.get("session-models") or {}).get(tier)
    default_model = (facts.get("models") or {}).get(tier)
    if session_model and model_value == default_model and session_model not in candidates:
        candidates.append(session_model)

    host_cache = cached.get(host, {}) if host else {}
    for name in candidates:
        if name in host_cache:
            return host_cache[name], name

    static = facts.get("model-efforts") or {}
    for name in candidates:
        if name in static:
            return static[name], name

    patterns = facts.get("effort-patterns") or []
    for name in candidates:
        for rule in patterns:
            if isinstance(rule, dict) and rule.get("match") and rule.get("efforts"):
                if re.search(rule["match"], name, re.I):
                    return rule["efforts"], name

    return facts.get("effort-values") or None, model_value


def resolve_effort(host, facts, tier, model_value, effort_name, effort_max, cached):
    """티어 최소 강도와 모델 허용 강도·effort_max 상한을 적용해 실제 강도 값을 푼다."""
    effort_map = facts.get("effort") or {}
    if not effort_map or effort_name not in effort_map:
        return None, None, None, model_value
    wanted = effort_max if effort_name == "최고" else effort_map[effort_name]

    tier_min = TIER_MIN.get(tier)
    raised_from = None
    target = wanted
    if tier_min in EFFORT_ORDER and wanted in EFFORT_ORDER and EFFORT_ORDER.index(wanted) < EFFORT_ORDER.index(tier_min):
        target = tier_min
        raised_from = wanted

    allowed, matched_model = allowed_efforts(host, facts, tier, model_value, cached)
    max_idx = EFFORT_ORDER.index(effort_max) if effort_max in EFFORT_ORDER else len(EFFORT_ORDER) - 1
    if allowed:
        usable = [v for v in EFFORT_ORDER if v in allowed and EFFORT_ORDER.index(v) <= max_idx]
    else:
        usable = [v for v in EFFORT_ORDER if EFFORT_ORDER.index(v) <= max_idx]
    if not usable:
        return target, raised_from, None, matched_model

    if target in usable:
        return target, raised_from, None, matched_model
    target_idx = EFFORT_ORDER.index(target) if target in EFFORT_ORDER else max_idx
    below = [v for v in usable if EFFORT_ORDER.index(v) <= target_idx]
    picked = below[-1] if below else usable[0]
    return picked, raised_from, target, matched_model


def rows(settings, grade, host=None, cached=None):
    """그 등급의 자리마다 모델과 강도, 그리고 그 환경에서 부르는 값. custom에서 비운 칸은 기본 등급의 칸이다."""
    base = TABLE["grades"].get(grade) or TABLE["grades"][TABLE["default"]]
    facts = HOSTS.get(host, {})
    names = facts.get("models", {}) | settings["models"].get(host, {})
    effort_max = settings.get("effort_max", EFFORT_MAX_DEFAULT)
    efforts_cache = load_efforts() if cached is None else cached
    if len(base) != len(TABLE["slots"]):  # 등급 표의 한 줄은 자리마다 한 칸이다. 3.9에는 zip의 strict가 없어서 따로 본다
        raise ValueError(f"등급 표의 {grade} 줄이 자리 수와 다르다")
    for slot, model in zip(TABLE["slots"], base):
        cell = {"model": model, "effort": slot["effort"]} | settings["cells"].get(grade, {}).get(slot["name"], {})
        model_value = names.get(cell["model"])
        effort_value, raised_from, capped_from, effort_model = resolve_effort(
            host, facts, cell["model"], model_value, cell["effort"], effort_max, efforts_cache
        )
        row = {
            "slot": slot["name"],
            "role": slot["role"],
            **cell,
            "model_value": model_value,
            "effort_value": effort_value,
        }
        if raised_from is not None:
            row["effort_raised_from"] = raised_from
        if capped_from is not None:
            row["effort_capped_from"] = capped_from
        if effort_model and effort_model != model_value:
            row["effort_model"] = effort_model
        yield row


def limits(host, built_rows=(), effort_max=EFFORT_MAX_DEFAULT):
    """표 아래에 붙이는 줄. 받지 않는 것, 권하는 세션 모델, 상한 설정, 티어 하한 올림, 모델 상한 낮춤 알림이다."""
    facts = HOSTS.get(host, {})
    refused = [name for key, name in CELL_NAMES.items() if key not in facts.get("subagent-accepts", CELL)]
    if refused:
        yield f"하위 에이전트를 띄울 때 이 환경에서 넘길 수 없는 것: {', '.join(refused)}. 넘길 수 있는 것만 넘긴다."
    if "session-models" in facts:
        yield "주 세션에 권하는 모델: " + ", ".join(f"{model} → {name}" for model, name in facts["session-models"].items())
    if effort_max != EFFORT_MAX_DEFAULT:
        yield f"최대 강도 상한: {effort_max} (설정 파일)"
    raised = [row for row in built_rows if row.get("effort_raised_from")]
    if raised:
        parts = [
            f"{row['slot']}({row.get('effort_model') or row['model_value']}: {row['effort_raised_from']} → {row['effort_value']})"
            for row in raised
        ]
        yield "티어 최소 강도로 올렸다: " + ", ".join(parts) + "."
    capped = [row for row in built_rows if row.get("effort_capped_from")]
    if capped:
        parts = [
            f"{row['slot']}({row.get('effort_model') or row['model_value']}: {row['effort_capped_from']} → {row['effort_value']})"
            for row in capped
        ]
        yield "모델이 받지 않는 강도를 받는 값 가운데 가장 높은 것으로 낮췄다: " + ", ".join(parts) + "."


def mapping(asked=None, hosts=(THIS,), loaded=None):
    """지금 매핑을 글로 돌려준다. 등급은 asked(세션 등급), 설정 파일, 기본값 순으로 정한다."""
    settings, notes, trouble = loaded or load()
    cached = load_efforts()
    effort_max = settings.get("effort_max", EFFORT_MAX_DEFAULT)
    if asked:
        grade, source = grade_name(asked), "세션 등급"
        if not grade:
            raise SystemExit(f"모르는 등급이다: {asked}. 쓸 수 있는 등급: {', '.join(GRADES)}")
    elif "grade" in settings:
        grade, source = settings["grade"], "설정 파일"
    else:
        grade, source = TABLE["default"], "기본값. " + (trouble or "설정 파일에 쓸 수 있는 등급이 없다")
    blocks = []
    for host in hosts:
        built = list(rows(settings, grade, host, cached=cached))
        lines = [f"환경: {host or '알 수 없음. 공통 이름만 보여 준다'}", "", "| 자리 | 맡는 일 | 모델 | 강도 |", "|---|---|---|---|"]
        for row in built:
            model, effort = (f"{row[key]} → {row[key + '_value']}" if row[key + "_value"] else row[key] for key in CELL)
            lines.append(f"| {row['slot']} | {row['role']} | {model} | {effort} |")
        blocks.append("\n".join(lines))
        if under := "\n".join(limits(host, built, effort_max)):
            blocks.append(under)
    if notes:
        blocks.append("\n".join(["무시한 설정 (기본값을 썼다):", *(f"- {note}" for note in notes)]))
    return f"등급: {grade} ({source})\n" + "\n\n".join(blocks) + "\n"


def tidy(settings):
    """파일에 적을 모양. 기본값과 같은 값은 빼고, custom은 쓰는 순간 다섯 칸을 다 적는다."""
    plain = valid({})[0]
    cells = {}
    for grade in settings["cells"] | ({CUSTOM: {}} if settings.get("grade") == CUSTOM else {}):
        base = {} if grade == CUSTOM else {row["slot"]: row for row in rows(plain, grade, cached={})}
        cells[grade] = {
            row["slot"]: cell
            for row in rows(settings, grade, cached={})
            if (cell := {key: row[key] for key in CELL if row[key] != base.get(row["slot"], {}).get(key)})
        }
    models = {
        host: {model: name for model, name in names.items() if name != HOSTS[host]["models"].get(model)}
        for host, names in settings["models"].items()
    }
    effort_max = settings.get("effort_max")
    out = {
        "grade": settings.get("grade"),
        "effort_max": effort_max if effort_max and effort_max != EFFORT_MAX_DEFAULT else None,
        "cells": {grade: row for grade, row in cells.items() if row},
        "models": {host: names for host, names in models.items() if names},
        **{key: settings[key] for key in CHOICES if settings.get(key, home.DEFAULTS[key]) != home.DEFAULTS[key]},
    }
    return {key: value for key, value in out.items() if value}


def pretty(data, indent=""):
    """손으로 읽고 고치기 좋은 JSON. 묶음을 품지 않은 묶음은 한 줄에 적는다. 그래서 등급의 한 칸이 한 줄이다."""
    if not isinstance(data, dict) or not any(isinstance(value, dict) for value in data.values()):
        return json.dumps(data, ensure_ascii=False)
    inner = indent + "  "
    lines = [f"{inner}{json.dumps(key, ensure_ascii=False)}: {pretty(value, inner)}" for key, value in data.items()]
    return "{\n" + ",\n".join(lines) + "\n" + indent + "}"


def write(path, data):
    """JSON을 옆에 쓴 뒤 한 번에 바꿔치기한다. 쓰다가 죽어도 반쯤 쓰인 파일이 남지 않는다."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, draft = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(pretty(data) + "\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(draft, path)
    except BaseException:
        os.unlink(draft)
        raise


def save(settings):
    """설정을 파일에 쓰고, 한 일을 줄마다 돌려준다. 맡은 열쇠만 바꾸고 다른 열쇠는 그대로 둔다."""
    old, done = on_disk(), [f"저장했다: {FILE}"]
    if old is None:  # 읽지 못하는 파일은 지우지 않고 옆에 남긴다
        kept = FILE.with_name(FILE.name + ".broken")
        os.replace(FILE, kept)
        old, done = {}, [*done, f"읽지 못한 설정 파일은 {kept}에 남겼다"]
    elif unusable := valid(old)[1]:
        done.append("못 쓰는 값은 지웠다: " + " / ".join(unusable))
    write(FILE, tidy(settings) | {key: value for key, value in old.items() if key not in KEYS})
    return done


def manners(settings):
    """답의 언어, 말투, 시작 확인과 최대 강도 상한을 글로 돌려준다."""
    lines = ["답과 시작 확인:"]
    for key in CHOICES:
        value = settings.get(key, home.DEFAULTS[key])
        lines.append(f"- {key}: {value} — {MEANS[key][value]}" + (" (기본값)" if value == home.DEFAULTS[key] else " (설정 파일)"))
    effort_max = settings.get("effort_max", EFFORT_MAX_DEFAULT)
    lines.append(
        f"- effort_max: {effort_max} — {EFFORT_MAX_MEANS[effort_max]}"
        + (" (기본값)" if effort_max == EFFORT_MAX_DEFAULT else " (설정 파일)")
    )
    return "\n".join(lines) + "\n"


def everything():
    """show가 찍는 글. 모든 환경의 지금 매핑과, 답과 시작 확인."""
    loaded = load()
    return mapping(hosts=list(HOSTS) or [None], loaded=loaded) + "\n" + manners(loaded[0])


def merge(into, piece):
    for key, value in piece.items():
        if isinstance(value, dict):
            merge(into.setdefault(key, {}), value)
        else:
            into[key] = value


def change(piece):
    """설정 한 조각을 고쳐 쓴다. 조각에 못 쓰는 값이 있으면 아무것도 쓰지 않고 멈춘다."""
    good, wrong = valid(piece)
    if wrong:
        usable = {
            "등급": GRADES,
            "자리": SLOTS,
            "모델": CELL["model"],
            "강도": CELL["effort"],
            "상한": EFFORT_MAX_CHOICES,
            "환경": HOSTS,
        }
        hint = " / ".join(f"{kind}: {', '.join(names)}" for kind, names in usable.items())
        raise SystemExit(f"바꾸지 않았다. {' / '.join(wrong)}\n쓸 수 있는 이름 — {hint}")
    settings = load()[0]
    merge(settings, good)
    return save(settings)


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="하네스 설정을 보여 주거나 바꾼다.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("show", help="모든 환경의 지금 매핑을 보여 준다. 읽기만 한다")
    grade = commands.add_parser("grade", help="기본 등급을 정한다")
    grade.add_argument("grade")
    emax = commands.add_parser("effort-max", help=f"최고 자리의 강도 상한을 정한다. 쓸 수 있는 값: {', '.join(EFFORT_MAX_CHOICES)}")
    emax.add_argument("value")
    cell = commands.add_parser("cell", help="한 등급의 한 칸을 정한다")
    for name in ("grade", "slot", "model", "effort"):
        cell.add_argument(name)
    model = commands.add_parser("model", help="환경이 부르는 모델 이름을 정한다")
    model.add_argument("model", help="공통 이름")
    model.add_argument("name", help="그 환경에서 부르는 이름")
    model.add_argument("--host", default=THIS, help="환경. 빼면 이 환경이다")
    commands.add_parser("refresh", help="설치된 환경 CLI에서 모델별 허용 강도 캐시를 갱신한다")
    for key, values in CHOICES.items():
        choice = commands.add_parser(key, help=f"{key}를 정한다. 쓸 수 있는 값: {', '.join(values)}")
        choice.add_argument("value")
    commands.add_parser("reset", help="등급, 상한, 칸, 모델 이름, 답과 시작 확인을 기본값으로 되돌린다")
    args = parser.parse_args()

    if args.command == "show":
        return print(everything(), end="")
    if args.command == "refresh":
        counts, _ = refresh_efforts()
        if counts:
            summary = ", ".join(f"{host} {count}개 모델" for host, count in counts.items())
            print(f"동적 강도 캐시를 갱신했다({EFFORTS_CACHE}): {summary}\n")
        else:
            print("동적 강도를 조회할 수 있는 환경이 없어 기본 규칙을 쓴다.\n")
        return print(mapping(hosts=(THIS,)), end="")
    if args.command in CHOICES:
        if args.value not in CHOICES[args.command]:
            raise SystemExit(f"바꾸지 않았다. {args.command}: {args.value}\n쓸 수 있는 값: {', '.join(CHOICES[args.command])}")
        done = change({args.command: args.value})
        return print("\n".join(done) + "\n\n" + manners(load()[0]), end="")
    host = THIS
    if args.command == "reset":
        done = save(valid({})[0])
    elif args.command == "grade":
        done = change({"grade": args.grade})
    elif args.command == "effort-max":
        done = change({"effort_max": args.value})
    elif args.command == "cell":
        grade = grade_name(args.grade) or args.grade
        done = change({"cells": {grade: {args.slot: {"model": args.model, "effort": args.effort}}}})
        if grade != load()[0].get("grade", TABLE["default"]):
            done.append(f"{grade}의 칸이다. 지금 기본 등급이 아니라서 아래 표에는 보이지 않는다.")
    else:
        host = args.host
        done = change({"models": {host: {args.model: args.name}}})
    print("\n".join(done) + "\n\n" + mapping(hosts=(host,)), end="")


if __name__ == "__main__":
    main()
