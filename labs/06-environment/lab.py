"""Lab: environment variables, PATH, aliases, and shell startup files."""

from __future__ import annotations

import os
import random
import shutil
import subprocess
from pathlib import Path

from linux_practice_labs.labs.base import Lab, LabContext, Task, Grade, token, chown_student
from linux_practice_labs.util import read_text

SAFE_PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"


class EnvironmentLab(Lab):
    id = "environment"
    title = "Environment and shell configuration"
    topic = "environment"
    difficulty = "beginner"
    summary = "Manage shell variables, export, PATH, which/type, aliases, and startup files safely inside a lab home directory."
    skills = ["env-vars", "path", "aliases", "which-type", "bashrc", "profile", "break-fix"]
    distro_notes = (
        "Ubuntu and Debian default login shells read ~/.profile, which sources ~/.bashrc "
        "when running bash. RHEL and Fedora typically ship ~/.bash_profile instead of "
        "~/.profile, though bash reads ~/.profile whenever ~/.bash_profile is absent."
    )
    scenario = (
        "You need to configure a developer's shell environment with an exported variable, "
        "a custom bin directory on PATH, and a shortcut alias. A broken line at the bottom "
        "of the lab .bashrc overwrote PATH so standard commands fail. All edits happen in "
        "the lab's own home directory so your real dotfiles are never touched."
    )
    root_reason = (
        "This lab creates an isolated lab home directory inside the workspace so your "
        "real ~/.bashrc and ~/.profile remain untouched."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        return {
            "token": mark,
            "app_env": f"staging-{mark}",
            "tool_name": f"labtool-{mark}",
            "export_code": f"EXP-{mark.upper()}-{rng.randint(100, 999)}",
        }

    def setup(self, ctx: LabContext) -> None:
        work = ctx.workdir
        mark = ctx.var("token")
        lab_home = work / "home"
        (lab_home / "bin").mkdir(parents=True)
        (work / "bin").mkdir()
        (work / "answers").mkdir()
        shutil.copyfile(self.data_dir / "README.txt", work / "README.txt")

        # Seed realistic Ubuntu-style .profile and .bashrc inside the isolated lab home.
        # The student's real ~/.bashrc and ~/.profile are never modified.
        (lab_home / ".profile").write_text(
            self.data_text("profile"),
            encoding="utf-8",
        )
        (lab_home / ".bashrc").write_text(
            self.data_text("bashrc"),
            encoding="utf-8",
        )

        # Custom script in lab_home/bin for Task 2 (PATH via .profile)
        tool = lab_home / "bin" / ctx.var("tool_name")
        tool.write_text(f"#!/usr/bin/env bash\necho 'tool-ok-{mark}'\n", encoding="utf-8")
        os.chmod(tool, 0o755)

        # Helper child process for Task 5 (local vs exported variable)
        checker = work / "bin" / "check-env.sh"
        checker.write_text(
            "#!/usr/bin/env bash\n"
            'if [[ -z "${LAB_CODE:-}" ]]; then\n'
            "  echo 'MISSING'\n"
            "  exit 1\n"
            "fi\n"
            'echo "RECEIVED=$LAB_CODE"\n',
            encoding="utf-8",
        )
        os.chmod(checker, 0o755)

        chown_student(work, ctx.student)

    def tasks(self, ctx: LabContext) -> list[Task]:
        work = ctx.workdir
        lab_home = work / "home"
        app_env = ctx.var("app_env")
        tool = ctx.var("tool_name")
        code = ctx.var("export_code")
        return [
            Task(
                1,
                "Export an environment variable in .bashrc",
                (
                    f"Edit {lab_home}/.bashrc so interactive shells export APP_ENV={app_env}. "
                    "Your real ~/.bashrc does not need to be changed."
                ),
                ["env-vars", "bashrc"],
                "Practice exporting variables in .bashrc so child processes inherit them.",
                [
                    "A plain assignment (APP_ENV=...) stays local to the shell; export makes it visible to child processes.",
                    f"Add export APP_ENV={app_env} to {lab_home}/.bashrc.",
                    f"Test it with: HOME={lab_home} bash -ic '/usr/bin/printenv APP_ENV'",
                ],
            ),
            Task(
                2,
                "Add a custom bin directory to PATH in .profile",
                (
                    f"Edit {lab_home}/.profile so login shells add {lab_home}/bin to PATH "
                    f"(while keeping standard system directories). When done, {tool} must be "
                    "found on PATH in a login shell using that home directory."
                ),
                ["path", "profile"],
                "Practice extending PATH safely in ~/.profile with PATH=\"$HOME/bin:$PATH\".",
                [
                    "Always include $PATH when modifying PATH so you do not lose /usr/bin.",
                    f'Add export PATH="$HOME/bin:$PATH" (or {lab_home}/bin) to {lab_home}/.profile.',
                    f"Test it with: HOME={lab_home} bash --login -c 'which {tool}'",
                ],
            ),
            Task(
                3,
                "Define a persistent shell alias",
                (
                    f"Edit {lab_home}/.bashrc to define an alias named llab that runs 'ls -la'."
                ),
                ["aliases", "bashrc"],
                "Practice defining persistent aliases in .bashrc.",
                [
                    "Aliases are defined with alias name='command'.",
                    f"Add alias llab='ls -la' to {lab_home}/.bashrc.",
                    f"Test it with: HOME={lab_home} bash -ic 'type llab'",
                ],
            ),
            Task(
                4,
                "Inspect command resolution with which and type",
                (
                    "Find (1) the full path of the ls command using which or type -P, and "
                    "(2) what kind of command cd is using type cd (write the word builtin). "
                    f"Save those two lines to {work}/answers/commands.txt."
                ),
                ["which-type"],
                "Practice distinguishing external binaries from shell builtins with which and type.",
                [
                    "which ls (or type -P ls) prints the full path to the ls executable.",
                    "type cd reports that cd is a shell builtin.",
                    f"Put the path to ls on line 1 and the word builtin on line 2 of {work}/answers/commands.txt.",
                ],
            ),
            Task(
                5,
                "Pass an exported variable to a child process",
                (
                    f"Run {work}/bin/check-env.sh with LAB_CODE={code} exported in its environment, "
                    f"and save its output to {work}/answers/exported.txt."
                ),
                ["env-vars"],
                "Practice passing environment variables to child processes with export or VAR=value command.",
                [
                    "Setting LAB_CODE=... without export will make check-env.sh print MISSING.",
                    f"Run LAB_CODE={code} {work}/bin/check-env.sh > {work}/answers/exported.txt (or export LAB_CODE={code} first).",
                    f"answers/exported.txt should contain RECEIVED={code}.",
                ],
            ),
            Task(
                6,
                "Repair the broken PATH in .bashrc",
                (
                    f"The bottom of {lab_home}/.bashrc overwrites PATH with /nonexistent/only, "
                    "breaking standard commands like ls and which in interactive shells. "
                    f"Fix {lab_home}/.bashrc so standard system directories stay on PATH and "
                    f"HOME={lab_home} bash -ic 'which ls' succeeds."
                ),
                ["break-fix", "path", "bashrc"],
                "Practice diagnosing and fixing an overwritten PATH in shell startup files.",
                [
                    f"Inspect the bottom of {lab_home}/.bashrc for a line that replaces PATH without keeping $PATH.",
                    "Remove the broken export PATH=... line or restore the standard PATH directories.",
                    f"Verify with: HOME={lab_home} bash -ic 'which ls'",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        work = ctx.workdir
        lab_home = work / "home"
        answers = work / "answers"

        if number == 1:
            proc = _run_in_lab_home(lab_home, ctx.student, interactive=True, command="/usr/bin/printenv APP_ENV")
            if proc.returncode != 0 or proc.stdout.strip() != str(ctx.var("app_env")):
                return Grade(False, f"Interactive shell with HOME={lab_home} did not export APP_ENV={ctx.var('app_env')}.")
            return Grade(True, "APP_ENV is exported by the lab .bashrc.")

        if number == 2:
            tool = str(ctx.var("tool_name"))
            proc = _run_in_lab_home(
                lab_home,
                ctx.student,
                interactive=False,
                command=f"command -v {tool} && command -v ls",
            )
            lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
            expected_tool = str(lab_home / "bin" / tool)
            if proc.returncode != 0 or not lines or lines[0] != expected_tool:
                return Grade(False, f"Login shell with HOME={lab_home} did not resolve {tool} to {expected_tool} while keeping ls working.")
            return Grade(True, "The custom bin directory is on PATH in login shells.")

        if number == 3:
            proc = _run_in_lab_home(lab_home, ctx.student, interactive=True, command="alias llab")
            out = proc.stdout.strip()
            if proc.returncode != 0 or "ls -la" not in out:
                return Grade(False, "Interactive shell did not define alias llab running 'ls -la'.")
            return Grade(True, "Alias llab is defined in the lab .bashrc.")

        if number == 4:
            lines = [line.strip() for line in (read_text(answers / "commands.txt") or "").splitlines() if line.strip()]
            ls_paths = {p for p in (shutil.which("ls"), "/usr/bin/ls", "/bin/ls") if p}
            if len(lines) != 2 or lines[0] not in ls_paths or lines[1].lower() != "builtin":
                return Grade(False, "answers/commands.txt must have the path to ls on line 1 and 'builtin' on line 2.")
            return Grade(True, "Command resolution answers for ls and cd are correct.")

        if number == 5:
            expected = f"RECEIVED={ctx.var('export_code')}"
            got = (read_text(answers / "exported.txt") or "").strip()
            if got != expected:
                return Grade(False, f"answers/exported.txt does not contain {expected}.")
            return Grade(True, "The child process received the exported LAB_CODE variable.")

        if number == 6:
            proc = _run_in_lab_home(lab_home, ctx.student, interactive=True, command="which ls")
            out = proc.stdout.strip()
            if proc.returncode != 0 or not out or not Path(out).is_file():
                return Grade(False, f"Interactive shell with HOME={lab_home} still cannot find ls on PATH.")
            return Grade(True, "PATH in the lab .bashrc is repaired and standard commands resolve.")

        return Grade(False, "Unknown task.")


def _run_in_lab_home(
    lab_home: Path,
    student: str,
    *,
    interactive: bool,
    command: str,
) -> subprocess.CompletedProcess[str]:
    env = {
        "HOME": str(lab_home),
        "USER": student,
        "LOGNAME": student,
        "PATH": SAFE_PATH,
        "TERM": "dumb",
    }
    args = ["bash", "-ic", command] if interactive else ["bash", "--login", "-c", command]
    return subprocess.run(
        args,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
