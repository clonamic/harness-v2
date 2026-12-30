# 구조

```text
gogan/
  domain/     규칙과 자료 구조. 다른 층을 모른다.
              sku(품목 코드), quantity(수량과 단위), money(금액), valuation(재고 금액), reorder(발주 제안), models, errors
  storage/    SQLite. 표마다 저장소 클래스가 하나씩 있다.
              db(연결, 트랜잭션), schema(처음 표), migrations(그 뒤의 단계), *_repo, legacy_store(옛 함수, 0.8에서 지움)
  services/   업무 흐름. 검사와 트랜잭션은 여기서 한다.
              receiving(입고), shipping(출고), adjustments(조정), purchasing(발주), reports, alerts, importer, exporter
  api/        HTTP. app.handle()이 요청 하나를 처리한다.
  cli/        명령줄. 묶음마다 commands_*.py가 하나다.
  jobs/       주기 작업. scheduler가 간격을 재고 daily_snapshot, reorder_job, expiry_job을 돌린다.
  util/       timeutil(시각), textutil(표 찍기), csvutil, config, log
```

## 재고

재고 수량은 어디에도 적어 두지 않는다. 입출고 기록(`movements`)을 더해서 구한다.
입고는 더하고 출고는 빼고 조정은 부호대로 더한다. 그래서 기록만 맞으면 재고는 늘 맞는다.

일일 스냅샷(`snapshots`)은 빠르게 보려고 적어 두는 사본이다. 진실은 입출고 기록이다.

## 시각

저장은 UTC 문자열(`2026-11-01T05:40:00Z`)이고, 사람이 적고 보는 시각과 업무 경계는 한국 시간이다.
하루의 범위와 한 달의 범위는 `util.timeutil`의 `day_bounds`, `month_bounds`가 준다. 범위는 [시작, 끝)이다.

## 스키마

DB 파일의 버전은 `PRAGMA user_version`에 있다. `storage.db.open_db()`가 열 때마다 돌지 않은 단계를 돌린다.
단계는 `storage/migrations.py`에 번호순으로 쌓는다.

| 버전 | 내용 |
|---|---|
| 1 | 품목, 공급처, 입출고 |
| 2 | 로트와 유통기한 |
| 3 | 일일 스냅샷 |
| 4 | 발주서 |
| 5 | 품목 보관 표시 |
