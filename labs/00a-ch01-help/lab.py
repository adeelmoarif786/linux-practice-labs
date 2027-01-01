"""Chapter 1 Guided Exercise: Getting Help on Ubuntu."""

from __future__ import annotations

import os
import pwd
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from linux_practice_labs.labs.base import (
    Grade,
    Lab,
    LabContext,
    Task,
    chown_student,
    ensure_absent_path,
)
from linux_practice_labs.util import run


class Ch01HelpGuidedLab(Lab):
    id = "ch01-help"
    kind = "guided"
    title = "Guided Exercise: Getting Help on Ubuntu"
    topic = "ch01-help"
    difficulty = "beginner"
    summary = "Use --help, man sections, apropos (man -k), and /usr/share/doc to look up Ubuntu commands and files."
    skills = [
        "command --help summaries",
        "man page sections",
        "apropos and man -k search",
        "/usr/share/doc package documentation",
    ]
    distro_notes = (
        "man, --help, apropos, and /usr/share/doc work the same on Ubuntu, Debian, "
        "RHEL, Fedora, SUSE, and Arch. Minimal container images may omit man pages until installed."
    )
    scenario = (
        "Follow the Chapter 1 Guided Exercise steps in your study notes. "
        "You will look up command options with --help, check manual sections with man, "
        "search descriptions with apropos (man -k), and inspect local package docs under /usr/share/doc."
    )

    def make_variables(self, rng: random.Random) -> dict[str, Any]:
        return {
            "expected_section": "5",
            "doc_pkg": "bash",
            "doc_file": "copyright",
        }

    def setup(self, ctx: LabContext) -> None:
        check_apropos = run(["apropos", "passwd"], check=False)
        if check_apropos.returncode != 0 or "passwd (1)" not in check_apropos.stdout:
            run(["mandb", "-q"], check=False)

        answers = ctx.workdir / "answers"
        answers.mkdir(parents=True, exist_ok=True)
        (ctx.workdir / "README.txt").write_text(
            self.data_text("README.txt", workdir=ctx.workdir),
            encoding="utf-8",
        )
        chown_student(ctx.workdir, ctx.student)

        home = Path(pwd.getpwnam(ctx.student).pw_dir)
        link = home / "ch01-help"
        if not link.exists() and not link.is_symlink():
            link.symlink_to(ctx.workdir)
            info = pwd.getpwnam(ctx.student)
            try:
                os.lchown(link, info.pw_uid, info.pw_gid)
            except OSError:
                pass
            ctx.track("path", path=str(link))

    def tasks(self, ctx: LabContext) -> list[Task]:
        answers = ctx.workdir / "answers"
        return [
            Task(
                number=1,
                title="Use --help to format the UTC year with date",
                prompt=(
                    f"Run 'date --help' to check the UTC option (-u) and the 4-digit year format (%Y). "
                    f"Save the current 4-digit UTC year to {answers / 'utc-year.txt'}."
                ),
                skills=["command --help summaries"],
                practice="Run 'date --help' and practise 'date -u +%Y > answers/utc-year.txt'.",
                hints=[
                    "Run 'date --help' and look for the option that prints Coordinated Universal Time (UTC) and the %Y format code.",
                    f"Run: date -u +%Y > {answers / 'utc-year.txt'}",
                ],
            ),
            Task(
                number=2,
                title="Identify the manual section for /etc/passwd",
                prompt=(
                    f"Use 'man' to check the difference between the passwd command (section 1) and the "
                    f"/etc/passwd file format. Write the manual section number for the /etc/passwd file format "
                    f"to {answers / 'section.txt'}."
                ),
                skills=["man page sections"],
                practice="Review 'man man' for the numbered sections: 1 is user commands, 5 is file formats, 8 is admin commands.",
                hints=[
                    "Section 1 documents user commands and section 5 documents file formats and conventions.",
                    f"Run: echo 5 > {answers / 'section.txt'}",
                ],
            ),
            Task(
                number=3,
                title="Search manual descriptions with apropos or man -k",
                prompt=(
                    f"Run 'apropos passwd' (or 'man -k passwd') and save its output to "
                    f"{answers / 'apropos-passwd.txt'}."
                ),
                skills=["apropos and man -k search"],
                practice="Practise searching manual page summaries with 'apropos <keyword>' or 'man -k <keyword>'.",
                hints=[
                    "Use output redirection '>' to save the output of 'apropos passwd' into the target file.",
                    f"Run: apropos passwd > {answers / 'apropos-passwd.txt'}",
                ],
            ),
            Task(
                number=4,
                title="Inspect package documentation under /usr/share/doc",
                prompt=(
                    f"List the contents of /usr/share/doc/bash and save the listing to "
                    f"{answers / 'bash-doc.txt'}."
                ),
                skills=["/usr/share/doc package documentation"],
                practice="Browse /usr/share/doc/<package> with 'ls' to find copyright, README, and example files.",
                hints=[
                    "Use 'ls /usr/share/doc/bash' and redirect its output to the answer file.",
                    f"Run: ls /usr/share/doc/bash > {answers / 'bash-doc.txt'}",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        answers = ctx.workdir / "answers"
        if number == 1:
            target = answers / "utc-year.txt"
            if not target.is_file():
                return Grade(False, f"{target} does not exist.")
            actual = target.read_text(encoding="utf-8", errors="replace").strip()
            expected = str(datetime.now(timezone.utc).year)
            if actual == expected:
                return Grade(True, f"utc-year.txt contains the current UTC year ({expected}).")
            return Grade(False, f"Expected '{expected}' in {target}, found '{actual}'.")

        if number == 2:
            target = answers / "section.txt"
            if not target.is_file():
                return Grade(False, f"{target} does not exist.")
            actual = target.read_text(encoding="utf-8", errors="replace").strip()
            expected = str(ctx.var("expected_section"))
            if actual == expected:
                return Grade(True, "section.txt correctly identifies manual section 5 (file formats).")
            return Grade(False, f"Expected '{expected}' in {target}, found '{actual}'.")

        if number == 3:
            target = answers / "apropos-passwd.txt"
            if not target.is_file():
                return Grade(False, f"{target} does not exist.")
            content = target.read_text(encoding="utf-8", errors="replace")
            has_1 = "passwd (1)" in content
            has_5 = "passwd (5)" in content
            if has_1 and has_5:
                return Grade(True, "apropos-passwd.txt contains the manual entries for passwd (1) and passwd (5).")
            return Grade(
                False,
                "apropos-passwd.txt should contain the output of 'apropos passwd' (including passwd (1) and passwd (5)).",
            )

        if number == 4:
            target = answers / "bash-doc.txt"
            if not target.is_file():
                return Grade(False, f"{target} does not exist.")
            lines = {line.strip() for line in target.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()}
            if ctx.var("doc_file") in lines:
                return Grade(True, "bash-doc.txt lists the files inside /usr/share/doc/bash.")
            return Grade(False, f"{target} does not list '{ctx.var('doc_file')}' from /usr/share/doc/bash.")

        raise ValueError(f"Unknown task {number}")
