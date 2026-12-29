"""CLI and safety tests that do not need a full lab run."""

from __future__ import annotations

import os
import unittest
from unittest import mock

from linux_practice_labs.cli import main
from linux_practice_labs.safety import SafetyError, require_virtual_machine


class CliTests(unittest.TestCase):
    def test_help(self) -> None:
        self.assertEqual(main([]), 0)

    def test_list_runs(self) -> None:
        self.assertEqual(main(["list"]), 0)

    def test_non_vm_is_refused_by_default(self) -> None:
        with mock.patch("linux_practice_labs.safety.detect_virtualization", return_value="none"):
            with self.assertRaises(SafetyError):
                require_virtual_machine(False)
            self.assertEqual(require_virtual_machine(True), "none")


if __name__ == "__main__":
    unittest.main()
