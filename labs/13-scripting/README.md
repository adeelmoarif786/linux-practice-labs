# 13. Bash scripting

Lab id: `scripting`    Difficulty: intermediate

## What you'll learn

- Handle positional arguments, quoting, and exit codes in Bash scripts.
- Write conditionals with file test operators (`-d`, `-f`, `-e`).
- Loop safely over files with spaces in their names.
- Structure reusable logic with Bash functions.
- Use strict mode (`set -euo pipefail`) to catch errors early.
- Debug and repair a script that breaks on spaces and unset variables.

## Scenario

Your team needs five small, reliable Bash utilities under `scripts/`, plus a fix for an existing deployment copy script that breaks whenever paths contain spaces or optional environment variables are unset. Your scripts are graded by running them against hidden test inputs.

## Tasks

1. Write executable `scripts/greet.sh` handling 1 argument (printing a greeting) and exiting non-zero with usage on stderr when given 0 arguments.
2. Write executable `scripts/classify.sh` printing `DIR`, `FILE`, or `MISSING` (exit 1 for `MISSING`) for a given path.
3. Write executable `scripts/count-lines.sh` printing sorted `<filename>:<lines>` for every `.log` file directly in a directory.
4. Write executable `scripts/stats.sh` defining a `sum_numbers` function that sums all integer arguments.
5. Write executable `scripts/safe-filter.sh` using `set -euo pipefail` to filter a file with `grep -E` and fail cleanly on missing files.
6. Repair `scripts/broken-copy.sh` so it safely copies `.txt` files when directories and filenames contain spaces and `PREFIX` is unset.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start scripting
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

## Useful man pages

- `man bash` (SHELL GRAMMAR, CONDITIONAL EXPRESSIONS, SHELL BUILTIN COMMANDS)
- `man test`
- `man shellcheck`

## Lab data

- `data/README.txt`: short note copied into the workspace.
- `data/broken-copy.sh`: buggy copy script for the repair task.

## Other distributions

Bash scripting syntax, `set -euo pipefail`, quoting rules, and `shellcheck` behave identically on Ubuntu, Debian, RHEL, and Fedora. Note that `/bin/sh` is `dash` on Ubuntu/Debian and `bash` on RHEL/Fedora, so always use `#!/usr/bin/env bash` for Bash scripts.
