"""Lab: systemd service units, drop-ins, journalctl, and diagnosing failed services."""

from __future__ import annotations

import os
import random
import shutil
import time
from pathlib import Path

from linux_practice_labs.labs.base import Lab, LabContext, Task, Grade, token, chown_student
from linux_practice_labs.util import run, read_text

# Host-specific settings kept in one place for future multi-host portability.
HOST_CONFIG = {
    "target_host": "localhost",
    "systemd_unit_dir": Path("/etc/systemd/system"),
    "systemctl_bin": "systemctl",
    "journalctl_bin": "journalctl",
}


def _systemctl(*args: str, check: bool = False):
    return run([HOST_CONFIG["systemctl_bin"], *args], check=check)


def _unit_prop(unit: str, prop: str) -> str:
    res = _systemctl("show", "-p", prop, "--value", unit)
    return res.stdout.strip()


class SystemdLab(Lab):
    id = "systemd"
    title = "systemd services and journald"
    topic = "systemd"
    difficulty = "intermediate"
    summary = "Author service units, manage enable/start and drop-ins, query journalctl, and fix failed services."
    skills = ["systemd-unit", "systemctl-enable", "systemd-dropin", "journalctl", "systemctl-disable", "break-fix"]
    distro_notes = (
        "systemd unit files in /etc/systemd/system, drop-in overrides (.d/*.conf), "
        "systemctl, and journalctl behave identically on Ubuntu, Debian, RHEL, and Fedora."
    )
    scenario = (
        "You are managing application services on an Ubuntu server. You need to deploy a new "
        "worker service, enable it at boot, add a restart policy via a drop-in override, pull "
        "an error code from a service's journal logs, disable a noisy service, and diagnose and "
        "repair a service that fails to start."
    )
    root_reason = (
        "This lab creates temporary lpl-prefixed systemd units under /etc/systemd/system, "
        "starts them under systemd, queries journald, and removes all lab units on cleanup."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        return {
            "token": mark,
            "worker_unit": f"lpl-worker-{mark}.service",
            "logger_unit": f"lpl-logger-{mark}.service",
            "noisy_unit": f"lpl-noisy-{mark}.service",
            "broken_unit": f"lpl-broken-{mark}.service",
            "err_code": f"JLOG-{mark.upper()}-{rng.randint(100, 999)}",
        }

    def setup(self, ctx: LabContext) -> None:
        work = ctx.workdir
        mark = ctx.var("token")
        unit_dir: Path = HOST_CONFIG["systemd_unit_dir"]

        (work / "bin").mkdir()
        (work / "state").mkdir()
        (work / "answers").mkdir()
        shutil.copyfile(self.data_dir / "README.txt", work / "README.txt")

        worker_unit = ctx.var("worker_unit")
        logger_unit = ctx.var("logger_unit")
        noisy_unit = ctx.var("noisy_unit")
        broken_unit = ctx.var("broken_unit")

        # Track all four units before creating any of them.
        for u in (worker_unit, logger_unit, noisy_unit, broken_unit):
            ctx.track("systemd_unit", name=u, unit_dir=str(unit_dir))

        # Task 1-3 worker script
        worker_sh = work / "bin" / "worker.sh"
        worker_sh.write_text(
            "#!/usr/bin/env bash\n"
            f"echo 'STARTED-{mark}' > {str(work / 'state' / 'worker.out')!r}\n"
            "while true; do sleep 5; done\n",
            encoding="utf-8",
        )
        os.chmod(worker_sh, 0o755)

        # Task 4 logger script & oneshot service
        logger_sh = work / "bin" / "logger.sh"
        logger_sh.write_text(
            "#!/usr/bin/env bash\n"
            "echo '<6>Lab logger service starting'\n"
            "echo '<4>Lab logger noticed high queue depth'\n"
            f"echo '<3>Critical failure code: {ctx.var('err_code')}'\n"
            "echo '<6>Lab logger finished'\n",
            encoding="utf-8",
        )
        os.chmod(logger_sh, 0o755)

        # Task 5 noisy script
        noisy_sh = work / "bin" / "noisy.sh"
        noisy_sh.write_text(
            "#!/usr/bin/env bash\n"
            "while true; do sleep 5; done\n",
            encoding="utf-8",
        )
        os.chmod(noisy_sh, 0o755)

        # Task 6 real app script (broken unit points to app-missing.sh instead)
        app_real = work / "bin" / "app-real.sh"
        app_real.write_text(
            "#!/usr/bin/env bash\n"
            f"echo 'APP-OK-{mark}' > {str(work / 'state' / 'app.out')!r}\n"
            "while true; do sleep 5; done\n",
            encoding="utf-8",
        )
        os.chmod(app_real, 0o755)

        chown_student(work, ctx.student)
        os.chmod(work, 0o755)

        # Write seed units for tasks 4, 5, 6
        (unit_dir / logger_unit).write_text(
            "[Unit]\n"
            "Description=Linux Practice Labs journal logger\n\n"
            "[Service]\n"
            "Type=oneshot\n"
            "StandardOutput=journal\n"
            "SyslogLevelPrefix=yes\n"
            f"ExecStart={logger_sh}\n",
            encoding="utf-8",
        )

        (unit_dir / noisy_unit).write_text(
            "[Unit]\n"
            "Description=Linux Practice Labs noisy service\n\n"
            "[Service]\n"
            "Type=simple\n"
            f"ExecStart={noisy_sh}\n\n"
            "[Install]\n"
            "WantedBy=multi-user.target\n",
            encoding="utf-8",
        )

        (unit_dir / broken_unit).write_text(
            "[Unit]\n"
            "Description=Linux Practice Labs broken application service\n\n"
            "[Service]\n"
            "Type=simple\n"
            f"ExecStart={work}/bin/app-missing.sh\n",
            encoding="utf-8",
        )

        _systemctl("daemon-reload", check=True)
        _systemctl("start", logger_unit, check=True)
        run([HOST_CONFIG["journalctl_bin"], "--sync"], check=False)
        _systemctl("enable", "--now", noisy_unit, check=True)
        # Attempt to start broken unit so it enters failed state and logs to journal
        _systemctl("start", broken_unit, check=False)
        run([HOST_CONFIG["journalctl_bin"], "--sync"], check=False)

    def tasks(self, ctx: LabContext) -> list[Task]:
        work = ctx.workdir
        mark = ctx.var("token")
        unit_dir = HOST_CONFIG["systemd_unit_dir"]
        worker_unit = ctx.var("worker_unit")
        logger_unit = ctx.var("logger_unit")
        noisy_unit = ctx.var("noisy_unit")
        broken_unit = ctx.var("broken_unit")
        return [
            Task(
                1,
                "Create and start a systemd service",
                (
                    f"Create {unit_dir}/{worker_unit} as a Type=simple service with "
                    f"ExecStart={work}/bin/worker.sh. Reload systemd and start {worker_unit} "
                    f"so it is active and creates {work}/state/worker.out."
                ),
                ["systemd-unit"],
                "Practise authoring [Unit] and [Service] sections, running systemctl daemon-reload, and starting units.",
                [
                    f"Write [Unit], [Service] (Type=simple, ExecStart={work}/bin/worker.sh) to {unit_dir}/{worker_unit}.",
                    f"Run: sudo systemctl daemon-reload && sudo systemctl start {worker_unit}",
                ],
            ),
            Task(
                2,
                "Enable the service at boot",
                (
                    f"Add an [Install] section with WantedBy=multi-user.target to "
                    f"{unit_dir}/{worker_unit}, reload systemd, and enable {worker_unit}."
                ),
                ["systemctl-enable"],
                "Practise enabling units for boot with [Install] WantedBy=multi-user.target and systemctl enable.",
                [
                    f"Add '[Install]\nWantedBy=multi-user.target' to {unit_dir}/{worker_unit}.",
                    f"Run: sudo systemctl daemon-reload && sudo systemctl enable {worker_unit}",
                ],
            ),
            Task(
                3,
                "Configure a restart policy with a drop-in override",
                (
                    f"Create a systemd drop-in override under {unit_dir}/{worker_unit}.d/ "
                    f"(for example using 'sudo systemctl edit {worker_unit}') that sets "
                    f"Restart=on-failure, RestartSec=2, and Environment=LAB_TAG={mark} under [Service]. "
                    f"Reload systemd and restart {worker_unit}."
                ),
                ["systemd-dropin"],
                "Practise non-destructive unit overrides with systemctl edit and .service.d/*.conf drop-ins.",
                [
                    f"Create {unit_dir}/{worker_unit}.d/override.conf with [Service], Restart=on-failure, RestartSec=2, Environment=LAB_TAG={mark}.",
                    f"Run: sudo systemctl daemon-reload && sudo systemctl restart {worker_unit}",
                ],
            ),
            Task(
                4,
                "Find an error code with journalctl",
                (
                    f"Inspect the journal logs for {logger_unit} at priority 'err' (using "
                    f"journalctl -u {logger_unit} -p err --since '1 hour ago'). Write only the "
                    f"JLOG-... error code to {work}/answers/journal-err.txt."
                ),
                ["journalctl"],
                "Practise filtering journald logs with -u (unit), -p (priority), and --since.",
                [
                    f"Run: sudo journalctl -u {logger_unit} -p err --since '1 hour ago' --no-pager",
                    f"Copy only the JLOG-... token into {work}/answers/journal-err.txt.",
                ],
            ),
            Task(
                5,
                "Stop and disable a noisy service",
                (
                    f"The service {noisy_unit} is currently running and enabled at boot. "
                    f"Stop it and disable it."
                ),
                ["systemctl-disable"],
                "Practise stopping and disabling services in one step with systemctl disable --now.",
                [
                    "Use systemctl stop and systemctl disable, or combine them with --now.",
                    f"Run: sudo systemctl disable --now {noisy_unit}",
                ],
            ),
            Task(
                6,
                "Diagnose and repair a failing service",
                (
                    f"The service {broken_unit} failed to start. Check its logs with "
                    f"'journalctl -u {broken_unit}' to see why, fix {unit_dir}/{broken_unit} "
                    f"to run the real script in {work}/bin/, reload systemd, and start {broken_unit} "
                    f"so it stays active and writes {work}/state/app.out."
                ),
                ["journalctl", "systemd-unit", "break-fix"],
                "Practise diagnosing failed units with systemctl status and journalctl -u, then fixing ExecStart.",
                [
                    f"Run: sudo journalctl -u {broken_unit} --no-pager  and list {work}/bin/.",
                    f"Change ExecStart= in {unit_dir}/{broken_unit} to {work}/bin/app-real.sh, then run: sudo systemctl daemon-reload && sudo systemctl restart {broken_unit}",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        work = ctx.workdir
        mark = ctx.var("token")
        unit_dir: Path = HOST_CONFIG["systemd_unit_dir"]
        worker_unit = ctx.var("worker_unit")
        noisy_unit = ctx.var("noisy_unit")
        broken_unit = ctx.var("broken_unit")

        if number == 1:
            unit_file = unit_dir / worker_unit
            if not unit_file.is_file():
                return Grade(False, f"{unit_file} does not exist.")
            active = _systemctl("is-active", worker_unit).stdout.strip()
            if active != "active":
                return Grade(False, f"{worker_unit} is '{active}', expected 'active'.")
            out = (read_text(work / "state" / "worker.out") or "").strip()
            if f"STARTED-{mark}" not in out:
                return Grade(False, f"state/worker.out does not contain STARTED-{mark}.")
            return Grade(True, f"{worker_unit} is created, active, and running worker.sh.")

        if number == 2:
            enabled = _systemctl("is-enabled", worker_unit).stdout.strip()
            if enabled != "enabled":
                return Grade(False, f"{worker_unit} is '{enabled}', expected 'enabled'.")
            return Grade(True, f"{worker_unit} is enabled at boot.")

        if number == 3:
            dropin_dir = unit_dir / f"{worker_unit}.d"
            confs = list(dropin_dir.glob("*.conf")) if dropin_dir.is_dir() else []
            if not confs:
                return Grade(False, f"No .conf drop-in file found under {dropin_dir}.")
            restart = _unit_prop(worker_unit, "Restart")
            restart_usec = _unit_prop(worker_unit, "RestartUSec")
            env_val = _unit_prop(worker_unit, "Environment")
            if restart != "on-failure":
                return Grade(False, f"Effective Restart={restart!r}, expected 'on-failure' (did you daemon-reload?).")
            if restart_usec != "2s":
                return Grade(False, f"Effective RestartUSec={restart_usec!r}, expected '2s'.")
            if f"LAB_TAG={mark}" not in env_val:
                return Grade(False, f"Effective Environment does not contain LAB_TAG={mark} (got {env_val!r}).")
            return Grade(True, "Drop-in override applied and active.")

        if number == 4:
            ans = work / "answers" / "journal-err.txt"
            if not ans.is_file():
                return Grade(False, "answers/journal-err.txt was not created.")
            got = (read_text(ans) or "").strip()
            expected = ctx.var("err_code")
            if got != expected:
                return Grade(False, f"Expected '{expected}', got '{got}'.")
            return Grade(True, "Error code extracted from journald.")

        if number == 5:
            active = _systemctl("is-active", noisy_unit).stdout.strip()
            enabled = _systemctl("is-enabled", noisy_unit).stdout.strip()
            if active == "active":
                return Grade(False, f"{noisy_unit} is still active.")
            if enabled == "enabled":
                return Grade(False, f"{noisy_unit} is still enabled.")
            return Grade(True, f"{noisy_unit} is stopped and disabled.")

        if number == 6:
            active = _systemctl("is-active", broken_unit).stdout.strip()
            if active != "active":
                return Grade(False, f"{broken_unit} is '{active}', expected 'active'.")
            # Give the script a brief moment to write app.out if just started
            out_path = work / "state" / "app.out"
            for _ in range(10):
                if out_path.is_file() and f"APP-OK-{mark}" in (read_text(out_path) or ""):
                    return Grade(True, f"{broken_unit} repaired and running cleanly.")
                time.sleep(0.1)
            return Grade(False, f"state/app.out does not contain APP-OK-{mark}.")

        return Grade(False, f"Unknown task {number}.")
