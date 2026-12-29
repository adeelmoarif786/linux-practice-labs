# Adding a lab

Each lab lives in its own folder under `labs/`. The folder name starts with a
two-digit number that sets the order in `lab list`, followed by the lab id:

```text
labs/
  01-files/
  02-users/
  ...
  07-example/
```

The labs are discovered from these folders, so adding a folder adds a lab. You
do not need to register it anywhere else. Folders whose names start with `_`
or `.` are skipped, which is why `labs/_template` is not a lab.

## Folder structure

```text
labs/07-example/
  README.md     what the student learns, the scenario, the tasks, the commands,
                useful man pages, and notes for other distributions. No answers.
  lab.py        setup, grading, hints, and cleanup for this lab only.
  data/         static seed files the lab copies into its workspace.
  test_lab.py   the reference solution and tests for this lab.
```

## Steps

1. Copy the template:

   ```bash
   cp -a labs/_template labs/07-example
   ```

2. Edit `lab.py`. Change the class name, and set `id`, `title`, `topic`,
   `difficulty`, `summary`, `skills`, `scenario`, `distro_notes`, and
   `root_reason`. The `id` is what students type, for example
   `sudo lab start example`. It must be unique.

3. Put the static files the lab sets up in `data/`. Read them with
   `self.data_dir` and `self.data_text()`:

   ```python
   shutil.copyfile(self.data_dir / "README.txt", ctx.workdir / "README.txt")
   text = self.data_text("message.txt", token=ctx.var("token"))
   ```

   `self.data_text(name, key=value)` reads `data/name` and replaces each
   `{{key}}` placeholder. Choose values that should change every run in
   `make_variables()`, and fill them in through placeholders. If the lab has
   no static data, leave out `data/` and say so in its README.

4. Write the tasks, hints, and grading in `lab.py`.

5. Write `test_lab.py`. It must define `solve(partial=False)`, which
   completes the tasks the way a correct student would. With `partial=True`
   it completes only some tasks. The root test suite uses it to start the lab,
   confirm an untouched run fails, apply a partial solution, apply a full
   solution, and confirm cleanup. Keep the `LabFolderTests` class, which
   checks that the folder is complete.

6. Write `README.md` for students. Do not include answers.

7. Add the lab to the table in the main [README.md](../README.md).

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

Inside a disposable Ubuntu VM:

```bash
sudo bash tests/run-root-tests.sh
```

The suite runs the folder tests in every `labs/*/test_lab.py`, then the
lifecycle tests for every discovered lab.
