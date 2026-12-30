"""설정 읽기. 순서는 기본값 → 설정 파일(gogan.toml) → 환경 변수 → 명령줄 옵션이다."""
import os
import tomllib
from dataclasses import dataclass, field, replace
from pathlib import Path

DEFAULT_FILE = "gogan.toml"


@dataclass(frozen=True)
class Config:
    db_path: str = "var/gogan.db"
    # API 서버가 듣는 주소. 기본 포트는 8000이다.
    host: str = "127.0.0.1"
    port: int = 8080
    api_token: str = ""
    # 유통기한 알림을 며칠 전부터 낼지
    expiry_warn_days: int = 14
    # 발주 제안에 쓰는 출고 평균의 기간(일)
    usage_window_days: int = 30
    outbox_dir: str = "var/outbox"
    snapshot_hour: int = 1
    jobs: dict = field(default_factory=lambda: {"snapshot": 1440, "reorder": 1440, "expiry": 1440})


ENV = {
    "GOGAN_DB": ("db_path", str),
    "GOGAN_HOST": ("host", str),
    "GOGAN_PORT": ("port", int),
    "GOGAN_API_TOKEN": ("api_token", str),
    "GOGAN_OUTBOX": ("outbox_dir", str),
}

SECTIONS = {
    ("storage", "path"): "db_path",
    ("api", "host"): "host",
    ("api", "port"): "port",
    ("api", "token"): "api_token",
    ("alerts", "expiry_warn_days"): "expiry_warn_days",
    ("reorder", "usage_window_days"): "usage_window_days",
    ("jobs", "outbox_dir"): "outbox_dir",
    ("jobs", "snapshot_hour"): "snapshot_hour",
}


def load(path=None, env=None):
    """설정을 읽는다. path가 없으면 지금 폴더의 gogan.toml을 찾고, 그것도 없으면 기본값이다."""
    env = os.environ if env is None else env
    config = Config()
    file = Path(path) if path else Path(DEFAULT_FILE)
    if path and not file.is_file():
        raise FileNotFoundError(f"설정 파일이 없다: {path}")
    if file.is_file():
        config = _apply_file(config, tomllib.loads(file.read_text(encoding="utf-8")))
    for name, (attr, kind) in ENV.items():
        if env.get(name):
            config = replace(config, **{attr: kind(env[name])})
    return config


def _apply_file(config, data):
    changes = {}
    for (section, key), attr in SECTIONS.items():
        if key in data.get(section, {}):
            changes[attr] = data[section][key]
    intervals = data.get("jobs", {}).get("interval_minutes")
    if isinstance(intervals, dict):
        changes["jobs"] = {**config.jobs, **{name: int(value) for name, value in intervals.items()}}
    return replace(config, **changes)


def with_overrides(config, **overrides):
    """값이 None이 아닌 것만 덮어쓴다."""
    return replace(config, **{name: value for name, value in overrides.items() if value is not None})
