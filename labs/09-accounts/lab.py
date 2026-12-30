"""Lab: account lifecycle, password aging, su -, umask, and SUID auditing."""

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
    ensure_absent_group,
    chown_student,
)
from linux_practice_labs.util import run, user_exists, group_exists, read_text

# Host-specific settings kept in one place for future multi-host portability.
HOST_CONFIG = {
    "target_host": "localhost",
    "etc_passwd": Path("/etc/passwd"),
    "etc_group": Path("/etc/group"),
    "etc_shadow": Path("/etc/shadow"),
}


def _shadow_entry(username: str) -> list[str] | None:
    text = read_text(HOST_CONFIG["etc_shadow"])
    if not text:
        return None
    for line in text.splitlines():
        parts = line.split(":")
        if parts and parts[0] == username:
            return parts
    return None


def _has_active_password(entry: list[str] | None) -> bool:
    if not entry or len(entry) < 2:
        return False
    pw = entry[1]
    return bool(pw) and not pw.startswith(("!", "*"))


class AccountsLab(Lab):
    id = "accounts"
    title = "Account lifecycle and default permissions"
    topic = "accounts"
    difficulty = "beginner"
    summary = "Manage password aging, su -, user and group removal, umask defaults, SUID audits, and expired accounts."
    skills = ["passwd", "chage", "su", "userdel", "groupdel", "umask", "suid-audit", "break-fix"]
    distro_notes = (
        "Ubuntu and Debian store password hashes and aging fields in /etc/shadow and manage "
        "them with passwd and chage, matching RHEL and Fedora. Default umask settings live in "
        "/etc/login.defs and shell profile files across mainstream Linux distributions."
    )
    scenario = (
        "You are taking over account lifecycle hygiene on a shared Linux server. A new operator "
        "account needs a password aging policy and a login-shell verification, a retired user "
        "and group must be removed, a shared umask snippet is too restrictive, a directory "
        "needs an SUID audit, and an employee's account stopped working because it expired and locked."
    )
    root_reason = (
        "This lab creates temporary accounts, inspects /etc/shadow aging fields, sets SUID "
        "bits on test files, and removes all lab accounts on cleanup."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        return {
            "token": mark,
            "acct_user": f"lplacct-{mark}",
            "retired_user": f"lplold-{mark}",
            "retired_group": f"lploldgrp-{mark}",
            "expired_user": f"lplexp-{mark}",
            "shared_file": f"report-{mark}.txt",
            "shared_dir": f"dir-{mark}",
            "suid_a": f"tools/helper-{mark}",
            "suid_b": f"net/probe-{mark}",
            "normal_a": f"tools/viewer-{mark}",
            "normal_b": f"net/check-{mark}",
        }

    def setup(self, ctx: LabContext) -> None:
        work = ctx.workdir
        acct_user = ctx.var("acct_user")
        retired_user = ctx.var("retired_user")
        retired_group = ctx.var("retired_group")
        expired_user = ctx.var("expired_user")

        for u in (acct_user, retired_user, expired_user):
            ensure_absent_user(u)
        ensure_absent_group(retired_group)

        (work / "answers").mkdir()
        (work / "handoff").mkdir()
        (work / "profile").mkdir()
        (work / "shared").mkdir()
        (work / "audit-bin" / "tools").mkdir(parents=True)
        (work / "audit-bin" / "net").mkdir(parents=True)
        shutil.copyfile(self.data_dir / "README.txt", work / "README.txt")
        shutil.copyfile(self.data_dir / "shared-umask.sh", work / "profile" / "shared-umask.sh")

        # Task 1 & 2 user: created with locked password and default aging (min=0, max=99999, warn=7).
        run(["useradd", "-m", "-s", "/bin/bash", acct_user])
        ctx.track("user", name=acct_user)

        # Task 3 retired user and group.
        run(["useradd", "-m", "-s", "/bin/bash", retired_user])
        ctx.track("user", name=retired_user)
        run(["groupadd", retired_group])
        ctx.track("group", name=retired_group)

        # Task 5 SUID audit files.
        for rel, mode in [
            (ctx.var("suid_a"), 0o4755),
            (ctx.var("suid_b"), 0o4755),
            (ctx.var("normal_a"), 0o0755),
            (ctx.var("normal_b"), 0o0755),
        ]:
            target = work / "audit-bin" / rel
            target.write_text("#!/usr/bin/env bash\necho ok\n", encoding="utf-8")
            os.chmod(target, mode)

        # Task 6 expired & locked user.
        run(["useradd", "-m", "-s", "/bin/bash", expired_user])
        ctx.track("user", name=expired_user)
        run(["chpasswd"], input_text=f"{expired_user}:TempPass-{ctx.var('token')}!\n")
        run(["passwd", "-l", expired_user])
        run(["chage", "-E", "1970-01-02", expired_user])

        chown_student(work, ctx.student)
        # Keep workspace traversable by acct_user so 'su -' can write into handoff/.
        os.chmod(work, 0o755)
        acct_info = pwd.getpwnam(acct_user)
        os.chown(work / "handoff", acct_info.pw_uid, acct_info.pw_gid)
        os.chmod(work / "handoff", 0o755)
        # Re-apply SUID bits (chown clears SUID/SGID on Linux).
        for rel in (ctx.var("suid_a"), ctx.var("suid_b")):
            target = work / "audit-bin" / rel
            os.chown(target, 0, 0)
            os.chmod(target, 0o4755)

    def tasks(self, ctx: LabContext) -> list[Task]:
        work = ctx.workdir
        acct_user = ctx.var("acct_user")
        retired_user = ctx.var("retired_user")
        retired_group = ctx.var("retired_group")
        expired_user = ctx.var("expired_user")
        shared_file = ctx.var("shared_file")
        shared_dir = ctx.var("shared_dir")
        return [
            Task(
                1,
                "Set password and aging policy",
                (
                    f"Set an active password on {acct_user} and configure password aging with "
                    f"minimum 7 days, maximum 90 days, and warning 14 days."
                ),
                ["passwd", "chage"],
                "Practise setting passwords with passwd and aging policies with chage -m/-M/-W.",
                [
                    "Use passwd to set a password, then chage to adjust the aging fields.",
                    f"Run: sudo passwd {acct_user}  and  sudo chage -m 7 -M 90 -W 14 {acct_user}",
                ],
            ),
            Task(
                2,
                "Switch user with a login shell",
                (
                    f"Switch to {acct_user} using a login shell (su -). From that login shell, "
                    f"write the output of 'id -un' to {work}/handoff/whoami.txt and the output "
                    f"of 'pwd' (before changing directories) to {work}/handoff/home.txt."
                ),
                ["su"],
                "Practise starting a clean login shell for another account with su - <user>.",
                [
                    f"Use 'sudo su - {acct_user}' so the shell starts in {acct_user}'s home directory.",
                    f"Inside that shell run: id -un > {work}/handoff/whoami.txt && pwd > {work}/handoff/home.txt",
                ],
            ),
            Task(
                3,
                "Remove a retired user and group",
                (
                    f"Delete the retired user {retired_user} along with its home directory "
                    f"(/home/{retired_user}), and delete the unused group {retired_group}."
                ),
                ["userdel", "groupdel"],
                "Practise removing accounts and home directories cleanly with userdel -r and groupdel.",
                [
                    "userdel -r removes both the account and its home directory.",
                    f"Run: sudo userdel -r {retired_user} && sudo groupdel {retired_group}",
                ],
            ),
            Task(
                4,
                "Configure default permissions with umask",
                (
                    f"Edit {work}/profile/shared-umask.sh so sourcing it sets umask 0027. "
                    f"Then, using that umask, create a regular file at {work}/shared/{shared_file} "
                    f"(mode 0640) and a directory at {work}/shared/{shared_dir} (mode 0750)."
                ),
                ["umask"],
                "Practise calculating umask masks (0666 - 0027 = 0640 for files, 0777 - 0027 = 0750 for directories).",
                [
                    "Replace 'umask 0077' with 'umask 0027' in profile/shared-umask.sh.",
                    f"Source it in a subshell: ( source {work}/profile/shared-umask.sh && touch {work}/shared/{shared_file} && mkdir {work}/shared/{shared_dir} )",
                ],
            ),
            Task(
                5,
                "Audit SUID files",
                (
                    f"Find every regular file with the SUID bit set under {work}/audit-bin. "
                    f"Write their paths relative to {work}/audit-bin, sorted, one per line, "
                    f"into {work}/answers/suid-files.txt."
                ),
                ["suid-audit"],
                "Practise auditing setuid binaries with find -type f -perm -4000.",
                [
                    "Use find with -type f and -perm -4000, then strip the leading prefix and sort.",
                    f"Run: ( cd {work}/audit-bin && find . -type f -perm -4000 | sed 's|^\\./||' | sort > {work}/answers/suid-files.txt )",
                ],
            ),
            Task(
                6,
                "Repair an expired and locked account",
                (
                    f"The account {expired_user} cannot log in because it was both locked and "
                    f"expired. Remove the account expiration and unlock its password so the "
                    f"account is active again."
                ),
                ["chage", "passwd", "break-fix"],
                "Practise diagnosing login failures with chage -l and passwd -S, then fixing expiration and lock state.",
                [
                    f"Inspect the account with: sudo chage -l {expired_user} && sudo passwd -S {expired_user}",
                    f"Fix both with: sudo chage -E -1 {expired_user} && sudo passwd -u {expired_user}",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        work = ctx.workdir
        acct_user = ctx.var("acct_user")
        retired_user = ctx.var("retired_user")
        retired_group = ctx.var("retired_group")
        expired_user = ctx.var("expired_user")

        if number == 1:
            entry = _shadow_entry(acct_user)
            if not _has_active_password(entry):
                return Grade(False, f"{acct_user} does not have an active (unlocked) password yet.")
            assert entry is not None
            min_d, max_d, warn_d = entry[3], entry[4], entry[5]
            if (min_d, max_d, warn_d) != ("7", "90", "14"):
                return Grade(
                    False,
                    f"Expected aging min=7, max=90, warn=14; got min={min_d}, max={max_d}, warn={warn_d}.",
                )
            return Grade(True, f"{acct_user} has an active password and aging policy 7/90/14.")

        if number == 2:
            if not user_exists(acct_user):
                return Grade(False, f"User {acct_user} no longer exists.")
            info = pwd.getpwnam(acct_user)
            whoami = work / "handoff" / "whoami.txt"
            home = work / "handoff" / "home.txt"
            if not whoami.is_file() or not home.is_file():
                return Grade(False, "handoff/whoami.txt and handoff/home.txt must both exist.")
            if whoami.stat().st_uid != info.pw_uid or home.stat().st_uid != info.pw_uid:
                return Grade(False, f"Both handoff files must be owned by {acct_user} (created from su - {acct_user}).")
            if (read_text(whoami) or "").strip() != acct_user:
                return Grade(False, f"handoff/whoami.txt does not contain '{acct_user}'.")
            if (read_text(home) or "").strip() != info.pw_dir:
                return Grade(
                    False,
                    f"handoff/home.txt should contain '{info.pw_dir}' (the starting directory of 'su -').",
                )
            return Grade(True, f"Login shell switch to {acct_user} verified.")

        if number == 3:
            if user_exists(retired_user):
                return Grade(False, f"User {retired_user} still exists.")
            if Path(f"/home/{retired_user}").exists():
                return Grade(False, f"Home directory /home/{retired_user} was not removed.")
            if group_exists(retired_group):
                return Grade(False, f"Group {retired_group} still exists.")
            return Grade(True, f"Removed {retired_user}, its home directory, and group {retired_group}.")

        if number == 4:
            snippet = work / "profile" / "shared-umask.sh"
            if not snippet.is_file():
                return Grade(False, "profile/shared-umask.sh is missing.")
            proc = subprocess.run(
                ["bash", "-c", f"umask 0022; source {str(snippet)!r} >/dev/null 2>&1; umask"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if proc.returncode != 0 or proc.stdout.strip() != "0027":
                return Grade(
                    False,
                    f"Sourcing profile/shared-umask.sh produced umask '{proc.stdout.strip()}', expected '0027'.",
                )
            sfile = work / "shared" / ctx.var("shared_file")
            sdir = work / "shared" / ctx.var("shared_dir")
            if not sfile.is_file():
                return Grade(False, f"{sfile} was not created.")
            if not sdir.is_dir():
                return Grade(False, f"{sdir} was not created.")
            fmode = stat.S_IMODE(sfile.stat().st_mode)
            dmode = stat.S_IMODE(sdir.stat().st_mode)
            if fmode != 0o640:
                return Grade(False, f"{sfile.name} has mode {oct(fmode)}, expected 0o640.")
            if dmode != 0o750:
                return Grade(False, f"{sdir.name} has mode {oct(dmode)}, expected 0o750.")
            return Grade(True, "umask 0027 profile and resulting file/directory permissions verified.")

        if number == 5:
            ans = work / "answers" / "suid-files.txt"
            if not ans.is_file():
                return Grade(False, "answers/suid-files.txt was not created.")
            got = [line.strip().lstrip("./") for line in (read_text(ans) or "").splitlines() if line.strip()]
            expected = sorted([ctx.var("suid_a"), ctx.var("suid_b")])
            if got != expected:
                return Grade(False, f"Expected {expected}, got {got}.")
            return Grade(True, "SUID files audited accurately.")

        if number == 6:
            entry = _shadow_entry(expired_user)
            if not _has_active_password(entry):
                return Grade(False, f"{expired_user} is still locked or has no active password.")
            assert entry is not None
            expire = entry[7] if len(entry) > 7 else ""
            if expire not in ("", "-1"):
                return Grade(False, f"{expired_user} still has an account expiration set (shadow field 8 = '{expire}').")
            return Grade(True, f"{expired_user} is unlocked and no longer expired.")

        return Grade(False, f"Unknown task {number}.")
