"""Lab: cron, /etc/cron.d, at, systemd timers, and debugging broken cron jobs."""

from __future__ import annotations

import os
import pwd
import random
import shutil
import stat
import subprocess
from pathlib import Path

from linux_practice_labs.labs.base import (
    Lab,
    LabContext,
    Task,
    Grade,
    token,
    ensure_absent_user,
    chown_student,
)
from linux_practice_labs.util import run, read_text

# Host-specific settings kept in one place for future multi-host portability.
HOST_CONFIG = {
    "target_host": "localhost",
    "systemd_unit_dir": Path("/etc/systemd/system"),
    "cron_d_dir": Path("/etc/cron.d"),
    "crontab_bin": "crontab",
    "systemctl_bin": "systemctl",
}


def _parse_cron_lines(text: str) -> tuple[dict[str, str], list[str]]:
    env: dict[str, str] = {}
    entries: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line and not line[0].isdigit() and not line.startswith(("*", "@")):
            key, val = line.split("=", 1)
            key = key.strip()
            if key.isidentifier():
                env[key] = val.strip().strip('"').strip("'")
                continue
        entries.append(line)
    return env, entries


def _run_as_cron_user(user: str, cmd: str, path_env: str = "/usr/bin:/bin") -> subprocess.CompletedProcess[str]:
    # runuser keeps the PATH we pass in, so the cron file's PATH= line is honoured
    # the way cron honours it. (su resets PATH from /etc/login.defs.)
    return subprocess.run(
        ["/usr/sbin/runuser", "-u", user, "--", "/bin/sh", "-c", cmd],
        env={"PATH": path_env, "HOME": f"/home/{user}", "LOGNAME": user, "USER": user},
        capture_output=True,
        text=True,
        timeout=10,
    )


class SchedulingLab(Lab):
    id = "scheduling"
    title = "Scheduling jobs with cron, at, and systemd timers"
    topic = "scheduling"
    difficulty = "intermediate"
    summary = "Configure user crontabs, /etc/cron.d drop-ins, at jobs, systemd timers, and fix broken cron jobs."
    skills = ["crontab", "cron-d", "at-jobs", "systemd-timer", "timer-run-now", "break-fix"]
    distro_notes = (
        "crontab, /etc/cron.d, at, and systemd timers work the same on Ubuntu, Debian, RHEL, "
        "and Fedora. Ubuntu/Debian name the cron daemon 'cron', whereas RHEL/Fedora name it 'crond' (cronie)."
    )
    scenario = (
        "Your server runs recurring maintenance jobs using both cron and systemd timers. You "
        "need to configure a user crontab, a system cron drop-in, a one-time at job, and an "
        "hourly systemd timer (plus run its service immediately), then repair a broken cron "
        "job that never executes."
    )
    root_reason = (
        "This lab creates a temporary cron user, /etc/cron.d drop-ins, at jobs, and "
        "lpl-prefixed systemd timers, and removes all of them on cleanup."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        return {
            "token": mark,
            "cron_user": f"lplcron-{mark}",
            "backup_cron": f"lpl-backup-{mark}",
            "broken_cron": f"lpl-broken-{mark}",
            "report_svc": f"lpl-report-{mark}.service",
            "report_timer": f"lpl-report-{mark}.timer",
            "once_svc": f"lpl-once-{mark}.service",
            "once_timer": f"lpl-once-{mark}.timer",
            "at_marker": f"AT-OK-{mark.upper()}",
            "custom_tool": f"mytool-{mark}",
        }

    def setup(self, ctx: LabContext) -> None:
        work = ctx.workdir
        mark = ctx.var("token")
        cron_user = ctx.var("cron_user")
        ensure_absent_user(cron_user)

        (work / "bin").mkdir()
        (work / "custom-bin").mkdir()
        (work / "state").mkdir()
        shutil.copyfile(self.data_dir / "README.txt", work / "README.txt")

        # Create lab cron user
        run(["useradd", "-m", "-s", "/bin/bash", cron_user])
        ctx.track("user", name=cron_user)
        ctx.track("crontab", user=cron_user)

        # Track cron.d files, systemd units, and at jobs before creation
        cron_d: Path = HOST_CONFIG["cron_d_dir"]
        unit_dir: Path = HOST_CONFIG["systemd_unit_dir"]
        ctx.track("path", path=str(cron_d / ctx.var("backup_cron")))
        ctx.track("path", path=str(cron_d / ctx.var("broken_cron")))
        for unit in (
            ctx.var("report_timer"),
            ctx.var("report_svc"),
            ctx.var("once_timer"),
            ctx.var("once_svc"),
        ):
            ctx.track("systemd_unit", name=unit, unit_dir=str(unit_dir))
        ctx.track("at_marker", marker=ctx.var("at_marker"))

        # Check at availability and ensure atd is running if installed
        has_at = shutil.which("at") is not None and shutil.which("atq") is not None
        if has_at:
            run([HOST_CONFIG["systemctl_bin"], "start", "atd"], check=False)
            at_ok = run(["atq"], check=False).returncode == 0
            has_at = at_ok
        ctx.variables["has_at"] = has_at

        # Task 1 script: heartbeat.sh
        hb = work / "bin" / "heartbeat.sh"
        hb.write_text(
            "#!/usr/bin/env bash\n"
            f"echo 'BEAT-{mark}' > {str(work / 'state' / 'heartbeat.log')!r}\n",
            encoding="utf-8",
        )
        os.chmod(hb, 0o755)

        # Task 2 script: snapshot.sh
        snap = work / "bin" / "snapshot.sh"
        snap.write_text(
            "#!/usr/bin/env bash\n"
            f"echo 'SNAP-{mark}' > {str(work / 'state' / 'snapshot.log')!r}\n",
            encoding="utf-8",
        )
        os.chmod(snap, 0o755)

        # Task 4 & 5 script: report.sh
        rep = work / "bin" / "report.sh"
        rep.write_text(
            "#!/usr/bin/env bash\n"
            f"echo 'REPORT-{mark}' > {str(work / 'state' / 'report.out')!r}\n",
            encoding="utf-8",
        )
        os.chmod(rep, 0o755)

        # Task 6 custom tool + broken script + broken cron.d file
        tool = work / "custom-bin" / ctx.var("custom_tool")
        tool.write_text(
            "#!/usr/bin/env bash\n"
            f"echo 'FIXED-{mark}'\n",
            encoding="utf-8",
        )
        os.chmod(tool, 0o755)

        broken_sh = work / "bin" / "broken-job.sh"
        broken_sh.write_text(
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            f"{ctx.var('custom_tool')} > {str(work / 'state' / 'broken-job.out')!r}\n",
            encoding="utf-8",
        )
        # Bug 1: not executable (0644)
        os.chmod(broken_sh, 0o644)

        chown_student(work, ctx.student)
        os.chmod(work, 0o755)
        os.chmod(work / "bin", 0o755)
        os.chmod(work / "custom-bin", 0o755)
        # Allow cron_user to write into state/
        cron_info = pwd.getpwnam(cron_user)
        os.chown(work / "state", cron_info.pw_uid, cron_info.pw_gid)
        os.chmod(work / "state", 0o775)
        # Preserve non-executable mode on broken-job.sh
        os.chmod(broken_sh, 0o644)

        # Bug 2 & 3: /etc/cron.d file is world-writable (0666) and lacks PATH to custom-bin/
        broken_cron_path = cron_d / ctx.var("broken_cron")
        broken_cron_path.write_text(
            f"*/10 * * * * {cron_user} {broken_sh}\n",
            encoding="utf-8",
        )
        os.chmod(broken_cron_path, 0o666)

    def tasks(self, ctx: LabContext) -> list[Task]:
        work = ctx.workdir
        cron_user = ctx.var("cron_user")
        cron_d = HOST_CONFIG["cron_d_dir"]
        unit_dir = HOST_CONFIG["systemd_unit_dir"]
        has_at = ctx.var("has_at")
        if has_at:
            task3 = Task(
                3,
                "Schedule a one-time job with at",
                (
                    f"Use 'at' (for example, 'at now + 1 hour') to queue a one-time job that "
                    f"writes '{ctx.var('at_marker')}' to {work}/state/at-job.txt. Leave the job "
                    f"queued so atq shows it."
                ),
                ["at-jobs"],
                "Practise queueing and inspecting one-time jobs with at, atq, and at -c.",
                [
                    "Pipe the command into 'at now + 1 hour', then verify with 'atq' and 'at -c <id>'.",
                    f'Run: echo "echo {ctx.var("at_marker")} > {work}/state/at-job.txt" | sudo at now + 1 hour',
                ],
            )
        else:
            task3 = Task(
                3,
                "Schedule a one-time job with a systemd timer",
                (
                    f"'at' is not installed on this host. Instead, create and start a one-time "
                    f"systemd timer {unit_dir}/{ctx.var('once_timer')} (OnActiveSec=1h) with "
                    f"companion service {unit_dir}/{ctx.var('once_svc')} that writes "
                    f"'{ctx.var('at_marker')}' to {work}/state/at-job.txt."
                ),
                ["at-jobs", "systemd-timer"],
                "Practise scheduling one-time jobs with OnActiveSec= systemd timers when at is unavailable.",
                [
                    f"Create {unit_dir}/{ctx.var('once_svc')} (Type=oneshot) and {unit_dir}/{ctx.var('once_timer')} (OnActiveSec=1h).",
                    f"Run: sudo systemctl daemon-reload && sudo systemctl start {ctx.var('once_timer')}",
                ],
            )

        return [
            Task(
                1,
                "Create a user crontab",
                (
                    f"Install a crontab entry for user {cron_user} that runs "
                    f"{work}/bin/heartbeat.sh every 15 minutes (*/15 * * * *)."
                ),
                ["crontab"],
                "Practise managing user crontabs with crontab -u <user> -e / -l.",
                [
                    f"Use 'sudo crontab -u {cron_user} -e' or pipe the line to 'sudo crontab -u {cron_user} -'.",
                    f"Run: echo '*/15 * * * * {work}/bin/heartbeat.sh' | sudo crontab -u {cron_user} -",
                ],
            ),
            Task(
                2,
                "Create a system cron drop-in",
                (
                    f"Create {cron_d}/{ctx.var('backup_cron')} (owned by root, mode 0644) that "
                    f"runs {work}/bin/snapshot.sh as user {cron_user} every day at 02:30."
                ),
                ["cron-d"],
                "Practise 6-field /etc/cron.d syntax (schedule + user + command) and strict root/0644 permissions.",
                [
                    "/etc/cron.d files include the username right after the 5 schedule fields.",
                    f"Write '30 2 * * * {cron_user} {work}/bin/snapshot.sh' to {cron_d}/{ctx.var('backup_cron')} with mode 0644.",
                ],
            ),
            task3,
            Task(
                4,
                "Create and enable a systemd timer",
                (
                    f"Create {unit_dir}/{ctx.var('report_svc')} (Type=oneshot, ExecStart={work}/bin/report.sh) "
                    f"and {unit_dir}/{ctx.var('report_timer')} with OnCalendar=hourly, Persistent=true, "
                    f"and [Install] WantedBy=timers.target. Reload systemd, then enable and start "
                    f"{ctx.var('report_timer')}."
                ),
                ["systemd-timer"],
                "Practise pairing .timer and .service units and checking schedules with systemctl list-timers.",
                [
                    f"Put OnCalendar=hourly and Persistent=true in [Timer] of {unit_dir}/{ctx.var('report_timer')}.",
                    f"Run: sudo systemctl daemon-reload && sudo systemctl enable --now {ctx.var('report_timer')}",
                ],
            ),
            Task(
                5,
                "Trigger the timer's service immediately",
                (
                    f"Run {ctx.var('report_svc')} immediately (without waiting for the next timer "
                    f"tick) so it writes its output to {work}/state/report.out."
                ),
                ["timer-run-now"],
                "Practise testing scheduled systemd services on demand with systemctl start <unit>.service.",
                [
                    "A timer's companion .service can be started directly with systemctl start.",
                    f"Run: sudo systemctl start {ctx.var('report_svc')}",
                ],
            ),
            Task(
                6,
                "Repair a broken cron job",
                (
                    f"{cron_d}/{ctx.var('broken_cron')} never runs successfully. Fix its file "
                    f"permissions (must be root-owned and 0644), make {work}/bin/broken-job.sh "
                    f"executable, and fix the PATH issue so {ctx.var('custom_tool')} in "
                    f"{work}/custom-bin is found when cron executes the job."
                ),
                ["cron-d", "break-fix"],
                "Practise diagnosing cron's strict file permissions and minimal default PATH (/usr/bin:/bin).",
                [
                    f"Check ls -l {cron_d}/{ctx.var('broken_cron')} and {work}/bin/broken-job.sh, then add PATH=...:{work}/custom-bin to the cron file.",
                    f"Run: sudo chmod 0644 {cron_d}/{ctx.var('broken_cron')} && chmod 0755 {work}/bin/broken-job.sh, and prepend 'PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:{work}/custom-bin' to {cron_d}/{ctx.var('broken_cron')}.",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        work = ctx.workdir
        mark = ctx.var("token")
        cron_user = ctx.var("cron_user")
        cron_d: Path = HOST_CONFIG["cron_d_dir"]
        unit_dir: Path = HOST_CONFIG["systemd_unit_dir"]

        if number == 1:
            res = run([HOST_CONFIG["crontab_bin"], "-l", "-u", cron_user], check=False)
            if res.returncode != 0:
                return Grade(False, f"No crontab installed for {cron_user}.")
            env, entries = _parse_cron_lines(res.stdout)
            hb_path = str(work / "bin" / "heartbeat.sh")
            matched_cmd = None
            for line in entries:
                parts = line.split(None, 5)
                if len(parts) < 6:
                    continue
                sched = " ".join(parts[:5])
                cmd = parts[5]
                if sched in ("*/15 * * * *", "0,15,30,45 * * * *") and hb_path in cmd:
                    matched_cmd = cmd
                    break
            if not matched_cmd:
                return Grade(False, f"Crontab for {cron_user} must run {hb_path} on schedule '*/15 * * * *'.")
            exec_res = _run_as_cron_user(cron_user, matched_cmd, env.get("PATH", "/usr/bin:/bin"))
            out = (read_text(work / "state" / "heartbeat.log") or "").strip()
            if exec_res.returncode != 0 or f"BEAT-{mark}" not in out:
                return Grade(False, f"Cron command failed when tested as {cron_user}: {exec_res.stderr.strip()}")
            return Grade(True, f"User crontab for {cron_user} verified and tested.")

        if number == 2:
            path = cron_d / ctx.var("backup_cron")
            if not path.is_file():
                return Grade(False, f"{path} does not exist.")
            st = path.stat()
            if st.st_uid != 0:
                return Grade(False, f"{path} must be owned by root.")
            mode = stat.S_IMODE(st.st_mode)
            if mode & 0o022:
                return Grade(False, f"{path} is group- or world-writable ({oct(mode)}); cron requires 0644.")
            env, entries = _parse_cron_lines(read_text(path) or "")
            snap_path = str(work / "bin" / "snapshot.sh")
            matched_cmd = None
            for line in entries:
                parts = line.split(None, 6)
                if len(parts) < 7:
                    continue
                sched = " ".join(parts[:5])
                user = parts[5]
                cmd = parts[6]
                if sched in ("30 2 * * *", "30 02 * * *") and user == cron_user and snap_path in cmd:
                    matched_cmd = cmd
                    break
            if not matched_cmd:
                return Grade(False, f"{path} must have '30 2 * * * {cron_user} {snap_path}'.")
            exec_res = _run_as_cron_user(cron_user, matched_cmd, env.get("PATH", "/usr/bin:/bin"))
            out = (read_text(work / "state" / "snapshot.log") or "").strip()
            if exec_res.returncode != 0 or f"SNAP-{mark}" not in out:
                return Grade(False, f"Backup cron command failed when tested as {cron_user}: {exec_res.stderr.strip()}")
            return Grade(True, f"{path} permissions, syntax, and execution verified.")

        if number == 3:
            marker = ctx.var("at_marker")
            target = str(work / "state" / "at-job.txt")
            if ctx.var("has_at"):
                listed = run(["atq"], check=False)
                if listed.returncode != 0:
                    return Grade(False, "atq failed.")
                for line in listed.stdout.splitlines():
                    parts = line.split()
                    if not parts or not parts[0].isdigit():
                        continue
                    body = run(["at", "-c", parts[0]], check=False).stdout
                    if marker in body and target in body:
                        return Grade(True, f"One-time at job {parts[0]} queued with expected command.")
                return Grade(False, f"No queued at job found writing '{marker}' to {target}.")
            # Graceful fallback when at is absent
            active = run([HOST_CONFIG["systemctl_bin"], "is-active", ctx.var("once_timer")], check=False).stdout.strip()
            if active != "active":
                return Grade(False, f"{ctx.var('once_timer')} is '{active}', expected 'active'.")
            return Grade(True, f"Fallback one-time timer {ctx.var('once_timer')} is active.")
        if number == 4:
            timer = ctx.var("report_timer")
            svc = ctx.var("report_svc")
            if not (unit_dir / timer).is_file() or not (unit_dir / svc).is_file():
                return Grade(False, f"Both {unit_dir}/{timer} and {unit_dir}/{svc} must exist.")
            active = run([HOST_CONFIG["systemctl_bin"], "is-active", timer], check=False).stdout.strip()
            enabled = run([HOST_CONFIG["systemctl_bin"], "is-enabled", timer], check=False).stdout.strip()
            if active != "active":
                return Grade(False, f"{timer} is '{active}', expected 'active'.")
            if enabled != "enabled":
                return Grade(False, f"{timer} is '{enabled}', expected 'enabled'.")
            cal = run([HOST_CONFIG["systemctl_bin"], "show", "-p", "TimersCalendar", "--value", timer], check=False).stdout.strip()
            next_run = run([HOST_CONFIG["systemctl_bin"], "show", "-p", "NextElapseUSecRealtime", "--value", timer], check=False).stdout.strip()
            if not cal or ("hourly" not in cal and ":00:00" not in cal):
                return Grade(False, f"{timer} calendar '{cal}' does not appear to be hourly.")
            if not next_run or next_run in ("n/a", "0"):
                return Grade(False, f"{timer} has no next elapse time scheduled.")
            return Grade(True, f"{timer} is enabled, active, hourly, and has next run {next_run}.")

        if number == 5:
            svc = ctx.var("report_svc")
            out = (read_text(work / "state" / "report.out") or "").strip()
            if f"REPORT-{mark}" not in out:
                return Grade(False, f"state/report.out does not contain REPORT-{mark} yet.")
            res = run([HOST_CONFIG["systemctl_bin"], "show", "-p", "Result", "--value", svc], check=False).stdout.strip()
            if res != "success":
                return Grade(False, f"{svc} Result is '{res}', expected 'success'.")
            return Grade(True, f"{svc} executed immediately and produced report.out.")

        if number == 6:
            path = cron_d / ctx.var("broken_cron")
            broken_sh = work / "bin" / "broken-job.sh"
            if not path.is_file():
                return Grade(False, f"{path} is missing.")
            st = path.stat()
            if st.st_uid != 0:
                return Grade(False, f"{path} must be owned by root.")
            mode = stat.S_IMODE(st.st_mode)
            if mode & 0o022:
                return Grade(False, f"{path} is still group/world-writable ({oct(mode)}); fix with chmod 0644.")
            if not os.access(broken_sh, os.X_OK):
                return Grade(False, f"{broken_sh} is still not executable (fix with chmod +x).")
            env, entries = _parse_cron_lines(read_text(path) or "")
            matched_cmd = None
            for line in entries:
                parts = line.split(None, 6)
                if len(parts) >= 7 and parts[5] == cron_user:
                    matched_cmd = parts[6]
                    break
            if not matched_cmd:
                return Grade(False, f"No valid cron entry for {cron_user} found in {path}.")
            exec_res = _run_as_cron_user(cron_user, matched_cmd, env.get("PATH", "/usr/bin:/bin"))
            out = (read_text(work / "state" / "broken-job.out") or "").strip()
            if exec_res.returncode != 0 or f"FIXED-{mark}" not in out:
                return Grade(
                    False,
                    f"Broken cron job still fails under cron's PATH ({env.get('PATH', '/usr/bin:/bin')}): {exec_res.stderr.strip()}",
                )
            return Grade(True, "Broken cron job permissions, script mode, and PATH repaired.")

        return Grade(False, f"Unknown task {number}.")
