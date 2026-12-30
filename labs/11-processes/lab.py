"""Lab: processes, /proc, signals, nice/renice, job control, and daemon reloads."""

from __future__ import annotations

import os
import random
import shutil
import subprocess
import time
from pathlib import Path

from linux_practice_labs.labs.base import Lab, LabContext, Task, Grade, token, chown_student
from linux_practice_labs.util import read_text

# Host-specific settings kept in one place for future multi-host portability.
HOST_CONFIG = {
    "target_host": "localhost",
    "proc_root": Path("/proc"),
}


def _pid_alive(pid: int) -> bool:
    stat_text = read_text(HOST_CONFIG["proc_root"] / str(pid) / "stat")
    if not stat_text:
        return False
    rparen = stat_text.rfind(")")
    if rparen == -1:
        return False
    fields = stat_text[rparen + 2 :].split()
    return bool(fields) and fields[0] != "Z"


def _pid_matches_tag(pid: int, tag: str) -> bool:
    try:
        cmdline = (HOST_CONFIG["proc_root"] / str(pid) / "cmdline").read_bytes().decode("utf-8", errors="replace")
    except OSError:
        return False
    return tag in cmdline


def _proc_ppid(pid: int) -> str | None:
    text = read_text(HOST_CONFIG["proc_root"] / str(pid) / "status")
    if not text:
        return None
    for line in text.splitlines():
        if line.startswith("PPid:"):
            return line.split(":", 1)[1].strip()
    return None


def _proc_nice(pid: int) -> int | None:
    text = read_text(HOST_CONFIG["proc_root"] / str(pid) / "stat")
    if not text:
        return None
    # Field 2 (comm) may contain spaces/parens, so split after the last ')'.
    rparen = text.rfind(")")
    if rparen == -1:
        return None
    fields = text[rparen + 2 :].split()
    # After comm (field 2), index 0 is state (field 3), so field 19 (nice) is index 16.
    if len(fields) <= 16:
        return None
    try:
        return int(fields[16])
    except ValueError:
        return None


def _spawn_detached(argv: list[str], cwd: Path) -> int:
    # Spawn via a short-lived helper so the target process is reparented to PID 1
    # immediately (prevents zombies and ResourceWarnings when called in-process).
    helper = (
        "import subprocess, sys; "
        "p = subprocess.Popen(sys.argv[1:], stdin=subprocess.DEVNULL, "
        "stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True); "
        "print(p.pid)"
    )
    out = subprocess.check_output(["python3", "-c", helper, *argv], cwd=str(cwd), text=True)
    return int(out.strip())


class ProcessesLab(Lab):
    id = "processes"
    title = "Processes and signals"
    topic = "processes"
    difficulty = "intermediate"
    summary = "Inspect processes and /proc, tune niceness, send SIGTERM/SIGKILL/SIGHUP, and run background jobs."
    skills = ["ps-pgrep", "procfs", "renice", "signals", "job-control", "break-fix"]
    distro_notes = (
        "Process inspection (ps, pgrep, /proc), signals (kill), and priorities (nice, renice) "
        "work identically across Ubuntu, Debian, RHEL, and Fedora."
    )
    scenario = (
        "Several background services are running on your server. You need to locate a worker "
        "process, inspect its /proc entries, lower a batch job's priority, shut down a service "
        "gracefully, launch a low-priority background job, terminate a runaway process that "
        "ignores SIGTERM, and reload a daemon after fixing its configuration file."
    )
    root_reason = (
        "This lab spawns isolated background processes, inspects /proc across processes, "
        "and guarantees every lab process is terminated on cleanup."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        return {
            "token": mark,
            "worker_tag": f"lpl-worker-{mark}",
            "batch_tag": f"lpl-batch-{mark}",
            "graceful_tag": f"lpl-graceful-{mark}",
            "bg_tag": f"lpl-bg-{mark}",
            "runaway_tag": f"lpl-runaway-{mark}",
            "daemon_tag": f"lpl-daemon-{mark}",
        }

    def setup(self, ctx: LabContext) -> None:
        work = ctx.workdir
        mark = ctx.var("token")
        (work / "bin").mkdir()
        (work / "etc").mkdir()
        (work / "state").mkdir()
        (work / "answers").mkdir()
        (work / "srv-worker").mkdir()
        shutil.copyfile(self.data_dir / "README.txt", work / "README.txt")
        shutil.copyfile(self.data_dir / "daemon.conf", work / "etc" / "daemon.conf")

        # Worker & batch simple sleeper script
        sleeper = work / "bin" / "sleeper.py"
        sleeper.write_text(
            "#!/usr/bin/env python3\n"
            "import time\n"
            "while True:\n"
            "    time.sleep(1)\n",
            encoding="utf-8",
        )
        os.chmod(sleeper, 0o755)

        # Graceful SIGTERM responder
        graceful = work / "bin" / "graceful.py"
        graceful.write_text(
            "#!/usr/bin/env python3\n"
            "import signal, sys, time\n"
            "from pathlib import Path\n"
            f"OUT = Path({str(work / 'state' / 'graceful.log')!r})\n"
            "def on_term(signum, frame):\n"
            f"    OUT.write_text('GRACEFUL-SHUTDOWN-{mark}\\n', encoding='utf-8')\n"
            "    sys.exit(0)\n"
            "signal.signal(signal.SIGTERM, on_term)\n"
            "while True:\n"
            "    time.sleep(0.5)\n",
            encoding="utf-8",
        )
        os.chmod(graceful, 0o755)

        # Runaway process ignoring SIGTERM
        runaway = work / "bin" / "runaway.py"
        runaway.write_text(
            "#!/usr/bin/env python3\n"
            "import signal, time\n"
            "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
            "while True:\n"
            "    time.sleep(1)\n",
            encoding="utf-8",
        )
        os.chmod(runaway, 0o755)

        # Daemon reloading config on SIGHUP
        daemon = work / "bin" / "daemon.py"
        daemon.write_text(
            "#!/usr/bin/env python3\n"
            "import signal, time\n"
            "from pathlib import Path\n"
            f"CONF = Path({str(work / 'etc' / 'daemon.conf')!r})\n"
            f"STATUS = Path({str(work / 'state' / 'daemon.status')!r})\n"
            "def reload_cfg(signum, frame):\n"
            "    mode = 'unknown'\n"
            "    for line in CONF.read_text(encoding='utf-8').splitlines():\n"
            "        if line.strip().startswith('MODE='):\n"
            "            mode = line.split('=', 1)[1].strip()\n"
            "    STATUS.write_text(f'RELOADED:{mode}\\n', encoding='utf-8')\n"
            "signal.signal(signal.SIGHUP, reload_cfg)\n"
            "STATUS.write_text('STARTED:broken\\n', encoding='utf-8')\n"
            "while True:\n"
            "    time.sleep(0.5)\n",
            encoding="utf-8",
        )
        os.chmod(daemon, 0o755)

        # Student-launched background job
        bg_script = work / "bin" / "bg-job.sh"
        bg_script.write_text(
            "#!/usr/bin/env bash\n"
            f"# {ctx.var('bg_tag')}\n"
            f"echo $$ > {str(work / 'state' / 'bg-job.pid')!r}\n"
            f"exec python3 {str(sleeper)!r} --tag {ctx.var('bg_tag')}\n",
            encoding="utf-8",
        )
        os.chmod(bg_script, 0o755)

        chown_student(work, ctx.student)

        # Track process tags first so cleanup catches anything even if PIDs change.
        for key in ("worker_tag", "batch_tag", "graceful_tag", "bg_tag", "runaway_tag", "daemon_tag"):
            ctx.track("process_tag", tag=ctx.var(key))

        # Spawn processes
        worker_pid = _spawn_detached(
            ["python3", str(sleeper), "--tag", ctx.var("worker_tag")],
            cwd=work / "srv-worker",
        )
        batch_pid = _spawn_detached(
            ["python3", str(sleeper), "--tag", ctx.var("batch_tag")],
            cwd=work,
        )
        graceful_pid = _spawn_detached(
            ["python3", str(graceful), "--tag", ctx.var("graceful_tag")],
            cwd=work,
        )
        runaway_pid = _spawn_detached(
            ["python3", str(runaway), "--tag", ctx.var("runaway_tag")],
            cwd=work,
        )
        daemon_pid = _spawn_detached(
            ["python3", str(daemon), "--tag", ctx.var("daemon_tag")],
            cwd=work,
        )

        for name, pid in [
            ("worker_pid", worker_pid),
            ("batch_pid", batch_pid),
            ("graceful_pid", graceful_pid),
            ("runaway_pid", runaway_pid),
            ("daemon_pid", daemon_pid),
        ]:
            ctx.variables[name] = pid
            ctx.track("process", pid=pid)

        # Brief wait so daemon writes initial STARTED:broken status
        deadline = time.time() + 3.0
        while time.time() < deadline and not (work / "state" / "daemon.status").is_file():
            time.sleep(0.05)

    def tasks(self, ctx: LabContext) -> list[Task]:
        work = ctx.workdir
        return [
            Task(
                1,
                "Find a running worker's PID",
                (
                    f"Locate the running process whose command line contains {ctx.var('worker_tag')} "
                    f"using ps or pgrep, and write only its PID to {work}/answers/worker.pid."
                ),
                ["ps-pgrep"],
                "Practise locating processes with pgrep -f and ps -ef.",
                [
                    f"Use pgrep -f {ctx.var('worker_tag')} to print the PID.",
                    f"Run: pgrep -f {ctx.var('worker_tag')} > {work}/answers/worker.pid",
                ],
            ),
            Task(
                2,
                "Inspect /proc/<pid>",
                (
                    f"Using /proc/<pid>/ for the {ctx.var('worker_tag')} process, find its parent "
                    f"PID (PPid in /proc/<pid>/status) and its working directory (/proc/<pid>/cwd). "
                    f"Write two lines to {work}/answers/proc-info.txt:\n"
                    f"  PPID=<ppid>\n"
                    f"  CWD=<cwd>"
                ),
                ["procfs"],
                "Practise reading /proc/<pid>/status and resolving /proc/<pid>/cwd with readlink.",
                [
                    "Check grep ^PPid: /proc/<pid>/status and readlink -f /proc/<pid>/cwd.",
                    f"PID=$(pgrep -f {ctx.var('worker_tag')}); grep ^PPid: /proc/$PID/status && sudo readlink -f /proc/$PID/cwd  (then write PPID=... and CWD=... to {work}/answers/proc-info.txt)",
                ],
            ),
            Task(
                3,
                "Lower a batch process priority",
                (
                    f"Find the running process tagged {ctx.var('batch_tag')} and change its "
                    f"niceness to 10 using renice."
                ),
                ["renice"],
                "Practise adjusting running process priorities with renice -n <nice> -p <pid>.",
                [
                    f"Find its PID with pgrep -f {ctx.var('batch_tag')}, then run renice.",
                    f"Run: sudo renice -n 10 -p $(pgrep -f {ctx.var('batch_tag')})",
                ],
            ),
            Task(
                4,
                "Stop a service gracefully with SIGTERM",
                (
                    f"Stop the process tagged {ctx.var('graceful_tag')} cleanly with SIGTERM "
                    f"(not SIGKILL) so it writes its shutdown marker to {work}/state/graceful.log."
                ),
                ["signals"],
                "Practise sending SIGTERM (kill -15 or plain kill) before resorting to SIGKILL.",
                [
                    "Plain kill sends SIGTERM by default, allowing the process to run its cleanup handler.",
                    f"Run: sudo kill -TERM $(pgrep -f {ctx.var('graceful_tag')})",
                ],
            ),
            Task(
                5,
                "Launch a low-priority background job",
                (
                    f"Start {work}/bin/bg-job.sh in the background with niceness 5 using nice "
                    f"(e.g. 'nice -n 5 {work}/bin/bg-job.sh &'). Leave it running."
                ),
                ["job-control", "renice"],
                "Practise starting background jobs with & and nice -n.",
                [
                    "Prefix the command with 'nice -n 5' and end it with '&' to run in the background.",
                    f"Run: nice -n 5 {work}/bin/bg-job.sh >/dev/null 2>&1 &",
                ],
            ),
            Task(
                6,
                "Kill a runaway process and reload a daemon",
                (
                    f"Two incidents need fixing:\n"
                    f"  a) The process tagged {ctx.var('runaway_tag')} ignores SIGTERM. Force-kill it with SIGKILL.\n"
                    f"  b) Edit {work}/etc/daemon.conf to set MODE=active, then send SIGHUP to "
                    f"the running {ctx.var('daemon_tag')} process so it reloads without restarting."
                ),
                ["signals", "break-fix"],
                "Practise force-killing unresponsive processes with kill -9 and reloading daemons with kill -HUP.",
                [
                    "Use kill -9 (SIGKILL) for the runaway process, and kill -HUP (SIGHUP) for the daemon after editing etc/daemon.conf.",
                    f"Run: sudo kill -9 $(pgrep -f {ctx.var('runaway_tag')}) && sed -i 's/MODE=broken/MODE=active/' {work}/etc/daemon.conf && sudo kill -HUP $(pgrep -f {ctx.var('daemon_tag')})",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        work = ctx.workdir
        mark = ctx.var("token")

        if number == 1:
            ans = work / "answers" / "worker.pid"
            if not ans.is_file():
                return Grade(False, "answers/worker.pid was not created.")
            got = (read_text(ans) or "").strip()
            expected = str(ctx.var("worker_pid"))
            if got != expected:
                return Grade(False, f"Expected PID {expected}, got '{got}'.")
            return Grade(True, f"Worker PID {expected} identified.")

        if number == 2:
            ans = work / "answers" / "proc-info.txt"
            if not ans.is_file():
                return Grade(False, "answers/proc-info.txt was not created.")
            pid = int(ctx.var("worker_pid"))
            if not _pid_alive(pid):
                return Grade(False, f"Worker process {pid} is no longer running.")
            expected_ppid = _proc_ppid(pid)
            expected_cwd = str((work / "srv-worker").resolve())
            lines = {
                line.split("=", 1)[0].strip(): line.split("=", 1)[1].strip()
                for line in (read_text(ans) or "").splitlines()
                if "=" in line
            }
            if lines.get("PPID") != expected_ppid:
                return Grade(False, f"Expected PPID={expected_ppid}, got PPID={lines.get('PPID')!r}.")
            if lines.get("CWD") != expected_cwd:
                return Grade(False, f"Expected CWD={expected_cwd}, got CWD={lines.get('CWD')!r}.")
            return Grade(True, "/proc/<pid> PPID and CWD recorded accurately.")

        if number == 3:
            pid = int(ctx.var("batch_pid"))
            if not _pid_alive(pid) or not _pid_matches_tag(pid, ctx.var("batch_tag")):
                return Grade(False, "The batch process is not running.")
            ni = _proc_nice(pid)
            if ni != 10:
                return Grade(False, f"Batch process niceness is {ni}, expected 10.")
            return Grade(True, "Batch process reniced to 10.")

        if number == 4:
            pid = int(ctx.var("graceful_pid"))
            if _pid_alive(pid) and _pid_matches_tag(pid, ctx.var("graceful_tag")):
                return Grade(False, "The graceful process is still running.")
            log = read_text(work / "state" / "graceful.log") or ""
            if f"GRACEFUL-SHUTDOWN-{mark}" not in log:
                return Grade(False, "graceful.log does not contain the shutdown marker (was SIGKILL used instead of SIGTERM?).")
            return Grade(True, "Process stopped gracefully with SIGTERM.")

        if number == 5:
            pid_text = (read_text(work / "state" / "bg-job.pid") or "").strip()
            if not pid_text.isdigit():
                return Grade(False, "bg-job.sh has not been started yet (state/bg-job.pid missing).")
            pid = int(pid_text)
            if not _pid_alive(pid) or not _pid_matches_tag(pid, ctx.var("bg_tag")):
                return Grade(False, f"Background job PID {pid} is not running.")
            ni = _proc_nice(pid)
            if ni != 5:
                return Grade(False, f"Background job niceness is {ni}, expected 5.")
            return Grade(True, "Background job is running with niceness 5.")

        if number == 6:
            runaway_pid = int(ctx.var("runaway_pid"))
            daemon_pid = int(ctx.var("daemon_pid"))
            if _pid_alive(runaway_pid) and _pid_matches_tag(runaway_pid, ctx.var("runaway_tag")):
                return Grade(False, "Runaway process is still running.")
            if not _pid_alive(daemon_pid) or not _pid_matches_tag(daemon_pid, ctx.var("daemon_tag")):
                return Grade(False, "Daemon process is no longer running with its original PID (reload with SIGHUP, do not kill it).")
            status = (read_text(work / "state" / "daemon.status") or "").strip()
            if status != "RELOADED:active":
                return Grade(False, f"daemon.status is '{status}', expected 'RELOADED:active'.")
            return Grade(True, "Runaway process terminated and daemon reloaded cleanly with SIGHUP.")

        return Grade(False, f"Unknown task {number}.")
