"""Start, grade, and clean up labs."""

from __future__ import annotations

import os
import random
import time
import uuid
from pathlib import Path
from typing import Any

from linux_practice_labs import state
from linux_practice_labs.labs import LABS, get_lab
from linux_practice_labs.labs.base import HINT_PENALTY, Lab, LabContext, cleanup_resources
from linux_practice_labs.safety import invoking_home, invoking_user


class LabError(RuntimeError):
    """A lab command could not be completed."""


def list_labs() -> str:
    history = state.load_history()
    completed = {entry.get("lab_id") for entry in history if entry.get("passed")}
    current = state.load_current()
    lines = [
        "Available labs",
        "",
        f"{'ID':<14} {'TYPE':<8} {'DIFFICULTY':<13} {'TOPIC':<14} {'STATE':<12} TITLE",
    ]
    for lab in LABS:
        if current and current.get("lab_id") == lab.id and current.get("status") in {"starting", "active", "finishing"}:
            status = "in progress"
        elif lab.id in completed:
            status = "completed"
        else:
            status = "not started"
        lines.append(
            f"{lab.id:<14} {lab.kind:<8} {lab.difficulty:<13} {lab.topic:<14} {status:<12} {lab.title}"
        )
    lines.append("")
    lines.append("Start a lab with: sudo lab start <id>")
    return "\n".join(lines)


def recover_interrupted() -> str | None:
    """Finish cleanup left behind by an interrupted start or finish."""
    current = state.load_current()
    if not current:
        return None
    status = current.get("status")
    if status == "starting":
        _cleanup_current(current)
        state.clear_current()
        return "An earlier lab start was interrupted. Temporary resources from that start were removed."
    if status == "finishing":
        _cleanup_current(current)
        if not current.get("recorded"):
            _record_result(current)
        state.clear_current()
        return "An earlier lab finish was interrupted. Grading was kept and leftover resources were removed."
    return None


def start_lab(lab_id: str) -> str:
    note = recover_interrupted()
    current = state.load_current()
    if current and current.get("status") == "active":
        raise LabError(
            f"Lab '{current.get('lab_id')}' is already in progress. "
            "Finish it, reset it, or abandon it first."
        )

    lab = get_lab(lab_id)
    if lab is None:
        raise LabError(f"Unknown lab '{lab_id}'. Run 'lab list' to see the available labs.")

    student = invoking_user()
    run_id = uuid.uuid4().hex[:10]
    work_root = Path("/var/tmp/linux-practice-labs")
    workdir = work_root / f"{lab.id}-{run_id}"
    if workdir.exists():
        raise LabError(f"{workdir} already exists. The lab will not reuse it.")

    rng = random.Random()
    variables = lab.make_variables(rng)
    ctx = LabContext(
        lab_id=lab.id,
        run_id=run_id,
        student=student,
        workdir=workdir,
        variables=variables,
    )
    ctx.track("path", path=str(workdir))

    current = {
        "status": "starting",
        "lab_id": lab.id,
        "run_id": run_id,
        "student": student,
        "workdir": str(workdir),
        "variables": variables,
        "resources": ctx.resources,
        "hints_used": {},
        "started_at": int(time.time()),
    }
    state.save_current(current)

    try:
        work_root.mkdir(parents=True, exist_ok=True)
        workdir.mkdir(parents=True, exist_ok=False)
        lab.setup(ctx)
        _reserve_student_created_names(lab, ctx)
    except Exception as exc:
        current["resources"] = ctx.resources
        current["variables"] = ctx.variables
        state.save_current(current)
        _cleanup_current(current)
        state.clear_current()
        raise LabError(f"Lab start failed and temporary resources were removed.\n{exc}") from exc

    current["status"] = "active"
    current["resources"] = ctx.resources
    current["variables"] = ctx.variables
    state.save_current(current)

    output = []
    if note:
        output.append(note)
        output.append("")
    output.append(_briefing(lab, ctx))
    return "\n".join(output)


def show_tasks() -> str:
    lab, ctx, current = _active()
    return _briefing(lab, ctx, include_header=True)


def show_hint(task_number: int | None) -> str:
    lab, ctx, current = _active()
    tasks = lab.tasks(ctx)
    if task_number is None:
        raise LabError("Choose a task number, for example: lab hint 1")
    task = _task_by_number(tasks, task_number)
    used = current.setdefault("hints_used", {})
    key = str(task.number)
    revealed = int(used.get(key, 0))
    if revealed >= len(task.hints):
        return f"No more hints for task {task.number}."
    hint = task.hints[revealed]
    used[key] = revealed + 1
    state.save_current(current)
    remaining = len(task.hints) - revealed - 1
    penalty = _hint_count(current) * HINT_PENALTY
    return (
        f"Hint {revealed + 1} for task {task.number}: {hint}\n"
        f"Hints revealed so far: {_hint_count(current)}. Current hint penalty: {penalty} points.\n"
        f"Further hints for this task: {remaining}."
    )


def check_progress() -> str:
    lab, ctx, current = _active()
    lines = [f"Progress for {lab.title}", ""]
    for task in lab.tasks(ctx):
        grade = lab.grade_task(ctx, task.number)
        mark = "done" if grade.passed else "not yet"
        lines.append(f"Task {task.number}: {mark}  {task.title}")
    lines.append("")
    lines.append("This check does not end the lab and does not show the answers.")
    return "\n".join(lines)


def finish_lab() -> str:
    lab, ctx, current = _active()
    current["status"] = "finishing"
    state.save_current(current)

    results = []
    for task in lab.tasks(ctx):
        grade = lab.grade_task(ctx, task.number)
        results.append(
            {
                "number": task.number,
                "title": task.title,
                "passed": grade.passed,
                "explanation": grade.explanation,
                "skills": task.skills,
                "practice": task.practice,
            }
        )

    passed_count = sum(1 for item in results if item["passed"])
    total = len(results)
    hint_penalty = _hint_count(current) * HINT_PENALTY
    raw = int(round((passed_count / total) * 100)) if total else 0
    score = max(0, raw - hint_penalty)
    passed = passed_count == total

    current["results"] = results
    current["score"] = score
    current["passed"] = passed
    current["hint_penalty"] = hint_penalty
    state.save_current(current)

    report = _finish_report(lab, current, results, score, hint_penalty, passed)
    _write_student_report(current, report)

    _cleanup_current(current)
    current["recorded"] = True
    _record_result(current)
    state.clear_current()
    return report


def reset_lab() -> str:
    current = state.load_current()
    if not current or current.get("status") not in {"active", "starting", "finishing"}:
        raise LabError("No lab is in progress.")
    lab_id = str(current.get("lab_id"))
    _cleanup_current(current)
    state.clear_current()
    return start_lab(lab_id)


def abandon_lab() -> str:
    note = recover_interrupted()
    current = state.load_current()
    if not current:
        if note:
            return note
        raise LabError("No lab is in progress.")
    lab_id = current.get("lab_id")
    _cleanup_current(current)
    state.clear_current()
    return f"Lab '{lab_id}' was abandoned. Temporary resources created by the lab were removed."


def status_text() -> str:
    note = recover_interrupted()
    current = state.load_current()
    if not current:
        text = "No lab is in progress."
        return f"{note}\n{text}" if note else text
    return (
        f"Lab: {current.get('lab_id')}\n"
        f"Status: {current.get('status')}\n"
        f"Workspace: {current.get('workdir')}\n"
        f"Hints revealed: {_hint_count(current)}"
    )


def overall_report() -> str:
    history = state.load_history()
    if not history:
        return "No finished labs are recorded yet."

    skill_totals: dict[str, list[bool]] = {}
    lines = ["Overall report", ""]
    for entry in history:
        lines.append(
            f"{entry.get('lab_id')}: score {entry.get('score')} "
            f"({'passed' if entry.get('passed') else 'not passed'})"
        )
        for result in entry.get("results", []):
            for skill in result.get("skills", []):
                skill_totals.setdefault(skill, []).append(bool(result.get("passed")))

    lines.append("")
    lines.append("Skills")
    strengths = []
    weaknesses = []
    for skill, outcomes in sorted(skill_totals.items()):
        rate = sum(1 for item in outcomes if item) / len(outcomes)
        label = f"{skill}: {int(round(rate * 100))}% of related tasks passed"
        if rate >= 0.8:
            strengths.append(label)
        else:
            weaknesses.append(label)
    lines.append("Strengths:")
    if strengths:
        lines.extend(f"  {item}" for item in strengths)
    else:
        lines.append("  none yet")
    lines.append("Weaknesses:")
    if weaknesses:
        lines.extend(f"  {item}" for item in weaknesses)
    else:
        lines.append("  none")
    lines.append("")
    lines.append("This report is stored only on this machine.")
    return "\n".join(lines)


def _active() -> tuple[Lab, LabContext, dict[str, Any]]:
    note = recover_interrupted()
    if note:
        raise LabError(note + "\nStart the lab again when you are ready.")
    current = state.load_current()
    if not current or current.get("status") != "active":
        raise LabError("No lab is in progress. Start one with: sudo lab start <id>")
    lab = get_lab(str(current.get("lab_id")))
    if lab is None:
        raise LabError("The active lab is no longer registered.")
    ctx = _context_from_current(current)
    lab.restore(ctx)
    current["resources"] = ctx.resources
    current["variables"] = ctx.variables
    state.save_current(current)
    return lab, ctx, current


def _context_from_current(current: dict[str, Any]) -> LabContext:
    return LabContext(
        lab_id=str(current["lab_id"]),
        run_id=str(current["run_id"]),
        student=str(current["student"]),
        workdir=Path(str(current["workdir"])),
        variables=dict(current.get("variables") or {}),
        resources=list(current.get("resources") or []),
    )


def _cleanup_current(current: dict[str, Any]) -> None:
    lab = get_lab(str(current.get("lab_id")))
    ctx = _context_from_current(current)
    if lab is not None:
        lab.cleanup(ctx)
    else:
        cleanup_resources(ctx.resources)
    # Always try the workspace path, even if tracking was incomplete.
    workdir = current.get("workdir")
    if workdir:
        cleanup_resources([{"type": "path", "path": workdir}])


def _reserve_student_created_names(lab: Lab, ctx: LabContext) -> None:
    """Track names the student is asked to create so cleanup can remove them."""
    if lab.id == "users":
        ctx.track("group", name=ctx.var("group"))
        ctx.track("user", name=ctx.var("operator"))
    if lab.id == "storage":
        image = ctx.var("image")
        ctx.track("loop", file=image)


def _briefing(lab: Lab, ctx: LabContext, include_header: bool = True) -> str:
    lines = []
    if include_header:
        lines.append(lab.title)
        kind_label = "guided exercise" if lab.kind == "guided" else "lab"
        lines.append(f"Type: {kind_label}    Topic: {lab.topic}    Difficulty: {lab.difficulty}")
        lines.append("")
        lines.append(lab.summary)
        lines.append("")
        lines.append(f"Workspace: {ctx.workdir}")
        lines.append("")
        lines.append("Scenario")
        lines.append(_scenario(lab, ctx))
        lines.append("")
        lines.append("Tasks")
    for task in lab.tasks(ctx):
        lines.append(f"{task.number}. {task.title}")
        lines.append(f"   {task.prompt}")
    lines.append("")
    lines.append("Hints: sudo lab hint <task-number>")
    lines.append(
        f"Each hint you reveal subtracts {HINT_PENALTY} points from this lab's score. "
        "The first hint is general; later hints are more specific."
    )
    lines.append("Check progress without ending the lab: sudo lab check")
    lines.append("Finish and clean up: sudo lab finish")
    if lab.distro_notes:
        lines.append("")
        lines.append("Other distributions: " + lab.distro_notes)
    return "\n".join(lines)


def _scenario(lab: Lab, ctx: LabContext) -> str:
    if lab.scenario:
        return lab.scenario
    scenarios = {
        "files": (
            "You are covering the fileserver for a small team. An export went missing, "
            "logs need sorting, and an application config is broken."
        ),
        "users": (
            "A new operator is joining the team, a contractor has left, and a helper "
            "account cannot log in."
        ),
        "permissions": (
            "A project directory was copied with loose permissions. Shared folders, "
            "a drop directory, and a private plan all need the right access."
        ),
        "sudo": (
            "A deploy account needs to run two service helpers as root and nothing else. "
            "A draft sudoers file was left behind with syntax errors."
        ),
        "storage": (
            "A spare file-backed disk is available for a small data volume. "
            "The VM's real disks must stay untouched."
        ),
        "networking": (
            "Two lab namespaces are wired together, but they have no addresses yet. "
            "A hostname in one namespace points at the wrong place. "
            "The VM's SSH network must stay untouched."
        ),
    }
    return scenarios.get(lab.id, lab.summary)


def _task_by_number(tasks: list, number: int):
    for task in tasks:
        if task.number == number:
            return task
    raise LabError(f"There is no task {number} in this lab.")


def _hint_count(current: dict[str, Any]) -> int:
    used = current.get("hints_used") or {}
    return sum(int(value) for value in used.values())


def _finish_report(lab, current, results, score, hint_penalty, passed) -> str:
    lines = [
        f"Results for {lab.title}",
        "",
    ]
    learned = []
    weaknesses = []
    for item in results:
        mark = "PASS" if item["passed"] else "FAIL"
        lines.append(f"Task {item['number']}: {mark}  {item['title']}")
        lines.append(f"  {item['explanation']}")
        if item["passed"]:
            learned.extend(item["skills"])
        else:
            weaknesses.append(item)
    lines.append("")
    lines.append(f"Score: {score}/100")
    if hint_penalty:
        lines.append(f"Hint penalty: {hint_penalty} points")
    lines.append("Lab result: " + ("passed" if passed else "not passed"))
    lines.append("")
    lines.append("Skills practised successfully:")
    if learned:
        for skill in _unique(learned):
            lines.append(f"  {skill}")
    else:
        lines.append("  none")
    lines.append("")
    lines.append("Weaknesses and what to practise next:")
    if weaknesses:
        for item in weaknesses:
            lines.append(f"  Task {item['number']} ({', '.join(item['skills'])}): {item['practice']}")
    else:
        lines.append("  none")
    lines.append("")
    lines.append("Temporary resources created by this lab have been released.")
    lines.append("If your terminal is still inside the lab workspace, run: cd ~")
    return "\n".join(lines)


def _record_result(current: dict[str, Any]) -> None:
    if not current.get("results"):
        return
    state.append_history(
        {
            "lab_id": current.get("lab_id"),
            "run_id": current.get("run_id"),
            "score": current.get("score"),
            "passed": current.get("passed"),
            "results": current.get("results"),
            "finished_at": int(time.time()),
        }
    )


def _write_student_report(current: dict[str, Any], report: str) -> None:
    student = str(current.get("student") or invoking_user())
    home = invoking_home(student)
    directory = state.student_report_dir(home)
    try:
        created: list[Path] = []
        candidate = directory
        while home in candidate.parents:
            if not candidate.exists() and not candidate.is_symlink():
                created.append(candidate)
            candidate = candidate.parent
        directory.mkdir(parents=True, exist_ok=True)
        if os.geteuid() == 0 and student != "root":
            import pwd

            info = pwd.getpwnam(student)
            # Newly created parent folders such as ~/.local belong to the student.
            for folder in reversed(created):
                os.chown(folder, info.pw_uid, info.pw_gid, follow_symlinks=False)
        path = directory / "last-report.txt"
        path.write_text(report + "\n", encoding="utf-8")
        overall = directory / "report.txt"
        # The overall report is written after history is updated by the caller if needed.
        if os.geteuid() == 0 and student != "root":
            import pwd

            info = pwd.getpwnam(student)
            os.chown(directory, info.pw_uid, info.pw_gid)
            os.chown(path, info.pw_uid, info.pw_gid)
    except OSError:
        return


def _unique(items: list[str]) -> list[str]:
    seen = set()
    ordered = []
    for item in items:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered
