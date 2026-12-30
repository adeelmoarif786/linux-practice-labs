# 02. Creating and managing files

Lab id: `filemgmt`    Difficulty: beginner

## What you'll learn

- Create nested directories with `mkdir -p` and empty files with `touch`.
- Copy whole directory trees with `cp -r`.
- Move and rename files with `mv` and basic shell globs (`*`, `?`).
- Remove files safely with `rm` and empty directories with `rmdir`.
- Handle filenames containing spaces or starting with a dash (`-`).

## Scenario

A project release directory needs to be assembled from templates and staging files. Old temporary files and an empty folder must be removed, and two tricky filenames (one with spaces, one starting with a dash) are holding up cleanup.

## Tasks

1. Create the nested `bin`, `config`, and `logs` directories under `release/<ver>/` and an empty `.keep` file.
2. Copy the template directory tree into `release/<ver>/`, leaving the original intact.
3. Move only single-digit `app-?.conf` files from `staging/` into `config/`, and rename the draft file to `README.txt`.
4. Delete all `*.tmp` files in `cleanup/` (keeping the `keep-` file) and remove the empty obsolete directory.
5. Move and rename the filename containing spaces in `tricky/` to `release/<ver>/quarterly-report.txt`.
6. Remove the dash-prefixed file in `tricky/` while keeping the good log file intact.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start filemgmt
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

## Useful man pages

- `man mkdir`
- `man touch`
- `man cp`
- `man mv`
- `man rm`
- `man rmdir`

## Lab data

- `data/README.txt`: short note copied into the workspace.

## Other distributions

`mkdir`, `touch`, `cp`, `mv`, `rm`, `rmdir`, and shell globbing behave identically across Ubuntu, Debian, RHEL, Fedora, and SUSE because they come from GNU coreutils and bash. On BusyBox systems, some long flags such as `--parents` are omitted.
