"""Lab: redirection, pipes, and text processing."""

from __future__ import annotations

import os
import random
import shutil
from pathlib import Path

from linux_practice_labs.labs.base import Lab, LabContext, Task, Grade, token, chown_student
from linux_practice_labs.util import read_text


class TextProcLab(Lab):
    id = "textproc"
    title = "Redirection, pipes, and text processing"
    topic = "textproc"
    difficulty = "beginner"
    summary = "Redirect stdout and stderr, chain commands with pipes, and filter or transform text with grep, sort, uniq, cut, tr, sed, and awk."
    skills = ["redirection", "pipes", "grep", "regex", "cut-tr", "awk", "sed", "break-fix"]
    distro_notes = (
        "Ubuntu, Debian, RHEL, and Fedora ship GNU grep, sed, sort, uniq, cut, and tr. "
        "Ubuntu installs mawk by default rather than gawk, though standard awk field "
        "and pattern syntax used here works identically in both."
    )
    scenario = (
        "A noisy collector script mixes status messages with errors, CSV exports and "
        "web logs need filtering and aggregation, and a service configuration file "
        "contains stale internal hostnames and a commented-out timeout."
    )
    root_reason = (
        "This lab creates a temporary workspace owned by your user and records lab "
        "state in /var/lib/linux-practice-labs."
    )

    def make_variables(self, rng: random.Random) -> dict:
        mark = token(rng)
        prefix = f"E{mark[:2].upper()}"
        return {
            "token": mark,
            "prefix": prefix,
            "code1": rng.randint(100, 499),
            "code2": rng.randint(500, 899),
            "ms1": rng.randint(410, 690),
            "ms2": rng.randint(710, 990),
        }

    def setup(self, ctx: LabContext) -> None:
        work = ctx.workdir
        mark = ctx.var("token")
        prefix = ctx.var("prefix")
        c1 = ctx.var("code1")
        c2 = ctx.var("code2")
        ms1 = ctx.var("ms1")
        ms2 = ctx.var("ms2")

        for sub in ("answers", "bin", "data", "logs", "config"):
            (work / sub).mkdir(parents=True)
        shutil.copyfile(self.data_dir / "README.txt", work / "README.txt")

        # Task 1: collector script emitting both stdout and stderr
        collector = work / "bin" / "collector.sh"
        collector.write_text(
            "#!/usr/bin/env bash\n"
            f"echo 'OK metric-alpha {mark}'\n"
            f"echo 'ERR sensor-offline {mark}' >&2\n"
            f"echo 'OK metric-beta {mark}'\n"
            f"echo 'ERR disk-timeout {mark}' >&2\n",
            encoding="utf-8",
        )
        os.chmod(collector, 0o755)

        # Task 2: two unsorted batches with duplicates
        (work / "data" / "batch1.txt").write_text(
            f"zeta-{mark}\nalpha-{mark}\ngamma-{mark}\nalpha-{mark}\n",
            encoding="utf-8",
        )
        (work / "data" / "batch2.txt").write_text(
            f"beta-{mark}\ngamma-{mark}\ndelta-{mark}\n",
            encoding="utf-8",
        )

        # Task 3: auth.log for regex grep
        auth_lines = [
            f"INFO {prefix}-{c1} login succeeded",
            f"WARN {prefix}-{c1} password retry exceeded",
            f"ERR {prefix}-99 malformed short code",
            f"ERR {prefix}-{c2} token signature mismatch",
            f"DEBUG note WARN {prefix}-{c1} not at line start",
            f"WARN {prefix}-ABCD non-numeric code",
        ]
        (work / "logs" / "auth.log").write_text("\n".join(auth_lines) + "\n", encoding="utf-8")

        # Task 4: colon-delimited users.csv
        csv_lines = [
            "alice:engineering:dev:alice@example.com",
            "bob:ops:sre:bob@example.com",
            "carol:engineering:lead:carol@example.com",
            "dave:finance:analyst:dave@example.com",
            "erin:ops:admin:erin@example.com",
            f"frank:sec-{mark}:auditor:frank@example.com",
        ]
        (work / "data" / "users.csv").write_text("\n".join(csv_lines) + "\n", encoding="utf-8")

        # Task 5: space-separated requests.log
        req_lines = [
            "2026-12-30T09:00:01Z GET /health 200 12",
            f"2026-12-30T09:00:02Z POST /api/orders-{mark} 500 {ms1}",
            "2026-12-30T09:00:03Z GET /api/users 200 45",
            "2026-12-30T09:00:04Z GET /api/items 404 18",
            f"2026-12-30T09:00:05Z GET /api/billing-{mark} 500 {ms2}",
            "2026-12-30T09:00:06Z POST /api/login 200 95",
        ]
        (work / "logs" / "requests.log").write_text("\n".join(req_lines) + "\n", encoding="utf-8")

        # Task 6: break-and-fix service.conf with stale hostnames and commented timeout
        (work / "config" / "service.conf").write_text(
            self.data_text("service.conf", token=mark),
            encoding="utf-8",
        )

        chown_student(work, ctx.student)

    def tasks(self, ctx: LabContext) -> list[Task]:
        work = ctx.workdir
        mark = ctx.var("token")
        prefix = ctx.var("prefix")
        return [
            Task(
                1,
                "Separate stdout and stderr",
                (
                    f"Run {work}/bin/collector.sh and redirect its standard output to "
                    f"{work}/answers/out.txt and its standard error to {work}/answers/err.txt."
                ),
                ["redirection"],
                "Practice separating standard output (1>) from standard error (2>).",
                [
                    "> redirects standard output (fd 1) and 2> redirects standard error (fd 2).",
                    f"Run {work}/bin/collector.sh > {work}/answers/out.txt 2> {work}/answers/err.txt.",
                    "Check both files to verify OK lines are in out.txt and ERR lines are in err.txt.",
                ],
            ),
            Task(
                2,
                "Combine, sort, and deduplicate with pipes",
                (
                    f"Combine {work}/data/batch1.txt and {work}/data/batch2.txt into "
                    f"{work}/answers/all-items.txt (for example with > and >> or cat), and "
                    f"produce a sorted, deduplicated list in {work}/answers/unique-items.txt "
                    "(for example using |, tee, sort, and uniq)."
                ),
                ["pipes", "redirection"],
                "Practice appending (>>), piping (|), tee, sort, and uniq.",
                [
                    "uniq only removes adjacent duplicates, so sort must run before uniq.",
                    f"You can combine batch1.txt and batch2.txt into all-items.txt, then pipe into sort | uniq > {work}/answers/unique-items.txt.",
                    f"Or in one pipeline: cat {work}/data/batch1.txt {work}/data/batch2.txt | tee {work}/answers/all-items.txt | sort | uniq > {work}/answers/unique-items.txt",
                ],
            ),
            Task(
                3,
                "Filter alerts with regular expressions",
                (
                    f"Search {work}/logs/auth.log for lines that start with WARN or ERR followed "
                    f"by a space and a code matching {prefix}-<3 digits>. Write only the matching "
                    f"lines to {work}/answers/alerts.txt."
                ),
                ["grep", "regex"],
                "Practice extended regular expressions with grep -E (anchors ^, alternation |, and [0-9]{3}).",
                [
                    "Use grep -E so ^, (...|...), and [0-9]{3} work as extended regular expressions.",
                    "Anchor the pattern at the start of the line with ^ so DEBUG lines do not match.",
                    f"Example: grep -E '^(WARN|ERR) {prefix}-[0-9]{{3}}\\b' {work}/logs/auth.log > {work}/answers/alerts.txt",
                ],
            ),
            Task(
                4,
                "Extract and uppercase columns with cut and tr",
                (
                    f"{work}/data/users.csv is colon-delimited (username:department:role:email). "
                    "Extract only the department column (field 2), convert it to uppercase, sort it, "
                    f"remove duplicates, and save the result to {work}/answers/departments.txt."
                ),
                ["cut-tr", "pipes"],
                "Practice extracting delimited fields with cut -d: -f2 and translating case with tr.",
                [
                    "cut -d: -f2 extracts the second colon-separated field.",
                    "Pipe through tr 'a-z' 'A-Z' (or tr '[:lower:]' '[:upper:]'), then sort -u.",
                    f"Save the final output to {work}/answers/departments.txt.",
                ],
            ),
            Task(
                5,
                "Summarize 500 errors with awk",
                (
                    f"{work}/logs/requests.log has five space-separated columns: "
                    "timestamp method endpoint status ms. Use awk to find every line whose "
                    "status ($4) is 500, print only '<endpoint> <ms>' ($3 and $5), sort the "
                    f"lines, and save them to {work}/answers/slow-500.txt."
                ),
                ["awk", "pipes"],
                "Practice filtering rows and selecting columns with awk.",
                [
                    "In awk, $4 is the fourth whitespace-separated field.",
                    "Match status 500 with '$4 == 500 { print $3, $5 }'.",
                    f"Pipe the awk output into sort and redirect to {work}/answers/slow-500.txt.",
                ],
            ),
            Task(
                6,
                "Repair a stale config with sed",
                (
                    f"{work}/config/service.conf still points to old-{mark}.internal and has "
                    "#timeout=30 commented out. Use sed to replace every occurrence of "
                    f"old-{mark}.internal with new-{mark}.internal and uncomment #timeout=30 "
                    "to timeout=30 in place, leaving all other lines intact."
                ),
                ["break-fix", "sed"],
                "Practice in-place stream substitution with sed -i.",
                [
                    "sed -i edits a file in place (use sed without -i first to preview the change).",
                    f"Use the g flag (s/old-{mark}.internal/new-{mark}.internal/g) so every occurrence on a line is replaced.",
                    f"Also remove the leading # from #timeout=30 in {work}/config/service.conf.",
                ],
            ),
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        work = ctx.workdir
        mark = ctx.var("token")
        prefix = ctx.var("prefix")
        answers = work / "answers"

        if number == 1:
            expected_out = [f"OK metric-alpha {mark}", f"OK metric-beta {mark}"]
            expected_err = [f"ERR sensor-offline {mark}", f"ERR disk-timeout {mark}"]
            got_out = (read_text(answers / "out.txt") or "").splitlines()
            got_err = (read_text(answers / "err.txt") or "").splitlines()
            if got_out != expected_out:
                return Grade(False, "answers/out.txt does not match collector.sh's standard output.")
            if got_err != expected_err:
                return Grade(False, "answers/err.txt does not match collector.sh's standard error.")
            return Grade(True, "Standard output and standard error were separated cleanly.")

        if number == 2:
            b1 = (read_text(work / "data" / "batch1.txt") or "").splitlines()
            b2 = (read_text(work / "data" / "batch2.txt") or "").splitlines()
            got_all = (read_text(answers / "all-items.txt") or "").splitlines()
            got_uniq = (read_text(answers / "unique-items.txt") or "").splitlines()
            if sorted(got_all) != sorted(b1 + b2):
                return Grade(False, "answers/all-items.txt does not contain all lines from batch1.txt and batch2.txt.")
            if got_uniq != sorted(set(b1 + b2)):
                return Grade(False, "answers/unique-items.txt is not the sorted, deduplicated list of items.")
            return Grade(True, "Combined and deduplicated item lists are correct.")

        if number == 3:
            expected = [
                f"WARN {prefix}-{ctx.var('code1')} password retry exceeded",
                f"ERR {prefix}-{ctx.var('code2')} token signature mismatch",
            ]
            got = (read_text(answers / "alerts.txt") or "").splitlines()
            if got != expected:
                return Grade(False, "answers/alerts.txt does not contain only the matching WARN/ERR 3-digit code lines.")
            return Grade(True, "Regex alert filtering matched the exact lines.")

        if number == 4:
            expected = sorted({"ENGINEERING", "OPS", "FINANCE", f"SEC-{mark.upper()}"})
            got = [line.strip() for line in (read_text(answers / "departments.txt") or "").splitlines() if line.strip()]
            if got != expected:
                return Grade(False, "answers/departments.txt does not contain the sorted, unique, uppercase departments.")
            return Grade(True, "Departments were extracted, uppercased, and deduplicated.")

        if number == 5:
            expected = sorted([
                f"/api/orders-{mark} {ctx.var('ms1')}",
                f"/api/billing-{mark} {ctx.var('ms2')}",
            ])
            got = [
                " ".join(line.split())
                for line in (read_text(answers / "slow-500.txt") or "").splitlines()
                if line.strip()
            ]
            if got != expected:
                return Grade(False, "answers/slow-500.txt does not contain the sorted '<endpoint> <ms>' lines for status 500.")
            return Grade(True, "500-status endpoints and latencies were extracted with awk.")

        if number == 6:
            text = read_text(work / "config" / "service.conf") or ""
            lines = text.splitlines()
            if f"old-{mark}.internal" in text:
                return Grade(False, f"config/service.conf still contains old-{mark}.internal.")
            if f"primary=new-{mark}.internal" not in lines or f"fallback=new-{mark}.internal,new-{mark}.internal" not in lines:
                return Grade(False, f"config/service.conf does not have every host updated to new-{mark}.internal.")
            if "timeout=30" not in lines or "#timeout=30" in lines:
                return Grade(False, "timeout=30 is not uncommented in config/service.conf.")
            if "retries=5" not in lines:
                return Grade(False, "Other settings in config/service.conf (such as retries=5) must stay intact.")
            return Grade(True, "config/service.conf was repaired cleanly.")

        return Grade(False, "Unknown task.")
