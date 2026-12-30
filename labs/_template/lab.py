"""Template lab. Copy this folder to labs/NN-name/ and edit it.

Folders whose names start with "_" are not loaded as labs.
"""

from __future__ import annotations

import random
import shutil

from linux_practice_labs.labs.base import Lab, LabContext, Task, Grade, token, chown_student

# For multi-machine labs (running on workstation against servera / serverb),
# import the root-only SSH helpers from linux_practice_labs.remote:
#   from linux_practice_labs.remote import (
#       remote_run,        # remote_run("servera", ["systemctl", "is-active", "ssh"])
#       remote_write_text, # remote_write_text("servera", "/etc/...", content, mode="0644")
#       remote_read_text,  # remote_read_text("servera", "/etc/...")
#       check_environment, # check_environment() -> list[HostCheck]
#   )


class TemplateLab(Lab):
    id = "template"
    title = "Template lab"
    topic = "template"
    difficulty = "beginner"
    summary = "One sentence about the work."
    skills = ["template"]
    scenario = "Describe the situation the student walks into."
    distro_notes = "Say where other distributions differ."
    root_reason = "Explain why starting this lab needs root."

    def make_variables(self, rng: random.Random) -> dict:
        # Values that should change every run are chosen here.
        return {"token": token(rng)}

    def setup(self, ctx: LabContext) -> None:
        # Create only new resources, and track each one so cleanup removes it.
        # Static seed files live in this folder's data/ directory.
        shutil.copyfile(self.data_dir / "README.txt", ctx.workdir / "README.txt")
        (ctx.workdir / "message.txt").write_text(
            self.data_text("message.txt", token=ctx.var("token")), encoding="utf-8"
        )
        chown_student(ctx.workdir, ctx.student)

    def tasks(self, ctx: LabContext) -> list[Task]:
        return [
            Task(
                1,
                "Short title",
                f"What the student must accomplish. The token for this run is {ctx.var('token')}.",
                ["template"],
                "What to practise if this task fails.",
                ["General hint", "More specific hint", "Most specific hint"],
            )
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        # Inspect the real system. Do not read shell history.
        # Do not execute files the student wrote.
        if number == 1:
            return Grade(False, "Say what is still wrong, without giving the command.")
        return Grade(False, "Unknown task.")
