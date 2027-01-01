#!/usr/bin/env bash
# Run the full root test suite inside a disposable Ubuntu VM.
# Exit status is non-zero if any check fails.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1

if [[ "${EUID}" -ne 0 ]]; then
  echo "tests/run-root-tests.sh needs root because the labs create users, mounts, loop devices, and namespaces."
  echo "Re-run with: sudo bash tests/run-root-tests.sh"
  exit 1
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

STATE_DIR="$(mktemp -d /tmp/lpl-root-tests.XXXXXX)"
export LINUX_PRACTICE_LABS_STATE="$STATE_DIR"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

cleanup_state() {
  rm -rf "$STATE_DIR"
}
trap cleanup_state EXIT

echo "Running unit tests"
python3 -m unittest tests.test_cli tests.test_remote -v

echo
echo "Running per-lab folder tests"
python3 "$ROOT/tests/run_lab_folder_tests.py"

echo
echo "Running regression tests"
python3 -m unittest tests.test_regressions -v

echo
echo "Running lab lifecycle tests"
python3 - <<'PY'
import sys
from pathlib import Path

from linux_practice_labs import engine, state
from linux_practice_labs.labs import get_lab, lab_ids
from linux_practice_labs.util import run
from tests.support import load_solvers

SOLVERS = load_solvers()
from tests.test_labs import _leftovers

before_users = {entry.pw_name for entry in __import__("pwd").getpwall()}
before_groups = {entry.gr_name for entry in __import__("grp").getgrall()}
before_loops = set(run(["losetup", "-a"], check=False).stdout.splitlines())
before_vgs = set(run(["vgs", "--noheadings", "-o", "vg_name"], check=False).stdout.split())
before_lvs = set(run(["lvs", "--noheadings", "-o", "lv_name"], check=False).stdout.split())
before_netns = set(run(["ip", "netns", "list"], check=False).stdout.split())
before_sudoers = set(Path("/etc/sudoers.d").glob("lpl-*"))
before_archives = set(Path("/etc/lvm/archive").glob("lplvg*"))

results = []
failed = False

def check_fresh_lab(lab_id):
    # Check every task separately: some tasks must not be completed by setup,
    # and cleaning up or restoring the lab must not complete them either.
    lab = get_lab(lab_id)
    check = engine.check_progress()
    lines = [line for line in check.splitlines() if line.startswith("Task ")]
    ctx = engine._context_from_current(state.load_current())
    import pwd
    account = pwd.getpwnam(ctx.student)
    owned = ctx.workdir.stat()
    if (owned.st_uid, owned.st_gid) != (account.pw_uid, account.pw_gid):
        raise RuntimeError("workspace is not owned by the student and the student's primary group")
    tasks = lab.tasks(ctx)
    if not tasks or len(lines) != len(tasks):
        raise RuntimeError(f"fresh {lab_id} lab did not report every task")
    done = [
        f"Task {task.number}: {task.title}"
        for task in tasks
        if lab.grade_task(ctx, task.number).passed
    ]
    for line in lines:
        if not line.split("  ", 1)[0].endswith(": not yet"):
            done.append(line)
    if done:
        raise RuntimeError("fresh lab already has completed tasks: " + ", ".join(sorted(set(done))))

def cleanup_current():
    if state.load_current():
        engine.abandon_lab()

from linux_practice_labs import remote as lpl_remote

for lab_id in lab_ids():
    status = "PASS"
    detail = ""
    lab_obj = get_lab(lab_id)
    if lab_obj and getattr(lab_obj, "requires_servers", None) and not lpl_remote.lab_ssh_key().is_file():
        results.append((lab_id, "SKIP", "requires multi-machine servers (no lab SSH key configured)"))
        continue
    try:
        engine.start_lab(lab_id)
        check_fresh_lab(lab_id)
        check = engine.check_progress()
        if "not yet" not in check:
            raise RuntimeError("untouched lab check did not report unfinished tasks")
        untouched = engine.finish_lab()
        if "Lab result: not passed" not in untouched:
            raise RuntimeError("untouched lab passed")

        engine.start_lab(lab_id)
        SOLVERS[lab_id](partial=True)
        partial_check = engine.check_progress()
        if "done" not in partial_check or "not yet" not in partial_check:
            raise RuntimeError("partial solution did not produce a mixed check result")
        partial = engine.finish_lab()
        if "Lab result: not passed" not in partial:
            raise RuntimeError("partial solution passed the lab")
        if "Weaknesses and what to practise next:\n  none" in partial:
            raise RuntimeError("partial solution did not name a weakness")

        engine.start_lab(lab_id)
        SOLVERS[lab_id](partial=False)
        solved_check = engine.check_progress()
        if "not yet" in solved_check:
            unfinished = [line for line in solved_check.splitlines() if "not yet" in line]
            reasons = engine.finish_lab()
            raise RuntimeError("full solution still has unfinished tasks: " + "; ".join(unfinished) + " | " + reasons)
        full = engine.finish_lab()
        if "Lab result: passed" not in full or "Score: 100/100" not in full:
            raise RuntimeError("full solution did not get full marks")

        engine.start_lab(lab_id)
        SOLVERS[lab_id](partial=True)
        abandoned = engine.abandon_lab()
        if "abandoned" not in abandoned.lower():
            raise RuntimeError("abandon did not confirm lab abandonment")

        problems = _leftovers(
            before_users,
            before_groups,
            before_loops,
            before_vgs,
            before_netns,
            before_sudoers,
            before_archives,
        )
        after_lvs = set(run(["lvs", "--noheadings", "-o", "lv_name"], check=False).stdout.split())
        for name in sorted(after_lvs - before_lvs):
            problems.append(f"logical volume left behind: {name}")
        if problems:
            raise RuntimeError("; ".join(problems))
    except Exception as exc:
        status = "FAIL"
        detail = " ".join(str(exc).split())
        failed = True
        try:
            cleanup_current()
        except Exception as cleanup_exc:
            detail = f"{detail}; cleanup failed: {cleanup_exc}"
    results.append((lab_id, status, detail))

print()
print("Per-lab summary")
for lab_id, status, detail in results:
    line = f"{lab_id}: {status}"
    if detail:
        line += f" ({detail})"
    print(line)

print()
print("Cleanup check")
problems = _leftovers(
    before_users,
    before_groups,
    before_loops,
    before_vgs,
    before_netns,
    before_sudoers,
    before_archives,
)
after_lvs = set(run(["lvs", "--noheadings", "-o", "lv_name"], check=False).stdout.split())
for name in sorted(after_lvs - before_lvs):
    problems.append(f"logical volume left behind: {name}")

# Also confirm the well-known lab prefixes are gone, even if they existed before.
for entry in __import__("pwd").getpwall():
    if entry.pw_name.startswith("lpl"):
        problems.append(f"lab user still present: {entry.pw_name}")
for entry in __import__("grp").getgrall():
    if entry.gr_name.startswith("lpl"):
        problems.append(f"lab group still present: {entry.gr_name}")
for line in run(["losetup", "-a"], check=False).stdout.splitlines():
    if "linux-practice-labs" in line or "/disk.img" in line:
        problems.append(f"lab loop device still present: {line}")
for name in run(["vgs", "--noheadings", "-o", "vg_name"], check=False).stdout.split():
    if name.startswith("lplvg"):
        problems.append(f"lab volume group still present: {name}")
for name in run(["lvs", "--noheadings", "-o", "vg_name,lv_name"], check=False).stdout.splitlines():
    if "lplvg" in name:
        problems.append(f"lab logical volume still present: {name.strip()}")
for name in run(["ip", "netns", "list"], check=False).stdout.split():
    if name.startswith("lpl"):
        problems.append(f"lab namespace still present: {name}")
for path in Path("/etc/sudoers.d").glob("lpl-*"):
    problems.append(f"lab sudoers file still present: {path}")
for path in Path("/etc/systemd/system").glob("lpl-*"):
    problems.append(f"lab systemd unit still present: {path}")
for path in Path("/var/lib/systemd/timers").glob("stamp-lpl-*"):
    problems.append(f"lab systemd timer timestamp still present: {path}")
for path in Path("/home").glob("lplcron-*"):
    problems.append(f"lab user home still present: {path}")
for path in Path("/etc/cron.d").glob("lpl-*"):
    problems.append(f"lab cron.d file still present: {path}")
for path in Path("/etc/apt/sources.list.d").glob("lpl-*"):
    problems.append(f"lab apt source still present: {path}")

if problems:
    failed = True
    for problem in problems:
        print(f"FAIL: {problem}")
else:
    print("PASS: no loop devices, LVM volumes, namespaces, users, groups, or sudoers files left behind")

if failed:
    sys.exit(1)
print()
print("All root tests passed")
PY
