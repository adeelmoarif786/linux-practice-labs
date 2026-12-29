# Adding a lab

A lab is a Python class in `linux_practice_labs/labs/`. The CLI loads every lab
listed in `linux_practice_labs/labs/__init__.py`.

## Template

Copy `linux_practice_labs/labs/files.py` or start from this outline:

```python
from linux_practice_labs.labs.base import Lab, LabContext, Task, Grade, token

class ExampleLab(Lab):
    id = "example"
    title = "Example lab"
    topic = "example"
    difficulty = "beginner"
    summary = "One sentence about the work."
    skills = ["example"]
    distro_notes = "Say where other distributions differ."
    root_reason = "Explain why root is required."

    def make_variables(self, rng):
        mark = token(rng)
        return {"token": mark}

    def setup(self, ctx: LabContext) -> None:
        # Create only new resources. If a name already exists, raise an error.
        ctx.track("path", path=str(ctx.workdir))

    def tasks(self, ctx: LabContext) -> list[Task]:
        return [
            Task(
                1,
                "Short title",
                "What the student must accomplish.",
                ["example"],
                "What to practise if this task fails.",
                ["General hint", "More specific hint", "Most specific hint"],
            )
        ]

    def grade_task(self, ctx: LabContext, number: int) -> Grade:
        # Inspect the real system. Do not read shell history.
        # Do not execute files the student wrote.
        return Grade(False, "Say what is still wrong, without giving the command.")
```

Then register the class in `linux_practice_labs/labs/__init__.py`.

## Rules for a safe lab

- Track every user, group, path, mount, loop device, volume group, namespace,
  process, and sudoers file the lab creates.
- Fail if a needed name already exists. Do not modify the existing object.
- Grade the result, not the command the student typed.
- Include at least one break-and-fix task.
- Vary at least one name or value each run.
- Keep sudoers changes inside `/etc/sudoers.d/lpl-*`, and never install a file
  that `visudo -cf` rejects.
- Keep storage work on loop devices backed by lab files.
- Keep network changes inside lab network namespaces.

## Check the new lab

```bash
sudo python3 -m unittest tests.test_labs
```

Add a reference solution in `tests/solutions.py` so the lifecycle test can
start the lab, confirm an untouched run fails, apply a partial solution, apply
a full solution, and confirm cleanup.
