# 00e. Chapter 2 Guided Exercise: Making Links Between Files

Lab id: `ch02-links`    Type: guided    Difficulty: beginner

## What you'll learn

- Create a hard link with `ln` and compare inode numbers with `ls -li`.
- Create a symbolic link with a relative target using `ln -s`, and read it with `readlink`.
- Replace a broken symbolic link with a regular file.

## Scenario

Follow the Chapter 2 guided exercise "Making Links Between Files" in the study notes. `sudo lab start ch02-links` prepares the workspace and a shortcut at `~/ch02-links`. `sudo lab finish` checks each step and removes the workspace.

## Tasks

1. Create a hard link `links/report-hard.txt` to `originals/report.txt`.
2. Create a symbolic link `links/report-soft.txt` whose target is `../originals/report.txt`.
3. Replace the broken symbolic link `app/settings.ini` with a regular file matching `app/settings.ini.good`.

## Commands

```bash
sudo lab start ch02-links
sudo lab check
sudo lab finish
```

## Useful man pages

- `man ln`
- `man readlink`
- `man ls`

## Lab data

- `data/README.txt`: short note copied into the workspace.

## Other distributions

`ln`, `ls -li`, and `readlink` behave the same on Ubuntu, Debian, RHEL, Rocky, AlmaLinux, Fedora, SUSE, and Arch.
