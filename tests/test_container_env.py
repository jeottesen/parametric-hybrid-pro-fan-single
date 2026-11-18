"""scripts/container-env: the podman tasks adapt to the machine: memory and core limits only where podman has the cgroup controllers, the workspace path is not hard-coded, and a proxy is used only where one answers."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *  # noqa: F403  (it sets the paths)

SCRIPT = Path("scripts/container-env").resolve()


def _run(snippet: str, controllers: str = "[cpuset cpu io memory pids]", env: dict | None = None) -> str:
    """what `snippet` prints after sourcing the helper, with a fake `podman info` that reports `controllers`"""
    with tempfile.TemporaryDirectory() as folder:
        fake = Path(folder) / "podman"
        fake.write_text(f'#!/bin/bash\necho "{controllers}"\n')
        fake.chmod(0o755)
        full_env = {**os.environ, "PATH": f"{folder}:{os.environ['PATH']}", **(env or {})}
        full_env.pop("PODMAN_LIMITS_WARNED", None)
        result = subprocess.run(
            ["bash", "-c", f'. "{SCRIPT}"; {snippet}'], capture_output=True, text=True, env=full_env, check=True
        )
        return result.stdout.strip() + "|" + result.stderr.strip()


class TestContainerEnv(unittest.TestCase):
    def test_limits_are_set_when_podman_has_the_controllers(self):
        out = _run('podman_limits 3g 0,1; echo "${LIMITS[*]}"')
        self.assertEqual(out, "--memory=3g --memory-swap=3g --cpuset-cpus=0,1|")

    def test_limits_are_left_out_with_a_warning_when_it_has_not(self):
        out, warning = _run('podman_limits 3g 0,1; echo "${LIMITS[*]}"', controllers="[cpu pids]").split("|")
        self.assertEqual(out, "")
        self.assertIn("memory limit", warning)
        self.assertIn("cores 0,1", warning)

    def test_the_workspace_is_not_hard_coded(self):
        self.assertTrue(_run("workspace_dir", env={"WORKSPACE": "/somewhere/else"}).startswith("/somewhere/else|"))

    def test_no_task_hard_codes_the_dev_vms_workspace(self):
        for path in [*Path("mise-tasks").rglob("*"), Path("scripts/py")]:
            if path.is_file():
                self.assertNotIn("/home/claude/workspace/", path.read_text(), str(path))


if __name__ == "__main__":
    unittest.main()
