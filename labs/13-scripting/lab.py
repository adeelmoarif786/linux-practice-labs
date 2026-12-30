"""Lab: Bash scripting, quoting, exit codes, loops, functions, and strict mode."""

from __future__ import annotations

import os
import random
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from linux_practice_labs.labs.base import Lab, LabContext, Task, Grade, token, chown_student
from linux_practice_labs.util import read_text

# Host-specific settings kept in one place for future multi-host portability.
HOST_CONFIG = {
    "target_host": "localhost",
    "bash_bin": "/usr/bin/env",
}


def _check_executable_bash(script: Path) -> str | None:
    if not script.is_file():
        return f"{script} does not exist."
    if not os.access(script, os.X_OK):
        return f"{script} is not executable (run chmod +x)."
    first_line = (read_text(script) or "").splitlines()[:1]
    if not first_line or "bash" not in first_line[0]:
        return f"{script} must start with a bash shebang (#!/usr/bin/env bash or #!/bin/bash)."
    syntax = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True, timeout=5)
    if syntax.returncode != 0:
        return f"Syntax error in {script.name}: {syntax.stderr.strip()}"
    return None


def _run_script(script: Path, args: list[str], env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    clean_env = {"PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"}
    if env:
        clean_env.update(env)
    return subprocess.run(
        [str(script), *args],
        capture_output=True,
        text=True,
        env=clean_env,
        timeout=5,
    )


class ScriptingLab(Lab):
    id = "scripting"
    title = "Bash scripting"
    topic = "scripting"
    difficulty = "intermediate"
    summary = "Write and debug Bash scripts using arguments, quoting, exit codes, loops, functions, and strict mode."
    skills = ["bash-args", "conditionals", "loops", "functions", "strict-mode", "break-fix"]
    distro_notes = (
        "Bash syntax and set -euo pipefail work identically across Ubuntu, Debian, RHEL, "
        "and Fedora. Because /bin/sh is dash on Ubuntu/Debian and bash on RHEL/Fedora, "
        "always use #!/usr/bin/env bash for Bash scripts."
    )
    scenario = (
        "Your team needs five small, reliable Bash utilities under scripts/, plus a fix for "
        "an existing deployment copy script that breaks whenever paths contain spaces or "
        "optional environment variables are unset. Grading runs your scripts against hidden inputs."
    )
    root_reason = (
        "This lab creates an isolated scripting workspace and executes your scripts against "
        "hidden temporary test fixtures."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        return {
            "token": mark,
            "greet_tag": mark.upper(),
            "hidden_a": rng.randint(10, 40),
            "hidden_b": rng.randint(5, 25),
            "hidden_c": rng.randint(1, 15),
        }

    def setup(self, ctx: LabContext) -> None:
        work = ctx.workdir
        (work / "scripts").mkdir()
        shutil.copyfile(self.data_dir / "README.txt", work / "README.txt")
        broken = work / "scripts" / "broken-copy.sh"
        shutil.copyfile(self.data_dir / "broken-copy.sh", broken)
        os.chmod(broken, 0o755)
        chown_student(work, ctx.student)

    def tasks(self, ctx: LabContext) -> list[Task]:
        work = ctx.workdir
        tag = ctx.var("greet_tag")
        return [
            Task(
                1,
                "Arguments, quoting, and exit codes",
                (
                    f"Create an executable Bash script {work}/scripts/greet.sh with 'set -euo pipefail'. "
                    f"When given 1 argument <name>, it must print 'Hello, <name> ({tag})' and exit 0. "
                    f"When given 0 arguments, it must print a usage message to stderr and exit non-zero."
                ),
                ["bash-args", "strict-mode"],
                'Practise checking $# for arguments, quoting "$1", writing errors to >&2, and returning exit codes.',
                [
                    'Check: if [[ $# -lt 1 ]]; then echo "Usage: $0 <name>" >&2; exit 1; fi',
                    f'Print with: printf "Hello, %s ({tag})\n" "$1"',
                ],
            ),
            Task(
                2,
                "Conditionals and file tests",
                (
                    f"Create an executable Bash script {work}/scripts/classify.sh that takes one path "
                    f"argument and prints: 'DIR' (exit 0) if it is a directory, 'FILE' (exit 0) if it "
                    f"is a regular file, or 'MISSING' (exit 1) if it does not exist. Handle paths with spaces."
                ),
                ["conditionals"],
                "Practise Bash file test operators (-d, -f) with quoted paths.",
                [
                    'Use [[ -d "$1" ]], elif [[ -f "$1" ]], else echo MISSING; exit 1.',
                    'Always quote "$1" so paths with spaces do not split into multiple arguments.',
                ],
            ),
            Task(
                3,
                "Loops over files safely",
                (
                    f"Create an executable Bash script {work}/scripts/count-lines.sh that takes a "
                    f"directory path and prints '<filename>:<line_count>' for every .log file directly "
                    f"inside that directory, sorted by filename. If there are no .log files, print "
                    f"nothing and exit 0. Handle filenames with spaces."
                ),
                ["loops"],
                "Practise shopt -s nullglob, quoted for loops, basename, and wc -l.",
                [
                    "Enable 'shopt -s nullglob' so *.log expands to nothing when a directory has no .log files.",
                    'Loop over "$dir"/*.log, use basename "$f" and wc -l < "$f", and sort the output with LC_ALL=C sort.',
                ],
            ),
            Task(
                4,
                "Reusable functions",
                (
                    f"Create an executable Bash script {work}/scripts/stats.sh that defines a Bash "
                    f"function named 'sum_numbers' and uses it to print the integer sum of all "
                    f"arguments passed to the script (0 if no arguments)."
                ),
                ["functions"],
                "Practise writing Bash functions with local variables and arithmetic expansion $((...)).",
                [
                    'Define: sum_numbers() { local total=0 n; for n in "$@"; do total=$((total + n)); done; echo "$total"; }',
                    'Call: sum_numbers "$@" at the bottom of the script.',
                ],
            ),
            Task(
                5,
                "Strict mode and pipeline errors",
                (
                    f"Create an executable Bash script {work}/scripts/safe-filter.sh using "
                    f"'set -euo pipefail'. It takes <file> and <pattern>, prints matching lines "
                    f'with grep -E -- "$2" "$1", and exits non-zero when <file> does not exist.'
                ),
                ["strict-mode"],
                "Practise set -euo pipefail and explicit file validation before running pipelines.",
                [
                    'Include set -euo pipefail near the top and verify [[ -f "$1" ]] before grepping.',
                    'Run: grep -E -- "$2" "$1"',
                ],
            ),
            Task(
                6,
                "Repair a script that breaks on spaces and unset variables",
                (
                    f"Fix {work}/scripts/broken-copy.sh so that under 'set -euo pipefail' it safely "
                    f"creates the destination directory if needed, handles unset PREFIX without failing, "
                    f'copies all .txt files from "$1" to "$2" even when directory and file names '
                    f"contain spaces, prints the count of copied files, and exits 0."
                ),
                ["bash-args", "loops", "strict-mode", "break-fix"],
                "Practise quoting variables, using ${VAR:-default} under set -u, and shopt -s nullglob.",
                [
                    'Replace tag=$PREFIX with tag="${PREFIX:-}", quote "$src", "$dst", and "$f", and add mkdir -p "$dst".',
                    "Also add 'shopt -s nullglob' so an empty source directory copies 0 files cleanly.",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        work = ctx.workdir
        scripts = work / "scripts"

        if number == 1:
            script = scripts / "greet.sh"
            err = _check_executable_bash(script)
            if err:
                return Grade(False, err)
            try:
                r1 = _run_script(script, ["Ada Lovelace"])
                r0 = _run_script(script, [])
            except subprocess.TimeoutExpired:
                return Grade(False, "greet.sh timed out.")
            expected = f"Hello, Ada Lovelace ({ctx.var('greet_tag')})"
            if r1.returncode != 0 or r1.stdout.strip() != expected:
                return Grade(False, f"With arg 'Ada Lovelace', expected '{expected}' (exit 0); got '{r1.stdout.strip()}' (exit {r1.returncode}).")
            if r0.returncode == 0 or not r0.stderr.strip():
                return Grade(False, "With 0 arguments, greet.sh must print usage to stderr and exit non-zero.")
            return Grade(True, "greet.sh handles quoted arguments and missing-argument errors.")

        if number == 2:
            script = scripts / "classify.sh"
            err = _check_executable_bash(script)
            if err:
                return Grade(False, err)
            with tempfile.TemporaryDirectory(prefix="lpl-cls ") as tmp:
                tdir = Path(tmp) / "sub dir"
                tdir.mkdir()
                tfile = tdir / "my file.txt"
                tfile.write_text("hi\n", encoding="utf-8")
                tmiss = Path(tmp) / "no such path"
                try:
                    rd = _run_script(script, [str(tdir)])
                    rf = _run_script(script, [str(tfile)])
                    rm = _run_script(script, [str(tmiss)])
                except subprocess.TimeoutExpired:
                    return Grade(False, "classify.sh timed out.")
            if rd.returncode != 0 or rd.stdout.strip() != "DIR":
                return Grade(False, f"Expected DIR (exit 0) for directory, got '{rd.stdout.strip()}' (exit {rd.returncode}).")
            if rf.returncode != 0 or rf.stdout.strip() != "FILE":
                return Grade(False, f"Expected FILE (exit 0) for file, got '{rf.stdout.strip()}' (exit {rf.returncode}).")
            if rm.returncode == 0 or rm.stdout.strip() != "MISSING":
                return Grade(False, f"Expected MISSING (exit non-zero) for missing path, got '{rm.stdout.strip()}' (exit {rm.returncode}).")
            return Grade(True, "classify.sh handles directories, files, missing paths, and spaces.")

        if number == 3:
            script = scripts / "count-lines.sh"
            err = _check_executable_bash(script)
            if err:
                return Grade(False, err)
            with tempfile.TemporaryDirectory(prefix="lpl-cnt ") as tmp:
                d = Path(tmp) / "log dir"
                d.mkdir()
                (d / "beta.log").write_text("1\n2\n3\n", encoding="utf-8")
                (d / "alpha one.log").write_text("a\nb\n", encoding="utf-8")
                (d / "ignore.txt").write_text("x\n", encoding="utf-8")
                empty = Path(tmp) / "empty dir"
                empty.mkdir()
                try:
                    r_full = _run_script(script, [str(d)])
                    r_empty = _run_script(script, [str(empty)])
                except subprocess.TimeoutExpired:
                    return Grade(False, "count-lines.sh timed out.")
            expected = ["alpha one.log:2", "beta.log:3"]
            got = [line.strip() for line in r_full.stdout.splitlines() if line.strip()]
            if r_full.returncode != 0 or got != expected:
                return Grade(False, f"Expected {expected} (exit 0), got {got} (exit {r_full.returncode}).")
            if r_empty.returncode != 0 or r_empty.stdout.strip() != "":
                return Grade(False, f"Empty directory should print nothing and exit 0; got '{r_empty.stdout.strip()}' (exit {r_empty.returncode}).")
            return Grade(True, "count-lines.sh handles .log loops, spaces, sorting, and empty directories.")

        if number == 4:
            script = scripts / "stats.sh"
            err = _check_executable_bash(script)
            if err:
                return Grade(False, err)
            body = read_text(script) or ""
            if not re.search(r"(^|\s)(function\s+)?sum_numbers\s*\(\s*\)", body, re.MULTILINE):
                return Grade(False, "stats.sh must define a Bash function named 'sum_numbers'.")
            a, b, c = ctx.var("hidden_a"), ctx.var("hidden_b"), ctx.var("hidden_c")
            try:
                r1 = _run_script(script, [str(a), str(b), str(c)])
                r0 = _run_script(script, [])
            except subprocess.TimeoutExpired:
                return Grade(False, "stats.sh timed out.")
            if r1.returncode != 0 or r1.stdout.strip() != str(a + b + c):
                return Grade(False, f"For {a} {b} {c}, expected '{a + b + c}', got '{r1.stdout.strip()}' (exit {r1.returncode}).")
            if r0.returncode != 0 or r0.stdout.strip() != "0":
                return Grade(False, f"For 0 args, expected '0', got '{r0.stdout.strip()}' (exit {r0.returncode}).")
            return Grade(True, "stats.sh defines sum_numbers and sums inputs accurately.")

        if number == 5:
            script = scripts / "safe-filter.sh"
            err = _check_executable_bash(script)
            if err:
                return Grade(False, err)
            body = read_text(script) or ""
            if "pipefail" not in body or not re.search(r"set\s+-[a-zA-Z]*e[a-zA-Z]*u|set\s+-u", body):
                return Grade(False, "safe-filter.sh must enable strict mode (set -euo pipefail).")
            with tempfile.TemporaryDirectory(prefix="lpl-flt ") as tmp:
                f = Path(tmp) / "data file.txt"
                f.write_text("INFO ok\nWARN disk 90%\nERR timeout\n", encoding="utf-8")
                try:
                    r_ok = _run_script(script, [str(f), "^(WARN|ERR)"])
                    r_miss = _run_script(script, [str(Path(tmp) / "missing.txt"), "ERR"])
                except subprocess.TimeoutExpired:
                    return Grade(False, "safe-filter.sh timed out.")
            got = [line.strip() for line in r_ok.stdout.splitlines() if line.strip()]
            if r_ok.returncode != 0 or got != ["WARN disk 90%", "ERR timeout"]:
                return Grade(False, f"Unexpected filter output: {got} (exit {r_ok.returncode}).")
            if r_miss.returncode == 0:
                return Grade(False, "safe-filter.sh exited 0 on a missing file; it must fail non-zero.")
            return Grade(True, "safe-filter.sh enforces strict mode and filters accurately.")

        if number == 6:
            script = scripts / "broken-copy.sh"
            err = _check_executable_bash(script)
            if err:
                return Grade(False, err)
            with tempfile.TemporaryDirectory(prefix="lpl-cpy ") as tmp:
                src = Path(tmp) / "source dir"
                dst = Path(tmp) / "dest dir"
                src.mkdir()
                (src / "note one.txt").write_text("hello 1\n", encoding="utf-8")
                (src / "note two.txt").write_text("hello 2\n", encoding="utf-8")
                (src / "skip.md").write_text("skip\n", encoding="utf-8")
                try:
                    res = _run_script(script, [str(src), str(dst)])
                except subprocess.TimeoutExpired:
                    return Grade(False, "broken-copy.sh timed out.")
                if res.returncode != 0:
                    return Grade(False, f"broken-copy.sh failed with exit {res.returncode}: {res.stderr.strip()}")
                if res.stdout.strip() != "2":
                    return Grade(False, f"Expected copied count '2', got '{res.stdout.strip()}'.")
                if not (dst / "note one.txt").is_file() or not (dst / "note two.txt").is_file():
                    return Grade(False, "Expected .txt files with spaces were not copied to destination.")
                if (dst / "skip.md").exists():
                    return Grade(False, "Non-.txt file skip.md should not have been copied.")
            return Grade(True, "broken-copy.sh handles spaces, missing destination dir, and unset PREFIX.")

        return Grade(False, f"Unknown task {number}.")
