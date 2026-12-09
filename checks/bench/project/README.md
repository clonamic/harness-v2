# 곳간 (gogan)

작은 가게를 위한 재고 관리 도구다. 품목, 입출고, 로트와 유통기한, 발주서를 SQLite 파일 하나에 담는다.
명령줄로 쓰고, 다른 도구가 붙을 수 있게 작은 HTTP API도 연다. 파이썬 표준 라이브러리만 쓴다.

지금 버전은 0.6.0이다.

## 시작

```bash
python -m gogan init                                  # var/gogan.db를 만든다
python -m gogan import items data/sample/items.csv    # 샘플 품목
python -m gogan import movements data/sample/movements.csv
python -m gogan stock show
```

DB 파일은 `--db 파일`이나 환경 변수 `GOGAN_DB`로 바꾼다. 나머지 설정은 `gogan.toml`에 있다.

## 명령

```text
item add SKU 이름 [--unit EA] [--pack-size 12] [--reorder-point 24] [--reorder-qty 48] [--supplier 번호] [--cost 4200]
item list [--all] [--json]          item show SKU          item update SKU [...]
item archive SKU                    item unarchive SKU
supplier add 이름 [--lead-days 3]    supplier list

stock show [SKU] [--json]
stock receive SKU 수량 [--lot 번호 --expires YYYY-MM-DD] [--ref 참조] [--at "YYYY-MM-DD HH:MM"]
stock ship SKU 수량 [--ref 참조] [--at ...]
stock adjust SKU ±수량 --reason 실사|파손|분실|기타
stock history SKU [--date YYYY-MM-DD] [--limit 20] [--json]

report monthly YYYY-MM [--json]     report daily [YYYY-MM-DD] [--json]
report low [--json]                 report value [--json]
report expiring [--days 14] [--today YYYY-MM-DD] [--json]

import items 파일.csv                import movements 파일.csv
import orders 파일.csv
export items 파일.csv                export movements 파일.csv [--from 날짜] [--to 날짜]

po create 공급처번호 SKU:수량 ...     po list [--status open]     po receive 번호     po cancel 번호
job run snapshot|reorder|expiry [--date 날짜] [--apply] [--json]
job loop [--once]                   serve [--host 127.0.0.1] [--port 8080]
```

- 수량은 낱개로 적거나 `3BOX`처럼 박스로 적는다. 박스는 품목의 박스 입수(`pack_size`)로 낱개가 된다. 재고는 늘 낱개로 센다.
- 시각은 한국 시간으로 적고 본다. 하루와 한 달의 경계도 한국 시간이다. 저장은 UTC로 한다.
- 종료 코드는 성공 0, 처리 오류 1, 잘못된 사용법 2다.

## CSV

`export items`가 쓰는 열은 이렇다.

```text
sku,name,unit,pack_size,reorder_point,reorder_qty,supplier_id,unit_cost,stock
```

보관한 품목은 빠지고 SKU순으로 나온다. `stock`은 내보내는 때의 재고다.

`import items`는 `sku,name`이 꼭 있어야 하고 `unit,pack_size,reorder_point,reorder_qty,unit_cost,supplier`는 있으면 쓴다.
이미 있는 SKU는 적힌 칸만 고친다. 그래서 같은 파일을 다시 넣어도 된다. `supplier`는 공급처 이름이다.

`import movements`와 `export movements`의 열은 `at,sku,kind,qty,ref,note`다. `kind`는 `in`, `out`, `adjust`다.
`import orders`의 열은 `order_no,sku,qty`이고 `at`은 있으면 쓴다. 주문 하나는 통째로 출고되거나 전혀 출고되지 않는다.
나쁜 줄은 건너뛰고 나머지를 넣은 뒤, 건너뛴 줄 번호와 까닭을 끝에 알린다.

## API

`python -m gogan serve`로 띄운다. `gogan.toml`의 `[api] token`을 적으면 `Authorization: Bearer <토큰>`이 있어야 받는다.

| 메서드와 경로 | 하는 일 |
|---|---|
| `GET /api/items?archived=0` | 품목 목록 |
| `POST /api/items`, `GET`·`PATCH /api/items/<sku>` | 품목 더하기, 보기, 고치기 |
| `GET /api/stock`, `GET /api/stock/<sku>` | 재고 |
| `POST /api/movements` | 입고, 출고, 조정 (`{"sku": "A-100", "kind": "out", "qty": 3}`) |
| `GET /api/movements?date=YYYY-MM-DD&sku=` | 그날의 기록 |
| `GET /api/reports/monthly?month=YYYY-MM`, `/api/reports/low`, `/api/reports/reorder`, `/api/reports/expiring` | 리포트 |

## 주기 작업

`job loop`가 `gogan.toml`의 간격대로 셋을 돌린다. 하나씩 돌리려면 `job run`을 쓴다.

- `snapshot`: 어제의 마감 재고를 품목별로 적는다. 다시 돌려도 같은 결과다.
- `reorder`: 재주문점 이하로 내려간 품목의 발주를 제안한다. `--apply`를 주면 공급처별 발주서를 만든다.
- `expiry`: 유통기한이 가까운 로트를 `var/outbox/`에 파일로 남긴다.

## 개발

```bash
python -m unittest            # 전체 테스트
python -m unittest tests.test_shipping -v
```

코드는 `gogan/` 아래에 층별로 있다. `domain`(규칙) → `storage`(SQLite) → `services`(업무 흐름) → `api`, `cli`, `jobs`(바깥).
자세한 것은 `docs/architecture.md`, 지킬 것은 `CONTRIBUTING.md`에 있다.
