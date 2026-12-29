"""Lab: sudo with least privilege.

The lab never installs a broken sudoers file. The student is given a draft
with a syntax error and must validate it with visudo before installing it.
Cleanup always removes the lab drop-in, even if the student left it invalid.
"""

from __future__ import annotations

import os
import random
import shutil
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
from linux_practice_labs.util import run, file_mode, owner_names, read_text


SUDOERS_PREFIX = "/etc/sudoers.d/lpl-"


class SudoLab(Lab):
    id = "sudo"
    title = "Sudo with least privilege"
    topic = "sudo"
    difficulty = "intermediate"
    summary = "Grant a lab account only the commands it needs, and validate sudoers safely."
    skills = ["sudo", "visudo", "least-privilege", "break-fix"]
    distro_notes = (
        "Ubuntu reads extra sudo rules from /etc/sudoers.d and expects those files "
        "to be mode 0440. Other distributions also use sudo, but some use a different "
        "admin group or do not enable the sudoers.d directory by default."
    )
    scenario = (
        "A deploy account needs to run two service helpers as root and nothing "
        "else. A draft sudoers file was left behind with syntax errors."
    )
    root_reason = (
        "The lab creates a temporary account and later removes the lab sudoers drop-in. "
        "It does not edit /etc/sudoers or any sudoers file it did not create."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        return {
            "token": mark,
            "user": f"lpl{mark}dep",
            "sudoers": f"{SUDOERS_PREFIX}{mark}",
        }

    def setup(self, ctx: LabContext) -> None:
        user = ctx.var("user")
        sudoers = Path(ctx.var("sudoers"))
        ensure_absent_user(user)
        if sudoers.exists():
            raise RuntimeError(
                f"{sudoers} already exists. The lab will not replace an existing sudoers file."
            )

        # Some machines already have a sudoers file that visudo -c complains about,
        # such as a drop-in with mode 0644. Do not blame the student for that.
        ctx.variables["live_policy_clean"] = run(["visudo", "-c"], check=False).returncode == 0

        run(["useradd", "--create-home", "--shell", "/bin/bash", user])
        ctx.track("user", name=user)
        # Track the drop-in path before the student creates it so cleanup always removes it.
        ctx.track("sudoers", path=str(sudoers))

        helper_dir = Path("/var/lib/linux-practice-labs/helpers") / ctx.run_id
        if helper_dir.exists():
            raise RuntimeError(f"{helper_dir} already exists.")
        helper_dir.mkdir(parents=True)
        ctx.track("path", path=str(helper_dir))

        status = helper_dir / "svc-status"
        restart = helper_dir / "svc-restart"
        stamp = helper_dir / "stamp"
        status.write_text(
            self.data_text("svc-status", token=ctx.var("token")),
            encoding="utf-8",
        )
        restart.write_text(
            self.data_text("svc-restart", stamp=stamp),
            encoding="utf-8",
        )
        os.chmod(status, 0o755)
        os.chmod(restart, 0o755)
        ctx.variables["status_cmd"] = str(status)
        ctx.variables["restart_cmd"] = str(restart)

        draft = ctx.workdir / "draft-sudoers"
        # Intentionally invalid: missing the command list after the equals sign form.
        draft.write_text(
            self.data_text("draft-sudoers", user=user, status=status, restart=restart),
            encoding="utf-8",
        )
        shutil.copyfile(self.data_dir / "README.txt", ctx.workdir / "README.txt")
        chown_student(ctx.workdir, ctx.student)

    def tasks(self, ctx: LabContext) -> list[Task]:
        user = ctx.var("user")
        sudoers = ctx.var("sudoers")
        status = ctx.var("status_cmd")
        restart = ctx.var("restart_cmd")
        draft = ctx.workdir / "draft-sudoers"
        return [
            Task(
                1,
                "Allow one status command",
                (
                    f"Allow user {user} to run {status} as root through sudo. "
                    f"Put the rule in {sudoers}."
                ),
                ["sudo", "least-privilege"],
                "Practice granting one command instead of full root access.",
                [
                    "A sudoers rule names the user, the host, the run-as user, and the command.",
                    "Use the full path of the command.",
                    f"The drop-in path is {sudoers}.",
                ],
            ),
            Task(
                2,
                "Allow the restart command without a password",
                (
                    f"Also allow {user} to run {restart} as root without a password. "
                    "Keep the rule limited to that command."
                ),
                ["sudo", "least-privilege"],
                "Practice NOPASSWD for one command only.",
                [
                    "NOPASSWD applies to the commands listed after it.",
                    "Do not grant ALL commands.",
                    "The restart helper path is part of the lab setup.",
                ],
            ),
            Task(
                3,
                "Install the drop-in safely",
                (
                    f"Make sure {sudoers} is owned by root, has mode 0440, and passes visudo -cf. "
                    "Do not edit /etc/sudoers."
                ),
                ["visudo", "sudo"],
                "Practice installing a sudoers drop-in with the ownership and mode sudo expects.",
                [
                    "sudo ignores or rejects drop-ins with unsafe permissions.",
                    "visudo -cf checks a file without installing a broken rule into the live policy.",
                    "The file must be owned by root and mode 0440.",
                ],
            ),
            Task(
                4,
                "Keep the privilege narrow",
                (
                    f"Confirm that {user} is not allowed to run every command as root. "
                    "The account should receive only the lab helper commands."
                ),
                ["least-privilege"],
                "Practice checking sudo -l and refusing a blanket ALL rule.",
                [
                    "sudo -l -U shows what an account may run.",
                    "A rule that ends in ALL is broader than this lab asks for.",
                    "Only the two helper commands should be granted.",
                ],
            ),
            Task(
                5,
                "Repair the broken draft",
                (
                    f"{draft} contains sudoers syntax errors. Fix the draft, validate it with "
                    f"visudo -cf, and make sure the installed file {sudoers} is valid. "
                    "A broken file in /etc/sudoers.d can stop sudo from working, so never install "
                    "a file that visudo rejects."
                ),
                ["break-fix", "visudo"],
                "Practice finding sudoers syntax errors and validating the file before it is installed.",
                [
                    "Read the draft carefully. One line is missing punctuation that sudoers requires.",
                    "visudo -cf reports the first syntax error.",
                    "Install the file only after visudo accepts it.",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        user = ctx.var("user")
        sudoers = Path(ctx.var("sudoers"))
        status = str(ctx.var("status_cmd"))
        restart = str(ctx.var("restart_cmd"))

        if number == 1:
            policy = _sudo_policy(user)
            if status not in policy:
                return Grade(False, f"sudo policy for {user} does not allow {status}.")
            return Grade(True, "The status command is allowed through sudo.")

        if number == 2:
            policy = _sudo_policy(user)
            if restart not in policy:
                return Grade(False, f"sudo policy for {user} does not allow {restart}.")
            if not _allows_without_password(policy, restart):
                return Grade(False, "The restart command still asks for a password.")
            return Grade(True, "The restart command is allowed without a password.")

        if number == 3:
            if not sudoers.is_file():
                return Grade(False, f"{sudoers} is missing.")
            if owner_names(sudoers) != ("root", "root"):
                return Grade(False, f"{sudoers} is not owned by root:root.")
            if file_mode(sudoers) != 0o440:
                return Grade(False, f"{sudoers} does not have mode 0440.")
            checked = run(["visudo", "-cf", str(sudoers)], check=False)
            if checked.returncode != 0:
                return Grade(False, f"{sudoers} does not pass visudo -cf.")
            return Grade(True, "The sudoers drop-in has safe ownership and passes visudo.")

        if number == 4:
            policy = _sudo_policy(user)
            if not policy.strip():
                return Grade(False, f"No sudo policy was found for {user}.")
            if _grants_all(policy):
                return Grade(False, f"{user} is allowed to run all commands. The lab asks for least privilege.")
            if status not in policy or restart not in policy:
                return Grade(False, "The sudo policy does not list both lab helper commands.")
            return Grade(True, "The sudo policy stays limited to the lab helper commands.")

        if number == 5:
            draft = ctx.workdir / "draft-sudoers"
            draft_text = read_text(draft) or ""
            if "NOPASSWD:" not in draft_text:
                return Grade(False, "The draft sudoers file still looks incomplete.")
            checked_draft = run(["visudo", "-cf", str(draft)], check=False)
            if checked_draft.returncode != 0:
                return Grade(False, "The draft sudoers file still fails visudo -cf.")
            if not sudoers.is_file():
                return Grade(False, f"{sudoers} is missing.")
            checked = run(["visudo", "-cf", str(sudoers)], check=False)
            if checked.returncode != 0:
                return Grade(False, f"{sudoers} still fails visudo -cf.")
            # The live policy must still be usable. visudo -c checks the whole configuration.
            live = run(["visudo", "-c"], check=False)
            if live.returncode != 0 and ctx.variables.get("live_policy_clean", True):
                return Grade(False, "The live sudo configuration does not pass visudo -c.")
            return Grade(True, "The draft and the installed sudoers file both pass visudo.")

        return Grade(False, "Unknown task.")

    def cleanup(self, ctx: LabContext) -> None:
        # Remove the lab drop-in first so a broken student file cannot keep sudo unusable.
        sudoers = Path(str(ctx.variables.get("sudoers", "")))
        if sudoers.is_file() and str(sudoers).startswith(SUDOERS_PREFIX):
            try:
                sudoers.unlink()
            except OSError:
                pass
        super().cleanup(ctx)


def _sudo_policy(user: str) -> str:
    completed = run(["sudo", "-l", "-U", user], check=False)
    return (completed.stdout or "") + "\n" + (completed.stderr or "")


def _allows_without_password(policy: str, command: str) -> bool:
    # sudo -l may wrap a long rule, so join continuation lines to their rule first.
    rules: list[str] = []
    for line in policy.splitlines():
        stripped = line.strip()
        if stripped.startswith("("):
            rules.append(stripped)
        elif rules and stripped:
            rules[-1] += " " + stripped
    allowed = False
    for rule in rules:
        without_password = False
        # A tag applies to every later command in the same rule until it is changed.
        for item in rule.split(")", 1)[-1].split(","):
            words = item.split()
            while words and words[0].endswith(":"):
                tag = words.pop(0)
                if tag == "NOPASSWD:":
                    without_password = True
                elif tag == "PASSWD:":
                    without_password = False
            if words and words[0] == command:
                # sudo uses the last matching rule.
                allowed = without_password
    return allowed


def _grants_all(policy: str) -> bool:
    for line in policy.splitlines():
        stripped = line.strip()
        if "may run" in stripped:
            continue
        # sudo -l prints granted commands as "(root) NOPASSWD: /path" or "(ALL) ALL".
        if stripped.endswith(") ALL") or stripped.endswith(" ALL"):
            command = stripped.split(":", 1)[-1].strip()
            if command == "ALL":
                return True
    return False
