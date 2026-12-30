# 06. Environment and shell configuration

Lab id: `environment`    Difficulty: beginner

## What you'll learn

- Tell local shell variables from exported environment variables (`export`, `printenv`).
- Extend `PATH` safely in `~/.profile` without breaking system commands.
- Define persistent shell aliases in `~/.bashrc`.
- Inspect how bash resolves commands with `which` and `type`.
- Diagnose and repair an overwritten `PATH` in `.bashrc`.

## Safety

All startup-file tasks in this lab use an isolated home directory inside the lab workspace (`<workspace>/home/.bashrc` and `<workspace>/home/.profile`). Your real `~/.bashrc` and `~/.profile` are never modified.

## Scenario

You need to configure a developer's shell environment with an exported variable, a custom `bin` directory on `PATH`, and a shortcut alias. A broken line at the bottom of the lab `.bashrc` overwrote `PATH` so standard commands fail.

## Tasks

1. Export `APP_ENV` in `home/.bashrc` so interactive shells pass it to child processes.
2. Add `home/bin` to `PATH` in `home/.profile` so login shells find the lab helper script.
3. Define an alias `llab` running `ls -la` in `home/.bashrc`.
4. Record the full path of `ls` and the command type of `cd` (`builtin`) in `answers/commands.txt`.
5. Run `bin/check-env.sh` with `LAB_CODE` exported and save its output to `answers/exported.txt`.
6. Repair the broken `PATH` line in `home/.bashrc` so standard commands work again.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start environment
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

## Useful man pages

- `man bash` (INVOCATION, PARAMETERS, ALIASES)
- `man env`
- `man printenv`
- `man which`

## Lab data

- `data/README.txt`: short note copied into the workspace.
- `data/bashrc`: isolated `.bashrc` template with a broken `PATH` line.
- `data/profile`: isolated `.profile` template.

## Other distributions

Ubuntu and Debian default login shells read `~/.profile`, which sources `~/.bashrc` when running bash. RHEL and Fedora typically ship `~/.bash_profile` instead of `~/.profile`, though bash reads `~/.profile` whenever `~/.bash_profile` is absent.
