"""지금 매핑. 자리마다 이 환경에서 어떤 모델과 추론 강도가 되는지 보여 준다.

    python3 -I scripts/mapping.py [--grade harness-high]

등급은 --grade(세션 등급), 설정 파일의 grade, 기본값 순으로 정한다.
읽기만 한다. 설정 파일을 읽고 푸는 일은 옆의 settings.py가 한다.
"""
import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # 꾸러미 폴더에 __pycache__를 남기지 않는다
sys.path.insert(0, str(Path(__file__).resolve().parent))
import settings  # noqa: E402

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="자리마다 지금 어떤 모델과 강도가 되는지 보여 준다.")
    parser.add_argument("--grade", help="세션 등급. harness-max, harness-high, harness-std, harness-lite")
    sys.stdout.buffer.write(settings.mapping(parser.parse_args().grade).encode("utf-8"))
