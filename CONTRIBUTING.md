# Contributing

Thanks for helping students practise Linux administration.

## Before you change a lab

- Keep the tool local. Do not add a hosted service, telemetry, or secrets.
- Labs target Ubuntu Server. Add a short note when another distribution differs.
- Only create, change, or delete resources the lab tracks.
- Grade system state. Accept any valid method.

## Adding or editing a lab

Read `docs/adding-a-lab.md`. Keep the lab module small enough to read in one
sitting. Add or update the reference solution used by the tests.

## Tests

The full root suite needs a disposable Ubuntu VM:

```bash
sudo bash tests/run-root-tests.sh
```

Also run:

```bash
python3 -m compileall -q linux_practice_labs tests
shellcheck install.sh uninstall.sh bin/lab
```

## Style

- Prefer the Python standard library.
- Use argument lists when running commands. Do not pass student text to a shell.
- Explain why a command needs root.

## Licence

By contributing, you agree that your work is released under the MIT licence.
