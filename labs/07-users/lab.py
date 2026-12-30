"""Lab: users and groups."""

from __future__ import annotations

import random
import secrets
import shutil
from pathlib import Path

from linux_practice_labs.labs.base import (
    Lab,
    LabContext,
    Task,
    Grade,
    token,
    ensure_absent_user,
    ensure_absent_group,
    chown_student,
)
from linux_practice_labs.util import run, user_info, group_exists, group_members, owner_names, file_mode


class UsersLab(Lab):
    id = "users"
    title = "Users and groups"
    topic = "users"
    difficulty = "beginner"
    summary = "Create accounts, manage groups, and repair a broken login."
    skills = ["useradd", "groups", "account-lock", "break-fix"]
    distro_notes = (
        "Ubuntu includes adduser as a friendlier wrapper around useradd. "
        "The grading accepts accounts created with either tool. On RHEL-based "
        "systems, the default useradd flags are similar, though the default home "
        "directory layout and the wheel group differ from Ubuntu's sudo group."
    )
    scenario = (
        "A new operator is joining the team, a background service needs a non-login "
        "account, a contractor has left, and a helper account cannot log in."
    )
    root_reason = (
        "Creating and removing lab user accounts requires root. "
        "The lab only touches accounts it created."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        return {
            "token": mark,
            "group": f"lpl{mark}ops",
            "operator": f"lpl{mark}mira",
            "service": f"lpl{mark}svc",
            "helper": f"lpl{mark}noah",
            "departed": f"lpl{mark}old",
        }

    def setup(self, ctx: LabContext) -> None:
        for name in (
            ctx.var("operator"),
            ctx.var("service"),
            ctx.var("helper"),
            ctx.var("departed"),
        ):
            ensure_absent_user(name)
        ensure_absent_group(ctx.var("group"))

        # Track the service account the student will create so cleanup removes it.
        ctx.track("user", name=ctx.var("service"))

        # The helper account exists but cannot log in. The student repairs it.
        run(
            [
                "useradd",
                "--create-home",
                "--shell",
                "/usr/sbin/nologin",
                "--comment",
                "Lab helper",
                ctx.var("helper"),
            ]
        )
        ctx.track("user", name=ctx.var("helper"))

        run(
            [
                "useradd",
                "--create-home",
                "--shell",
                "/bin/bash",
                "--comment",
                "Departed contractor",
                ctx.var("departed"),
            ]
        )
        ctx.track("user", name=ctx.var("departed"))
        # Give the account a real, unlocked password so locking it is meaningful.
        # The random password goes only to chpasswd and is never saved or shown.
        password = secrets.token_urlsafe(32)
        run(["chpasswd"], input_text=f"{ctx.var('departed')}:{password}\n")
        ctx.variables["departed_has_password"] = True

        shutil.copyfile(self.data_dir / "README.txt", ctx.workdir / "README.txt")
        chown_student(ctx.workdir, ctx.student)

    def tasks(self, ctx: LabContext) -> list[Task]:
        group = ctx.var("group")
        operator = ctx.var("operator")
        helper = ctx.var("helper")
        departed = ctx.var("departed")
        service = ctx.variables.get("service")
        if service:
            task5 = Task(
                5,
                "Create a non-login service account",
                (
                    f"Create a service account named {service} with no home directory "
                    "and login shell /usr/sbin/nologin."
                ),
                ["useradd"],
                "Practice creating a non-login service account with useradd -M -s /usr/sbin/nologin.",
                [
                    "Service accounts should not allow interactive shell logins.",
                    "Use -M (or --no-create-home) and -s /usr/sbin/nologin with useradd.",
                    f"The account name must be {service}.",
                ],
            )
        else:
            # Backward compatibility for a users lab started before this update.
            shared = ctx.workdir / "shared"
            task5 = Task(
                5,
                "Prepare the shared directory",
                (
                    f"Make {shared} owned by user {operator} and group {group}, "
                    "and set its mode to 2770."
                ),
                ["groups", "useradd"],
                "Practice combining ownership and group access on a shared directory.",
                [
                    "chown can set both the user and the group.",
                    "The mode 2770 includes the setgid bit.",
                    "The directory already exists in the lab workspace.",
                ],
            )
        return [
            Task(
                1,
                "Create the operations group",
                f"Create a group named {group}.",
                ["groups"],
                "Practice creating a group with groupadd and checking it with getent.",
                [
                    "Groups are listed in /etc/group.",
                    "groupadd creates a new group.",
                    f"Use the exact group name {group}.",
                ],
            ),
            Task(
                2,
                "Create the operator account",
                (
                    f"Create user {operator} with a home directory, login shell /bin/bash, "
                    "and the comment Lab operator."
                ),
                ["useradd"],
                "Practice useradd options for home directory, shell, and comment.",
                [
                    "useradd does not create a home directory unless you ask it to.",
                    "The comment is stored in the GECOS field.",
                    f"The account name must be {operator}.",
                ],
            ),
            Task(
                3,
                "Add the operator to the group",
                f"Make {operator} a member of {group}. Keep the user's existing primary group.",
                ["groups"],
                "Practice adding a supplementary group without replacing the primary group.",
                [
                    "A supplementary group is added; it does not replace the primary group.",
                    "usermod can change group membership.",
                    "id or getent can confirm the membership.",
                ],
            ),
            Task(
                4,
                "Lock the departed account",
                (
                    f"User {departed} has left. Lock that account so it cannot log in with a password. "
                    "Do not delete the account."
                ),
                ["account-lock"],
                "Practice locking an account instead of deleting it.",
                [
                    "A locked password is different from a deleted user.",
                    "passwd can lock an account.",
                    f"Leave the account {departed} in place.",
                ],
            ),
            task5,
            Task(
                6,
                "Repair the helper login",
                (
                    f"User {helper} exists but cannot start a normal shell. "
                    f"Set that account's login shell to /bin/bash and add {helper} to {group}."
                ),
                ["break-fix", "useradd", "groups"],
                "Practice diagnosing a nologin shell and missing group membership.",
                [
                    "Check the account with getent passwd.",
                    "The current shell is not a normal login shell.",
                    "Fix the shell and the group membership.",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        group = ctx.var("group")
        operator = ctx.var("operator")
        helper = ctx.var("helper")
        departed = ctx.var("departed")

        if number == 1:
            if not group_exists(group):
                return Grade(False, f"Group {group} does not exist.")
            return Grade(True, f"Group {group} exists.")

        if number == 2:
            info = user_info(operator)
            if info is None:
                return Grade(False, f"User {operator} does not exist.")
            if info.pw_shell != "/bin/bash":
                return Grade(False, f"User {operator} does not have login shell /bin/bash.")
            if "Lab operator" not in (info.pw_gecos or ""):
                return Grade(False, f"User {operator} does not have the comment Lab operator.")
            if not Path(info.pw_dir).is_dir():
                return Grade(False, f"User {operator} does not have a home directory.")
            return Grade(True, f"User {operator} was created with the requested settings.")

        if number == 3:
            if user_info(operator) is None or not group_exists(group):
                return Grade(False, "The operator account or the operations group is missing.")
            if operator not in group_members(group):
                return Grade(False, f"User {operator} is not a member of {group}.")
            return Grade(True, f"User {operator} is a member of {group}.")

        if number == 4:
            info = user_info(departed)
            if info is None:
                return Grade(False, f"User {departed} was deleted. The task asked you to lock the account.")
            shadow = _shadow_password(departed)
            if shadow is None:
                return Grade(False, f"Could not read the password state for {departed}.")
            if not (shadow.startswith("!") or shadow.startswith("*")):
                return Grade(False, f"User {departed} is not locked.")
            if ctx.variables.get("departed_has_password") and not shadow.startswith("!$"):
                return Grade(False, f"User {departed} does not have a locked password hash.")
            return Grade(True, f"User {departed} is locked and still present.")

        if number == 5:
            service = ctx.variables.get("service")
            if service:
                info = user_info(service)
                if info is None:
                    return Grade(False, f"User {service} does not exist.")
                if info.pw_shell not in {"/usr/sbin/nologin", "/sbin/nologin"}:
                    return Grade(False, f"User {service} does not have login shell /usr/sbin/nologin.")
                if info.pw_dir and Path(info.pw_dir).is_dir():
                    return Grade(False, f"User {service} should not have a home directory created on disk.")
                return Grade(True, f"Service account {service} was created with no home directory and nologin shell.")
            shared = ctx.workdir / "shared"
            owners = owner_names(shared)
            mode = file_mode(shared)
            if owners != (operator, group):
                return Grade(False, f"{shared} is not owned by {operator}:{group}.")
            if mode != 0o2770:
                return Grade(False, f"{shared} does not have mode 2770.")
            return Grade(True, "The shared directory has the requested owner, group, and mode.")

        if number == 6:
            info = user_info(helper)
            if info is None:
                return Grade(False, f"User {helper} is missing.")
            if info.pw_shell != "/bin/bash":
                return Grade(False, f"User {helper} still cannot start a normal login shell.")
            if helper not in group_members(group):
                return Grade(False, f"User {helper} is not a member of {group}.")
            return Grade(True, f"User {helper} can use a normal shell and is in {group}.")

        return Grade(False, "Unknown task.")


def _shadow_password(username: str) -> str | None:
    completed = run(["getent", "shadow", username], check=False)
    if completed.returncode != 0:
        return None
    parts = completed.stdout.strip().split(":")
    if len(parts) < 2:
        return None
    return parts[1]
