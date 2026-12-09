import tempfile
import unittest
from pathlib import Path

from gogan.jobs.scheduler import Job, Scheduler
from tests.helpers import kst, memory_db


class SchedulerTest(unittest.TestCase):
    def setUp(self):
        self.conn = memory_db()
        self.folder = tempfile.TemporaryDirectory()
        self.ran = []
        jobs = [Job("often", 10, self.record("often")), Job("daily", 1440, self.record("daily"))]
        self.scheduler = Scheduler(jobs, Path(self.folder.name) / "state.json")

    def tearDown(self):
        self.conn.close()
        self.folder.cleanup()

    def record(self, name):
        def run(conn, config, now):
            self.ran.append(name)
            return "끝"

        return run

    def test_everything_runs_the_first_time(self):
        self.scheduler.run_pending(self.conn, None, kst("2026-11-03 09:00"))
        self.assertEqual(self.ran, ["often", "daily"])

    def test_jobs_wait_for_their_interval(self):
        self.scheduler.run_pending(self.conn, None, kst("2026-11-03 09:00"))
        self.scheduler.run_pending(self.conn, None, kst("2026-11-03 09:05"))
        self.scheduler.run_pending(self.conn, None, kst("2026-11-03 09:10"))
        self.assertEqual(self.ran, ["often", "daily", "often"])

    def test_a_failing_job_does_not_stop_the_rest(self):
        def boom(conn, config, now):
            raise RuntimeError("터짐")

        scheduler = Scheduler([Job("boom", 10, boom), Job("ok", 10, self.record("ok"))], Path(self.folder.name) / "other.json")
        with self.assertLogs("gogan.jobs", level="ERROR"):
            results = scheduler.run_pending(self.conn, None, kst("2026-11-03 09:00"))
        self.assertEqual([name for name, _ in results], ["boom", "ok"])
        self.assertEqual(self.ran, ["ok"])


if __name__ == "__main__":
    unittest.main()
