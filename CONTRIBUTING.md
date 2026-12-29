# Contributing

Thanks for helping students practise Linux administration.

## Before you change a lab

- Keep the tool local. Do not add a hosted service, telemetry, or secrets.
- Labs target Ubuntu Server. Add a short note when another distribution differs.
- Only create, change, or delete resources the lab tracks.
- Grade system state. Accept any valid method.

## Layout

- `linux_practice_labs/` holds the shared engine: the command line, lab state,
  safety checks, and the lab base class.
- `labs/NN-id/` holds one lab per folder: `README.md`, `lab.py`, `data/`,
  and `test_lab.py`. `labs/_template/` is the starting point for a new lab.
- `tests/` holds the shared test runner and the command-line tests.

## Adding or editing a lab

Read `docs/adding-a-lab.md`. Keep each lab's code in its own folder, and keep
the reference solution in that folder's `test_lab.py`. Do not change student
commands or existing lab ids.

## Tests

The full root suite needs a disposable Ubuntu VM:

```bash
sudo bash tests/run-root-tests.sh
```

Also run:

```bash
python3 -m compileall -q linux_practice_labs labs tests
shellcheck install.sh uninstall.sh get-labs.sh bin/lab tests/run-root-tests.sh
```

## Style

- Prefer the Python standard library.
- Use argument lists when running commands. Do not pass student text to a shell.
- Explain why a command needs root.

## Licence

By contributing, you agree that your work is released under the MIT licence.
