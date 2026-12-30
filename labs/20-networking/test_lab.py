from __future__ import annotations
import unittest

from pathlib import Path

from tests.support import current
from linux_practice_labs.util import run


def solve(partial: bool = False) -> None:
    cur = current()
    variables = cur["variables"]
    nsa = variables["nsa"]
    nsb = variables["nsb"]
    prefix = variables["prefix"]
    run(["ip", "netns", "exec", nsa, "ip", "addr", "add", f"{variables['ipa']}/{prefix}", "dev", variables["ifa"]])
    run(["ip", "netns", "exec", nsb, "ip", "addr", "add", f"{variables['ipb']}/{prefix}", "dev", variables["ifb"]])
    for ns, iface in ((nsa, variables["ifa"]), (nsb, variables["ifb"]), (nsa, "lo"), (nsb, "lo")):
        run(["ip", "netns", "exec", ns, "ip", "link", "set", iface, "up"])
    if partial:
        return
    run(["ip", "netns", "exec", nsb, "ip", "addr", "add", f"{variables['extra_ip']}/32", "dev", "lo"])
    run(["ip", "netns", "exec", nsa, "ip", "route", "add", variables["extra_net"], "via", variables["ipb"]])
    answers = Path(cur["workdir"]) / "answers"
    answers.mkdir(exist_ok=True)
    (answers / "port.txt").write_text(f"{variables['port']}\n", encoding="utf-8")
    hosts = Path("/etc/netns") / nsa / "hosts"
    hosts.write_text(
        f"127.0.0.1 localhost\n{variables['ipb']} {variables['hostname']}\n",
        encoding="utf-8",
    )


class LabFolderTests(unittest.TestCase):
    """Checks that this lab folder is complete and loads on its own."""

    folder = Path(__file__).resolve().parent

    def test_folder_has_readme_lab_and_tests(self) -> None:
        for name in ("README.md", "lab.py", "test_lab.py"):
            self.assertTrue((self.folder / name).is_file(), f"{self.folder.name} is missing {name}")

    def test_lab_loads_with_scenario_and_variables(self) -> None:
        from linux_practice_labs.labs import load_lab

        lab = load_lab(self.folder)
        self.assertTrue(lab.id)
        self.assertTrue(lab.scenario, "the lab should describe its scenario")
        variables = lab.make_variables(__import__("random").Random(1))
        self.assertIsInstance(variables, dict)
        self.assertTrue(variables, "make_variables should return the values for this run")

    def test_readme_has_no_reference_solution(self) -> None:
        readme = (self.folder / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("def solve", readme)
