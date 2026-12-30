# 01. Shell navigation and help

Lab id: `navigation`    Difficulty: beginner

## What you'll learn

- Move around directories with `cd` and check your location with `pwd`.
- Tell absolute paths from relative paths and spot hidden dotfiles with `ls -la`.
- Identify real file types with `file` instead of trusting filename extensions.
- Check kernel and distribution details with `uname` and `/etc/os-release`.
- Recognize the standard Linux filesystem layout (`/etc`, `/var`, `/proc`, `/tmp`).
- Look up commands and manual sections with `man`, `apropos`, and `--help`.

## Scenario

You just logged into an unfamiliar Ubuntu server. Before changing anything, orient yourself: find a hidden marker, inspect mystery file types, check system details, map standard directories, look up documentation, and trace a broken relative path.

## Tasks

1. Find the hidden `.flag-` file under `site/` and write its absolute path to `answers/hidden-path.txt`.
2. Inspect the files in `mystery/` with `file` and write the filename of the gzip-compressed file to `answers/gzip-file.txt`.
3. Write the kernel release and OS ID from `/etc/os-release` to `answers/system.txt`.
4. Read `layout-quiz.txt` and write the matching top-level directory paths in order to `answers/layout.txt`.
5. Use `man` and `--help` to answer two documentation questions in `answers/docs.txt`.
6. Follow the stale relative path in `deploy/note.txt` to locate the real release directory and write the token from its hidden `.target` file to `answers/recovered-token.txt`.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start navigation
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

## Useful man pages

- `man man`
- `man ls`
- `man file`
- `man uname`
- `man hier`

## Lab data

- `data/README.txt`: short note copied into the workspace.

## Other distributions

`pwd`, `cd`, `ls`, `file`, `uname`, `man`, and `/etc/os-release` work the same way across Ubuntu, Debian, RHEL, Rocky, AlmaLinux, Fedora, and SUSE. Minimal container images may omit man pages or the `file` utility until installed.
