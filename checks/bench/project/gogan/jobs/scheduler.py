"""주기 작업을 간격에 맞춰 돌린다. 마지막으로 돈 시각은 상태 파일에 적는다."""
import json
import time
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Callable

from gogan.jobs import daily_snapshot, expiry_job, reorder_job
from gogan.util import log, timeutil

logger = log.get("jobs")


@dataclass
class Job:
    name: str
    interval_minutes: int
    run: Callable  # (conn, config, now) -> 한 줄 요약


def default_jobs(config):
    """설정에 적힌 간격으로 작업 셋을 만든다."""

    def snapshot(conn, config, now):
        day, count = daily_snapshot.run(conn, now=now)
        return f"{day.isoformat()} 마감 재고 {count}품목"

    def reorder(conn, config, now):
        result = reorder_job.run(conn, dry_run=True)
        return f"발주 제안 {len(result['suggestions'])}건"

    def expiry(conn, config, now):
        rows, _path = expiry_job.run(conn, config, today=timeutil.business_day(now))
        return f"유통기한 임박 {len(rows)}건"

    runners = {"snapshot": snapshot, "reorder": reorder, "expiry": expiry}
    return [Job(name, int(config.jobs.get(name, 1440)), run) for name, run in runners.items()]


def state_path(config):
    return Path(config.outbox_dir).parent / "jobs-state.json"


class Scheduler:
    def __init__(self, jobs, state_file):
        self.jobs = list(jobs)
        self.state_file = Path(state_file)

    def _load(self):
        try:
            return json.loads(self.state_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _save(self, state):
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    def due(self, now=None):
        """지금 돌 차례인 작업들. 한 번도 돌지 않은 작업은 바로 차례다."""
        now = now or timeutil.now()
        state, ready = self._load(), []
        for job in self.jobs:
            last = state.get(job.name)
            if last is None or timeutil.from_storage(last) + timedelta(minutes=job.interval_minutes) <= now:
                ready.append(job)
        return ready

    def run_pending(self, conn, config, now=None):
        """차례가 된 작업을 돌린다. (이름, 요약) 목록을 돌려준다. 작업 하나가 실패해도 나머지는 돈다."""
        now = now or timeutil.now()
        results = []
        for job in self.due(now):
            try:
                summary = job.run(conn, config, now)
            except Exception as error:  # 작업의 실패가 다른 작업을 막지 않게 한다
                logger.exception("작업 실패: %s", job.name)
                results.append((job.name, f"실패: {error}"))
                continue
            state = self._load()
            state[job.name] = timeutil.to_storage(now)
            self._save(state)
            results.append((job.name, summary))
        return results

    def loop(self, connect, config, sleep=time.sleep, tick_seconds=60, rounds=None):
        """tick_seconds마다 차례가 된 작업을 돌린다. rounds를 주면 그만큼만 돈다(테스트용)."""
        done = 0
        while rounds is None or done < rounds:
            conn = connect()
            try:
                for name, summary in self.run_pending(conn, config):
                    logger.info("%s: %s", name, summary)
            finally:
                conn.close()
            done += 1
            if rounds is None or done < rounds:
                sleep(tick_seconds)
