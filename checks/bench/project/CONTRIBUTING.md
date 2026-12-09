# 지킬 것

- 파이썬 표준 라이브러리만 쓴다. 의존성을 더하지 않는다.
- 층을 거스르지 않는다. `domain`은 다른 층을 부르지 않는다. `storage`는 `domain`만 부른다. `services`가 업무 규칙(검사, 트랜잭션)을 갖고, `api`·`cli`·`jobs`는 입력을 읽어 `services`에 넘기고 결과를 보여 주기만 한다.
- 재고를 바꾸는 일은 `services`를 거친다. 검사 없이 `MovementsRepo.add`를 바로 부르는 코드를 새로 쓰지 않는다.
- 여러 줄을 쓰는 일은 `storage.db.transaction()`으로 묶는다. 중간에 실패하면 아무것도 남지 않아야 한다.
- 스키마를 바꾸면 `storage/migrations.py` 끝에 단계를 더한다. 이미 나간 단계와 `schema.py`는 고치지 않는다. 이미 쓰고 있는 DB 파일이 그대로 열려야 한다.
- `storage/legacy_store.py`는 새 코드에서 부르지 않는다. 0.8에서 지운다.
- 시각은 `util.timeutil`로만 다룬다. 저장은 UTC, 업무 경계(하루, 한 달)는 한국 시간이다.
- 버그를 고치면 그 버그를 다시 잡는 테스트를 함께 넣는다. 기능을 더하면 그 기능의 테스트를 넣는다.
- 사용자에게 보이는 것이 바뀌면 `CHANGELOG.md`의 `Unreleased`에 한 줄 적고, 명령이나 옵션이 바뀌면 `README.md`도 맞춘다.
- 버전(`gogan/__init__.py`)은 배포할 때만 올린다.

## 테스트

```bash
python -m unittest
```

테스트는 `tests/`에 있고 `unittest`만 쓴다. DB가 필요한 테스트는 `tests/helpers.py`의 `memory_db()`로 메모리 DB를 연다.
