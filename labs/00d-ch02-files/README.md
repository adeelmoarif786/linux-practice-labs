# 00d. Chapter 2 Guided Exercise: Managing Files Using Command-line Tools

Lab id: `ch02-files`    Type: guided    Difficulty: beginner

## What you'll learn

- Create directories with `mkdir -p` and empty files with `touch`.
- Copy a file with `cp` and a directory with `cp -r`.
- Move files that match a `?` glob, and rename a file, with `mv`.
- Delete a file with `rm` and an empty directory with `rmdir`.

## Scenario

Follow the Chapter 2 guided exercise "Managing Files Using Command-line Tools" in the study notes. `sudo lab start ch02-files` prepares the workspace and a shortcut at `~/ch02-files`. `sudo lab finish` checks each step and removes the workspace.

## Tasks

1. Create `practice/docs` and `practice/notes`, and the empty file `practice/docs/.keep`.
2. Copy `source/welcome.txt` to `practice/docs/welcome.txt`, and copy `templates/kit` to `practice/kit`.
3. Move `note-1.txt` and `note-2.txt` from `staging` to `practice/notes`, leaving `note-10.txt`. Rename `practice/docs/welcome.txt` to `practice/docs/hello.txt`.
4. Delete `trash/old.tmp`, keep `trash/keep.txt`, and remove the empty directory `trash/obsolete`.

## Commands

```bash
sudo lab start ch02-files
sudo lab check
sudo lab finish
```

## Useful man pages

- `man mkdir`
- `man cp`
- `man mv`
- `man rm`

## Lab data

- `data/README.txt`: short note copied into the workspace.

## Other distributions

These commands behave the same on Ubuntu, Debian, RHEL, Rocky, AlmaLinux, Fedora, SUSE, and Arch.
