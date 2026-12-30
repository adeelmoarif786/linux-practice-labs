from __future__ import annotations
import unittest

from pathlib import Path

from tests.support import current
from linux_practice_labs.util import run


def solve(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    variables = cur["variables"]
    image = variables["image"]
    vg = variables["vg"]
    attached = run(["losetup", "--find", "--show", "-P", image])
    device = attached.stdout.strip()
    run(["parted", "-s", device, "mklabel", "gpt", "mkpart", "primary", "1MiB", "100%"])
    run(["partprobe", device], check=False)
    partition = f"{device}p1"
    for _ in range(20):
        if Path(partition).exists():
            break
        run(["sleep", "0.2"])
    if partial:
        return
    run(["pvcreate", "-ff", "-y", partition])
    run(["vgcreate", vg, partition])
    run(["lvcreate", "-y", "-n", "data", "-L", f"{variables['initial_lv_mib']}M", vg])
    run(["mkfs.ext4", "-q", f"/dev/{vg}/data"])
    run(["mount", f"/dev/{vg}/data", str(work / "mnt" / "data")])
    run(["lvextend", "-L", f"{variables['grown_lv_mib']}M", f"/dev/{vg}/data"])
    run(["resize2fs", f"/dev/{vg}/data"])
    run(["lvcreate", "-y", "-n", "rescue", "-L", "24M", vg])
    run(["mkfs.ext4", "-q", f"/dev/{vg}/rescue"])
    run(["mount", f"/dev/{vg}/rescue", str(work / "mnt" / "rescue")])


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
