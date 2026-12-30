"""Solver and folder tests for the scripting lab."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from tests.support import current


def _write_script(path: Path, body: str) -> None:
    path.write_text(body, encoding="utf-8")
    os.chmod(path, 0o755)


def solve(partial: bool = False) -> None:
    cur = current()
    work = Path(cur["workdir"])
    v = cur["variables"]
    scripts = work / "scripts"

    # Task 1: greet.sh
    _write_script(
        scripts / "greet.sh",
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'if [[ $# -lt 1 ]]; then echo "Usage: $0 <name>" >&2; exit 1; fi\n'
        f'printf "Hello, %s ({v["greet_tag"]})\n" "$1"\n',
    )

    # Task 2: classify.sh
    _write_script(
        scripts / "classify.sh",
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'if [[ -d "$1" ]]; then echo DIR\n'
        'elif [[ -f "$1" ]]; then echo FILE\n'
        "else echo MISSING; exit 1; fi\n",
    )

    if partial:
        return

    # Task 3: count-lines.sh
    _write_script(
        scripts / "count-lines.sh",
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "shopt -s nullglob\n"
        'dir="$1"\n'
        'for f in "$dir"/*.log; do\n'
        '  name=$(basename "$f")\n'
        '  lines=$(wc -l < "$f" | tr -d " ")\n'
        '  printf "%s:%s\n" "$name" "$lines"\n'
        "done | LC_ALL=C sort\n",
    )

    # Task 4: stats.sh
    _write_script(
        scripts / "stats.sh",
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "sum_numbers() {\n"
        "  local total=0 n\n"
        '  for n in "$@"; do total=$((total + n)); done\n'
        '  echo "$total"\n'
        "}\n"
        'sum_numbers "$@"\n',
    )

    # Task 5: safe-filter.sh
    _write_script(
        scripts / "safe-filter.sh",
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        '[[ -f "$1" ]] || { echo "missing file" >&2; exit 1; }\n'
        'grep -E -- "$2" "$1"\n',
    )

    # Task 6: broken-copy.sh
    _write_script(
        scripts / "broken-copy.sh",
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "shopt -s nullglob\n"
        'src="$1"\n'
        'dst="$2"\n'
        'tag="${PREFIX:-}"\n'
        'mkdir -p "$dst"\n'
        "count=0\n"
        'for f in "$src"/*.txt; do\n'
        '  cp -- "$f" "$dst/"\n'
        "  count=$((count + 1))\n"
        "done\n"
        'echo "$count"\n',
    )


class LabFolderTests(unittest.TestCase):
    folder = Path(__file__).resolve().parent

    def test_folder_has_readme_lab_and_tests(self) -> None:
        for name in ("README.md", "lab.py", "test_lab.py"):
            self.assertTrue((self.folder / name).is_file(), f"{self.folder.name} is missing {name}")

    def test_lab_loads_with_scenario_and_variables(self) -> None:
        from linux_practice_labs.labs import load_lab

        lab = load_lab(self.folder)
        self.assertEqual(lab.id, "scripting")
        self.assertTrue(lab.scenario)
        variables = lab.make_variables(__import__("random").Random(1))
        self.assertIsInstance(variables, dict)
        self.assertTrue(variables)

    def test_readme_has_no_reference_solution(self) -> None:
        readme = (self.folder / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("def solve", readme)


if __name__ == "__main__":
    unittest.main()
