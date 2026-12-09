"""설정 읽기. 프로젝트 맨 위의 darak.toml을 읽는다. 환경 변수가 있으면 그것이 먼저다."""
import os
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = {
    "data": {"path": "var/darak.json"},
    "hours": {"open": "08:00", "close": "23:00"},
    "web": {"host": "127.0.0.1", "port": 8000},
}


def load(path=None):
    """설정 전체. 파일에 없는 값은 기본값으로 채운다."""
    path = Path(path or os.environ.get("DARAK_CONFIG") or ROOT / "darak.toml")
    config = {key: dict(value) for key, value in DEFAULTS.items()}
    if path.is_file():
        with path.open("rb") as handle:
            for key, value in tomllib.load(handle).items():
                config.setdefault(key, {}).update(value)
    return config


def data_path(explicit=None):
    """자료 파일의 자리. 명령줄의 값, DARAK_DATA, 설정 순서로 본다."""
    if explicit:
        return Path(explicit)
    if os.environ.get("DARAK_DATA"):
        return Path(os.environ["DARAK_DATA"])
    path = Path(load()["data"]["path"])
    return path if path.is_absolute() else ROOT / path


def opening_hours():
    """("08:00", "23:00") 꼴."""
    hours = load()["hours"]
    return hours["open"], hours["close"]
