"""scripts/guard (the portable watchdog): exit codes pass through, limits kill and say why. Would have caught: a CI runner without the workspace guard failing every pipeline step."""

import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *

GUARD = os.path.join(ROOT, "scripts/guard")


def guard(*args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, GUARD_FALLBACK="1")  # the fallback, even where the workspace guard exists
    return subprocess.run([GUARD, *args], capture_output=True, text=True, env=env, timeout=60)


class TestGuard(unittest.TestCase):
    def test_exit_code_and_output_pass_through(self) -> None:
        r = guard("--", sys.executable, "-c", "print('hi'); raise SystemExit(3)")
        self.assertEqual(r.returncode, 3)
        self.assertIn("hi", r.stdout)
        self.assertIn("reason=ok", r.stderr)

    def test_time_limit_kills_the_command(self) -> None:
        r = guard("--time", "1", "--", "sleep", "30")
        self.assertEqual(r.returncode, 124)
        self.assertIn("reason=time", r.stderr)

    def test_memory_limit_kills_the_command(self) -> None:
        r = guard("--mem", "30", "--", sys.executable, "-c", "x = bytearray(300 * 2**20); import time; time.sleep(5)")
        self.assertEqual(r.returncode, 124)
        self.assertIn("reason=mem", r.stderr)

    def test_cpus_and_threads_reach_the_command(self) -> None:
        code = "import os; print(sorted(os.sched_getaffinity(0)), os.environ['OMP_NUM_THREADS'])"
        r = guard("--cpus", "0", "--threads", "1", "--", sys.executable, "-c", code)
        self.assertEqual(r.stdout.strip(), "[0] 1")


if __name__ == "__main__":
    unittest.main()
