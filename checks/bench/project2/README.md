# 다락 (darak)

스터디룸과 회의실을 시간 단위로 빌려주는 곳의 예약과 청구 도구다.
방, 회원, 쿠폰, 예약, 장부, 후불 회원의 월말 청구서를 JSON 파일 하나에 담는다.
카운터에서는 명령줄로 쓰고, 예약 페이지는 작은 HTTP 앱(WSGI)에 붙는다. 파이썬 표준 라이브러리만 쓴다.

## 시작

```bash
python -m darak load data/sample/seed.json                 # 예시 방, 회원, 쿠폰
python -m darak room list
python -m darak book A kim "2026-12-14 10:00" 11:00        # 회의실 A를 한 시간
python -m darak receipt 1
```

자료 파일은 `--data 파일`이나 환경 변수 `DARAK_DATA`로 바꾼다. 기본은 `var/darak.json`이고 나머지 설정은 `darak.toml`에 있다.
환경 변수 `DARAK_NOW="YYYY-MM-DD HH:MM"`을 주면 지금 시각 대신 그 시각을 쓴다.

## 명령

```text
room add ID 이름 --hourly 20000 [--capacity 4]     room list [--all] [--json]     room retire ID
member add ID 이름 [--phone 번호] [--postpaid]      member list [--json]
coupon add 코드 --amount 3000|--percent 10 [--expires YYYY-MM-DD]                 coupon list [--json]

quote 방 "YYYY-MM-DD HH:MM" HH:MM [--json]                       견적만 본다
book 방 회원 "YYYY-MM-DD HH:MM" HH:MM [--coupon 코드] [--json]
booking show 번호 [--json]     booking list [--date YYYY-MM-DD] [--member ID] [--json]
receipt 번호                   extend 번호 HH:MM               checkout 번호 [--at HH:MM]
cancel 번호 [--json]           doorlog 파일.csv                 출입 기록으로 후불 예약을 체크아웃

settle YYYY-MM [--json]        후불 회원의 월말 정산
report usage YYYY-MM [--json]  ledger list [--booking 번호] [--json]
load 파일.json                 serve [--host 127.0.0.1] [--port 8000]
```

- 시각은 그 지점의 벽시계 시각이다. 끝 시각은 `HH:MM`만 적으면 시작한 날이다.
- 종료 코드는 성공 0, 처리 오류 1, 잘못된 사용법 2다.
- 요금, 결제, 취소 규칙은 [docs/policies.md](docs/policies.md)에 있다.

## HTTP

`python -m darak serve`가 띄운다. 다른 서버에 붙일 때는 `darak.web.app`을 WSGI 앱으로 쓴다.

```text
GET  /rooms
GET  /quote?room=A&start=2026-12-14 10:00&end=11:30
POST /bookings                       {"room", "member", "start", "end", "coupon"?}
GET  /bookings/<번호>
POST /bookings/<번호>/cancel
GET  /bookings/<번호>/cancel-quote    지금 취소하면 수수료와 환불이 얼마인지
GET  /reports/usage?month=2026-12
```

## 개발

```bash
python -m unittest
```

테스트는 `tests/`에 있고 자료 파일은 임시 폴더에 만든다.
