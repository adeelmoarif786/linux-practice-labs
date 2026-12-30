from __future__ import annotations

import time
import unittest
from pathlib import Path

from tests.support import current


def solve(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    v = cur["variables"]
    mark = v["token"]
    answers = work / "answers"

    events = (work / "logs" / "events.log").read_text(encoding="utf-8").splitlines()
    (answers / "top.txt").write_text("\n".join(events[:3]) + "\n", encoding="utf-8")
    (answers / "bottom.txt").write_text("\n".join(events[-4:]) + "\n", encoding="utf-8")
    if partial:
        return

    combined = (
        (work / "parts" / "header.txt").read_text(encoding="utf-8")
        + (work / "parts" / f"body-{mark}.txt").read_text(encoding="utf-8")
        + (work / "parts" / "footer.txt").read_text(encoding="utf-8")
    )
    (answers / "combined.txt").write_text(combined, encoding="utf-8")

    (answers / "counts.txt").write_text(f"{len(events)}\n{v['body_words']}\n", encoding="utf-8")

    for line in (work / "docs" / "manual.txt").read_text(encoding="utf-8").splitlines():
        if "ACCESS_KEY=" in line:
            key = line.split("ACCESS_KEY=", 1)[1].strip()
            (answers / "key.txt").write_text(key + "\n", encoding="utf-8")
            break

    # Wait briefly for the live writer to emit LIVE_CODE
    live_code = ""
    for _ in range(30):
        text = (work / "logs" / "live.log").read_text(encoding="utf-8")
        for line in text.splitlines():
            if "LIVE_CODE=" in line:
                live_code = line.split("LIVE_CODE=", 1)[1].strip()
                break
        if live_code:
            break
        time.sleep(0.1)
    (answers / "live-code.txt").write_text(live_code + "\n", encoding="utf-8")

    conf_path = work / "config" / "app.conf"
    conf = conf_path.read_text(encoding="utf-8")
    conf = conf.replace("mode=debug", "mode=production")
    conf = conf.replace("port=0", f"port={v['target_port']}")
    conf = conf.replace("bind=0.0.0.0", "bind=127.0.0.1")
    conf_path.write_text(conf, encoding="utf-8")


class LabFolderTests(unittest.TestCase):
    folder = Path(__file__).resolve().parent

    def test_folder_has_readme_lab_and_tests(self) -> None:
        for name in ("README.md", "lab.py", "test_lab.py"):
            self.assertTrue((self.folder / name).is_file(), f"{self.folder.name} is missing {name}")

    def test_lab_loads_with_scenario_and_variables(self) -> None:
        from linux_practice_labs.labs import load_lab

        lab = load_lab(self.folder)
        self.assertTrue(lab.id)
        self.assertTrue(lab.scenario)
        variables = lab.make_variables(__import__("random").Random(1))
        self.assertIsInstance(variables, dict)
        self.assertTrue(variables)

    def test_readme_has_no_reference_solution(self) -> None:
        readme = (self.folder / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("def solve", readme)
