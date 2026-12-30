# moneylog

터미널에서 쓰는 작은 가계부다. 지출을 한 건씩 적고, 합계를 본다.

## 설치

파이썬 3.10 이상이면 된다. 따로 깔 것은 없다.

## 사용법

```
python cli.py add 2026-11-03 식비 12000 --memo "점심"
python cli.py total
```

기록은 실행한 폴더의 `moneylog.json`에 쌓인다. 설정은 `config.py`에서 고친다.

## 테스트

```
python -m unittest
```
