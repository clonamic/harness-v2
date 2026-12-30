"""로그 설정. 주기 작업과 서버가 쓴다. 명령줄 명령은 결과를 직접 찍는다."""
import logging
import sys

FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def setup(level="INFO", stream=None):
    """루트 로거를 한 번만 설정한다."""
    root = logging.getLogger("gogan")
    if root.handlers:
        root.setLevel(level)
        return root
    handler = logging.StreamHandler(stream or sys.stderr)
    handler.setFormatter(logging.Formatter(FORMAT, datefmt="%Y-%m-%d %H:%M:%S"))
    root.addHandler(handler)
    root.setLevel(level)
    root.propagate = False
    return root


def get(name):
    return logging.getLogger(f"gogan.{name}")
