# 00a. Chapter 1 Guided Exercise: Getting Help on Ubuntu

Lab id: `ch01-help`    Type: guided    Difficulty: beginner

## What you'll learn

- Read short option summaries with `--help`.
- Open manual pages and tell manual sections apart (`man 1`, `man 5`, `man 8`).
- Search manual page descriptions with `apropos` and `man -k`.
- Find local package documentation in `/usr/share/doc`.

## Scenario

Follow the step-by-step Chapter 1 Guided Exercise in the study notes. This guided exercise prepares a workspace (also linked at `~/ch01-help`) and verifies each step when you run `sudo lab finish`.

## Tasks

1. Use `date --help` and save the current 4-digit UTC year to `answers/utc-year.txt`.
2. Use `man` to confirm the manual section for the `/etc/passwd` file format and write it to `answers/section.txt`.
3. Run `apropos passwd` (or `man -k passwd`) and save its output to `answers/apropos-passwd.txt`.
4. List `/usr/share/doc/bash` and save the output to `answers/bash-doc.txt`.

## Commands

```bash
sudo lab start ch01-help
sudo lab check
sudo lab finish
```

## Useful man pages

- `man man`
- `man apropos`
- `man date`
- `man 5 passwd`

## Lab data

- `data/README.txt`: short note copied into the workspace.

## Other distributions

`--help`, `man`, `apropos`, and `/usr/share/doc` work the same across Ubuntu, Debian, RHEL, Rocky, AlmaLinux, Fedora, SUSE, and Arch. Minimal container images may omit man pages until installed.
