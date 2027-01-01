"""CLI and safety tests that do not need a full lab run."""

from __future__ import annotations

import contextlib
import io
import os
import tempfile
import unittest
from unittest import mock

from linux_practice_labs import state
from linux_practice_labs.cli import build_parser, main
from linux_practice_labs.labs import LABS
from linux_practice_labs.safety import SafetyError, require_virtual_machine


class CliTests(unittest.TestCase):
    def test_help(self) -> None:
        self.assertEqual(main([]), 0)

    def test_list_runs(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["list"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("TYPE", text)
        self.assertIn("ch01-help", text)
        self.assertIn("guided", text)
        self.assertIn("ch01-lab", text)

    def test_curriculum_order(self) -> None:
        from linux_practice_labs.labs import lab_ids

        self.assertEqual(
            lab_ids(),
            [
                "ch01-help",
                "ch01-ssh",
                "ch01-lab",
                "ch02-files",
                "ch02-links",
                "navigation",
                "filemgmt",
                "viewing",
                "textproc",
                "files",
                "environment",
                "users",
                "permissions",
                "accounts",
                "sudo",
                "processes",
                "packages",
                "scripting",
                "systemd",
                "scheduling",
                "storage",
                "networking",
            ],
        )

    def test_non_vm_is_refused_by_default(self) -> None:
        with mock.patch("linux_practice_labs.safety.detect_virtualization", return_value="none"):
            with self.assertRaises(SafetyError):
                require_virtual_machine(False)
            self.assertEqual(require_virtual_machine(True), "none")


class OptionalLabIdTests(unittest.TestCase):
    actions = {
        "tasks": "show_tasks",
        "hint": "show_hint",
        "check": "check_progress",
        "finish": "finish_lab",
        "reset": "reset_lab",
        "abandon": "abandon_lab",
    }

    def setUp(self) -> None:
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        directory = stack.enter_context(tempfile.TemporaryDirectory())
        stack.enter_context(
            mock.patch.dict(os.environ, {"LINUX_PRACTICE_LABS_STATE": directory})
        )
        stack.enter_context(mock.patch("linux_practice_labs.cli.require_virtual_machine"))
        stack.enter_context(mock.patch("linux_practice_labs.cli.reexec_with_sudo"))
        self.mocks = {
            command: stack.enter_context(
                mock.patch(f"linux_practice_labs.cli.{function}", return_value=f"{command} done")
            )
            for command, function in self.actions.items()
        }

    def run_cli(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def base(self, command: str) -> list[str]:
        return ["hint", "2"] if command == "hint" else [command]

    def expected_call(self, command: str):
        return mock.call(2) if command == "hint" else mock.call()

    def start_state(self, lab_id: str, status: str = "active") -> None:
        state.save_current({"lab_id": lab_id, "status": status})

    def reset_mocks(self) -> None:
        for action in self.mocks.values():
            action.reset_mock()

    def test_commands_without_id(self) -> None:
        self.start_state("navigation")
        for command in self.actions:
            with self.subTest(command=command):
                self.reset_mocks()
                self.assertEqual(self.run_cli(self.base(command)), (0, f"{command} done\n", ""))
                self.assertEqual(self.mocks[command].call_args_list, [self.expected_call(command)])

    def test_matching_ids(self) -> None:
        for lab in LABS:
            self.start_state(lab.id)
            for command in self.actions:
                with self.subTest(lab=lab.id, command=command):
                    self.reset_mocks()
                    self.assertEqual(
                        self.run_cli(self.base(command) + [lab.id]),
                        (0, f"{command} done\n", ""),
                    )
                    self.assertEqual(
                        self.mocks[command].call_args_list, [self.expected_call(command)]
                    )

    def test_mismatched_and_unknown_ids_do_nothing(self) -> None:
        self.start_state("navigation")
        before = state.current_path().read_bytes()
        for given in ["users", "unknown-lab", "01-navigation", ""]:
            for command in self.actions:
                with self.subTest(command=command, given=given):
                    self.reset_mocks()
                    code, out, err = self.run_cli(self.base(command) + [given])
                    self.assertEqual(code, 1)
                    self.assertEqual(out, "")
                    retry = " ".join(["sudo", "lab", *self.base(command)])
                    self.assertEqual(
                        err,
                        f"The running lab is 'navigation', not '{given}'. Run: {retry}\n",
                    )
                    for action in self.mocks.values():
                        action.assert_not_called()
                    self.assertEqual(state.current_path().read_bytes(), before)

    def test_mismatch_protects_interrupted_labs(self) -> None:
        for status in ["starting", "finishing"]:
            self.start_state("navigation", status)
            for command in ["reset", "abandon"]:
                with self.subTest(status=status, command=command):
                    self.reset_mocks()
                    self.assertEqual(self.run_cli([command, "users"])[0], 1)
                    self.mocks[command].assert_not_called()
                    self.assertEqual(self.run_cli([command, "navigation"])[0], 0)
                    self.mocks[command].assert_called_once_with()

    def test_uses_same_id_resolution_as_start(self) -> None:
        self.start_state("navigation")
        navigation = next(lab for lab in LABS if lab.id == "navigation")

        def resolve(lab_id: str):
            return navigation if lab_id in {"navigation", "alias-navigation"} else None

        with mock.patch("linux_practice_labs.cli.get_lab", side_effect=resolve) as lookup:
            self.assertEqual(self.run_cli(["finish", "alias-navigation"])[0], 0)
            lookup.assert_called_once_with("alias-navigation")
            self.mocks["finish"].assert_called_once_with()

        self.assertEqual(self.run_cli(["abandon", "Navigation"])[0], 1)

    def test_no_running_lab_keeps_existing_behaviour(self) -> None:
        from linux_practice_labs import engine

        actual = {command: getattr(engine, function) for command, function in self.actions.items()}
        with contextlib.ExitStack() as stack:
            for command, function in self.actions.items():
                stack.enter_context(
                    mock.patch(f"linux_practice_labs.cli.{function}", side_effect=actual[command])
                )
            for command in self.actions:
                for given in ["navigation", "unknown-lab", "2"]:
                    with self.subTest(command=command, given=given):
                        expected = self.run_cli(self.base(command))
                        self.assertEqual(expected[0], 1)
                        self.assertIn("No lab is in progress.", expected[2])
                        self.assertEqual(self.run_cli(self.base(command) + [given]), expected)

    def test_hint_requires_numeric_task_number(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["hint", "2"])
        self.assertEqual(args.task_number, 2)
        self.assertIsNone(args.lab_id)
        self.assertEqual(parser.parse_args(["hint", "-1"]).task_number, -1)
        args = parser.parse_args(["hint", "2", "navigation"])
        self.assertEqual((args.task_number, args.lab_id), (2, "navigation"))
        for argv in [["hint"], ["hint", "navigation"], ["hint", "navigation", "2"]]:
            with self.subTest(argv=argv):
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as raised:
                        main(argv)
                self.assertEqual(raised.exception.code, 2)
        for action in self.mocks.values():
            action.assert_not_called()

    def test_extra_arguments_are_rejected(self) -> None:
        self.start_state("navigation")
        for command in self.actions:
            with self.subTest(command=command):
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as raised:
                        main(self.base(command) + ["navigation", "users"])
                self.assertEqual(raised.exception.code, 2)
        for action in self.mocks.values():
            action.assert_not_called()

    def test_start_still_passes_id(self) -> None:
        with mock.patch("linux_practice_labs.cli.start_lab", return_value="started") as start:
            self.start_state("navigation")
            self.assertEqual(self.run_cli(["start", "users"]), (0, "started\n", ""))
            start.assert_called_once_with("users")


if __name__ == "__main__":
    unittest.main()
