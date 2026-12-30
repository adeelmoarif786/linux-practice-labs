"""Lab: viewing, counting, following, and editing text files."""

from __future__ import annotations

import os
import random
import shutil
import subprocess
import time
from pathlib import Path

from linux_practice_labs.labs.base import Lab, LabContext, Task, Grade, token, chown_student
from linux_practice_labs.util import read_text


class ViewingLab(Lab):
    id = "viewing"
    title = "Viewing and editing files"
    topic = "viewing"
    difficulty = "beginner"
    summary = "Inspect files with cat, less, head, tail, tail -f, and wc, and edit config files with nano or vim."
    skills = ["head-tail", "cat", "wc", "less", "tail-f", "nano", "break-fix"]
    distro_notes = (
        "cat, less, head, tail, and wc are standard across Linux distributions. "
        "Ubuntu Server installs nano by default; minimal RHEL or container images "
        "may ship only vi until nano or vim is installed."
    )
    scenario = (
        "A service is writing a live event stream, an event log needs inspection at "
        "both ends, a long manual hides an access key, and a broken configuration "
        "file needs editing in place."
    )
    root_reason = (
        "This lab creates a temporary workspace and a background log writer process "
        "that is tracked and stopped automatically when the lab ends."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        return {
            "token": mark,
            "less_key": f"KEY-{mark.upper()}-{rng.randint(100, 999)}",
            "live_code": f"LIVE-{mark.upper()}-{rng.randint(100, 999)}",
            "target_port": rng.randint(8100, 8999),
            "body_words": rng.randint(14, 24),
        }

    def setup(self, ctx: LabContext) -> None:
        work = ctx.workdir
        mark = ctx.var("token")
        (work / "answers").mkdir(parents=True)
        (work / "logs").mkdir()
        (work / "parts").mkdir()
        (work / "docs").mkdir()
        (work / "config").mkdir()
        shutil.copyfile(self.data_dir / "README.txt", work / "README.txt")

        # Task 1 & 3: 120-line event log
        event_lines = [f"2026-12-30T09:{i // 60:02d}:{i % 60:02d}Z event-{i:03d} run={mark}" for i in range(1, 121)]
        (work / "logs" / "events.log").write_text("\n".join(event_lines) + "\n", encoding="utf-8")

        # Task 2 & 3: three parts to concatenate, with deterministic word count in body
        (work / "parts" / "header.txt").write_text(f"=== REPORT {mark.upper()} ===\n", encoding="utf-8")
        words = [f"item{i}" for i in range(1, int(ctx.var("body_words")) + 1)]
        (work / "parts" / f"body-{mark}.txt").write_text(" ".join(words) + "\n", encoding="utf-8")
        (work / "parts" / "footer.txt").write_text("=== END OF REPORT ===\n", encoding="utf-8")

        # Task 4: 400-line manual with a hidden ACCESS_KEY line around line 260
        manual_lines = []
        key_line = 260
        for i in range(1, 401):
            if i == key_line:
                manual_lines.append(f"Section {i}: internal credential ACCESS_KEY={ctx.var('less_key')}")
            else:
                manual_lines.append(f"Section {i}: standard operational documentation line for run {mark}.")
        (work / "docs" / "manual.txt").write_text("\n".join(manual_lines) + "\n", encoding="utf-8")

        # Task 6: broken app.conf for editing with nano (or vim)
        (work / "config" / "app.conf").write_text(
            self.data_text("app.conf", token=mark),
            encoding="utf-8",
        )

        # Task 5: live log written by a tracked background process
        (work / "logs" / "live.log").write_text(f"service initialized run={mark}\n", encoding="utf-8")
        chown_student(work, ctx.student)
        self._start_live_writer(ctx)

    def restore(self, ctx: LabContext) -> None:
        pid = ctx.variables.get("writer_pid")
        if isinstance(pid, int) and _pid_alive(pid):
            return
        if (ctx.workdir / "logs").is_dir():
            self._start_live_writer(ctx)

    def _start_live_writer(self, ctx: LabContext) -> None:
        log_path = str(ctx.workdir / "logs" / "live.log")
        live_code = str(ctx.var("live_code"))
        script = (
            "import time\n"
            f"path = {log_path!r}\n"
            f"code = {live_code!r}\n"
            "for i in range(1, 601):\n"
            "    with open(path, 'a', encoding='utf-8') as f:\n"
            "        if i == 1 or i % 4 == 0:\n"
            "            f.write(f'tick={i} status=ok LIVE_CODE={code}\\n')\n"
            "        else:\n"
            "            f.write(f'tick={i} status=heartbeat\\n')\n"
            "        f.flush()\n"
            "    time.sleep(1.0)\n"
        )
        proc = subprocess.Popen(
            ["python3", "-c", script],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        ctx.track("process", pid=proc.pid)
        ctx.variables["writer_pid"] = proc.pid
        time.sleep(0.3)

    def tasks(self, ctx: LabContext) -> list[Task]:
        work = ctx.workdir
        mark = ctx.var("token")
        port = ctx.var("target_port")
        return [
            Task(
                1,
                "Inspect the top and bottom of a log",
                (
                    f"{work}/logs/events.log contains 120 lines. Save the first 3 lines to "
                    f"{work}/answers/top.txt and the last 4 lines to {work}/answers/bottom.txt."
                ),
                ["head-tail"],
                "Practice viewing the beginning and end of files with head -n and tail -n.",
                [
                    "head -n 3 prints the first 3 lines; tail -n 4 prints the last 4 lines.",
                    f"Redirect head's output to {work}/answers/top.txt and tail's output to {work}/answers/bottom.txt.",
                    f"Example: head -n 3 {work}/logs/events.log > {work}/answers/top.txt",
                ],
            ),
            Task(
                2,
                "Combine files with cat",
                (
                    f"Concatenate {work}/parts/header.txt, {work}/parts/body-{mark}.txt, and "
                    f"{work}/parts/footer.txt (in that order) into {work}/answers/combined.txt."
                ),
                ["cat"],
                "Practice combining multiple files in order with cat.",
                [
                    "cat accepts multiple file paths and prints them in the order given.",
                    f"Pass header.txt, body-{mark}.txt, and footer.txt to cat and save to {work}/answers/combined.txt.",
                    f"Example: cat {work}/parts/header.txt {work}/parts/body-{mark}.txt {work}/parts/footer.txt > {work}/answers/combined.txt",
                ],
            ),
            Task(
                3,
                "Count lines and words with wc",
                (
                    f"Count the lines in {work}/logs/events.log and the words in {work}/parts/body-{mark}.txt. "
                    f"Write the line count on line 1 and the word count on line 2 of {work}/answers/counts.txt "
                    "(numbers only)."
                ),
                ["wc"],
                "Practice counting lines (-l) and words (-w) with wc.",
                [
                    "wc -l counts lines and wc -w counts words.",
                    "Write only the two numbers (no filenames) to answers/counts.txt.",
                    f"Check both counts with wc -l {work}/logs/events.log and wc -w {work}/parts/body-{mark}.txt.",
                ],
            ),
            Task(
                4,
                "Search a long document with less",
                (
                    f"{work}/docs/manual.txt has 400 lines and contains one ACCESS_KEY=... entry. "
                    f"Open it with less, search for ACCESS_KEY, and write only the key value (after =) "
                    f"to {work}/answers/key.txt."
                ),
                ["less"],
                "Practice paging and searching inside long files with less (press / to search, q to quit).",
                [
                    f"Open {work}/docs/manual.txt with less, press /, type ACCESS_KEY, and press Enter.",
                    "Press q to exit less once you see the value after ACCESS_KEY=.",
                    f"Write only the key value (for example KEY-XXXX-123) to {work}/answers/key.txt.",
                ],
            ),
            Task(
                5,
                "Follow a live log with tail -f",
                (
                    f"A background process is actively appending lines to {work}/logs/live.log. "
                    "Follow the file with tail -f until you see a LIVE_CODE=... entry, press Ctrl+C "
                    f"to stop following, and write only the code value (after =) to {work}/answers/live-code.txt."
                ),
                ["tail-f"],
                "Practice watching live log output with tail -f and stopping it with Ctrl+C.",
                [
                    f"Run tail -f {work}/logs/live.log and watch new lines arrive.",
                    "Press Ctrl+C to return to the shell prompt after you see LIVE_CODE=.",
                    f"Write only the code value (for example LIVE-XXXX-123) to {work}/answers/live-code.txt.",
                ],
            ),
            Task(
                6,
                "Edit the broken configuration file",
                (
                    f"{work}/config/app.conf has broken settings (mode=debug, port=0, bind=0.0.0.0). "
                    "Edit the file in place with nano (or vim) so it has mode=production, "
                    f"port={port}, and bind=127.0.0.1, keeping the comments and app_name line intact."
                ),
                ["break-fix", "nano"],
                "Practice editing a configuration file in place with nano (Ctrl+O to save, Ctrl+X to exit) or vim.",
                [
                    f"Open {work}/config/app.conf in nano (or vim).",
                    f"Change mode to production, port to {port}, and bind to 127.0.0.1. Leave the other lines alone.",
                    "In nano, press Ctrl+O then Enter to save, and Ctrl+X to exit.",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        work = ctx.workdir
        mark = ctx.var("token")
        answers = work / "answers"

        if number == 1:
            events = (read_text(work / "logs" / "events.log") or "").splitlines()
            top = (read_text(answers / "top.txt") or "").splitlines()
            bottom = (read_text(answers / "bottom.txt") or "").splitlines()
            if top != events[:3]:
                return Grade(False, "answers/top.txt does not match the first 3 lines of logs/events.log.")
            if bottom != events[-4:]:
                return Grade(False, "answers/bottom.txt does not match the last 4 lines of logs/events.log.")
            return Grade(True, "The top and bottom log slices match.")

        if number == 2:
            expected = (
                (read_text(work / "parts" / "header.txt") or "")
                + (read_text(work / "parts" / f"body-{mark}.txt") or "")
                + (read_text(work / "parts" / "footer.txt") or "")
            )
            got = read_text(answers / "combined.txt") or ""
            if got != expected:
                return Grade(False, "answers/combined.txt does not match header + body + footer in order.")
            return Grade(True, "The three files were concatenated in order.")

        if number == 3:
            lines = [line.strip() for line in (read_text(answers / "counts.txt") or "").splitlines() if line.strip()]
            expected = ["120", str(ctx.var("body_words"))]
            if lines != expected:
                return Grade(False, "answers/counts.txt must have the line count of events.log on line 1 and word count of body on line 2.")
            return Grade(True, "Line and word counts are correct.")

        if number == 4:
            got = (read_text(answers / "key.txt") or "").strip()
            if got != str(ctx.var("less_key")):
                return Grade(False, "answers/key.txt does not contain the ACCESS_KEY value from docs/manual.txt.")
            return Grade(True, "The access key was found inside the long manual.")

        if number == 5:
            got = (read_text(answers / "live-code.txt") or "").strip()
            if got != str(ctx.var("live_code")):
                return Grade(False, "answers/live-code.txt does not contain the LIVE_CODE value from logs/live.log.")
            return Grade(True, "The live log code was captured correctly.")

        if number == 6:
            text = read_text(work / "config" / "app.conf") or ""
            lines = [line.strip() for line in text.splitlines()]
            required = {
                f"app_name=portal-{mark}",
                "mode=production",
                f"port={ctx.var('target_port')}",
                "bind=127.0.0.1",
            }
            if not any(line.startswith("#") for line in lines):
                return Grade(False, "Keep the comment lines in config/app.conf.")
            if not required.issubset(set(lines)):
                return Grade(False, "config/app.conf does not have all required settings (mode, port, bind, and original app_name).")
            if any(bad in lines for bad in ("mode=debug", "port=0", "bind=0.0.0.0")):
                return Grade(False, "config/app.conf still contains one of the broken settings.")
            return Grade(True, "config/app.conf was edited cleanly in place.")

        return Grade(False, "Unknown task.")


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False
