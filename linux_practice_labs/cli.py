"""Command-line interface for Linux Practice Labs."""

from __future__ import annotations

import argparse
import sys

from linux_practice_labs import __version__, state
from linux_practice_labs.engine import (
    LabError,
    abandon_lab,
    check_progress,
    finish_lab,
    list_labs,
    overall_report,
    reset_lab,
    show_hint,
    show_tasks,
    start_lab,
    status_text,
)
from linux_practice_labs.labs import get_lab
from linux_practice_labs.safety import OVERRIDE_FLAG, SafetyError, reexec_with_sudo, require_virtual_machine


ROOT_COMMANDS = {
    "start": "Starting a lab creates temporary system resources and records them for cleanup.",
    "tasks": "Showing the active lab reads root-owned lab state.",
    "hint": "Recording a hint updates root-owned lab state.",
    "check": "Checking progress inspects system state created for the lab.",
    "finish": "Finishing a lab grades system state and removes the resources the lab created.",
    "reset": "Resetting a lab removes the current lab resources and prepares a fresh run.",
    "abandon": "Abandoning a lab removes the resources the lab created.",
    "status": "Status reads root-owned lab state.",
    "env": "Checking the multi-machine environment uses the root-owned lab SSH key.",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lab",
        description="Hands-on Linux sysadmin labs for a disposable Ubuntu virtual machine.",
    )
    parser.add_argument("--version", action="version", version=f"lab {__version__}")
    parser.add_argument(
        OVERRIDE_FLAG,
        action="store_true",
        help="Allow the tool to run when this system does not look like a virtual machine.",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("list", help="List labs, difficulty, and completion state.")
    start = sub.add_parser("start", help="Start a lab and print its tasks.")
    start.add_argument("lab_id")
    current_commands = {
        "tasks": sub.add_parser("tasks", help="Show the current lab tasks again."),
        "hint": sub.add_parser("hint", help="Reveal the next hint for a task."),
        "check": sub.add_parser("check", help="Check progress without ending the lab."),
        "finish": sub.add_parser("finish", help="Grade the lab, show the result, and clean up."),
        "reset": sub.add_parser("reset", help="Clean up the current lab and start it again."),
        "abandon": sub.add_parser("abandon", help="Stop the current lab and clean up."),
    }
    current_commands["hint"].add_argument("task_number", type=int)
    for command_parser in current_commands.values():
        command_parser.add_argument(
            "lab_id",
            nargs="?",
            default=None,
            metavar="id",
            help="Optional lab ID. If given, it must match the running lab.",
        )
    sub.add_parser("status", help="Show whether a lab is in progress.")
    sub.add_parser("report", help="Show strengths and weaknesses across finished labs.")
    env_parser = sub.add_parser("env", help="Inspect the multi-machine lab environment.")
    env_sub = env_parser.add_subparsers(dest="env_command")
    env_sub.add_parser("check", help="Check whether servera and serverb are reachable.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0

    try:
        if args.command != "list":
            require_virtual_machine(args.allow_non_vm)
        elif not args.allow_non_vm:
            # Listing is safe on any machine, but still mention the VM expectation.
            pass

        if args.command in ROOT_COMMANDS:
            reexec_with_sudo(ROOT_COMMANDS[args.command])

        if args.command == "list":
            print(list_labs())
            return 0
        if args.command == "report":
            print(overall_report())
            return 0
        if args.command == "env":
            if getattr(args, "env_command", None) == "check":
                from linux_practice_labs.remote import check_environment

                ok, text = check_environment()
                print(text)
                return 0 if ok else 1
            parser.parse_args(["env", "--help"])
            return 0

        with state.locked():
            requested = getattr(args, "lab_id", None)
            if args.command != "start" and requested is not None:
                current = state.load_current()
                if current:
                    running = current.get("lab_id")
                    lab = get_lab(requested)
                    if lab is None or lab.id != running:
                        retry = f"sudo lab {args.command}"
                        if args.command == "hint":
                            retry += f" {args.task_number}"
                        raise LabError(
                            f"The running lab is '{running}', not '{requested}'. Run: {retry}"
                        )
            if args.command == "start":
                print(start_lab(args.lab_id))
            elif args.command == "tasks":
                print(show_tasks())
            elif args.command == "hint":
                print(show_hint(args.task_number))
            elif args.command == "check":
                print(check_progress())
            elif args.command == "finish":
                print(finish_lab())
            elif args.command == "reset":
                print(reset_lab())
            elif args.command == "abandon":
                print(abandon_lab())
            elif args.command == "status":
                print(status_text())
            else:
                parser.print_help()
                return 1
    except (LabError, SafetyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
