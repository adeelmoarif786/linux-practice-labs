# 05. Finding files, links, and archives

Lab id: `files`    Difficulty: beginner

## What you'll learn

- Find files by name and by size with `find`.
- Tell a hard link from a symbolic link, and create both with `ln`.
- Search file contents recursively with `grep`.
- Create a gzip-compressed archive with `tar`.
- Recognise and repair a broken symbolic link.

## Scenario

You are covering the fileserver for a small team. An export went missing, logs need sorting, and an application config is broken.

## Tasks

1. Find a finance export that was left somewhere under `inbox/` and copy it to `answers/ledger.csv`.
2. List every `.log` file under `varlog/` that is larger than the size given in the task, and save the sorted relative paths in `answers/large-logs.txt`.
3. Create a hard link and a symbolic link to `answers/ledger.csv`. The symbolic link must use a relative target.
4. Search every file under `logs/` for the error text given in the task, and save the matching lines in `answers/errors.txt`.
5. Create `answers/backup.tar.gz`, a gzip-compressed archive that contains the `project` directory and its files.
6. Repair `app/config.ini`, which is a broken symbolic link, so it is a regular file with the same contents as `app/config.ini.good`.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start files
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

- `sudo lab start files` prepares the lab and prints the scenario and tasks.
- `sudo lab check` shows which tasks are done. It does not end the lab and does not show the answers.
- `sudo lab finish` grades each task, shows the result, and removes what the lab created.
- `sudo lab reset` starts the same lab again, and `sudo lab abandon` stops it and cleans up.

Grading checks the real system state and accepts any valid method.

## Users and names

This lab does not create or change any user or group. You work as your own login account, whichever name you chose when you installed Ubuntu.

The ledger file name (`ledger-XXXX.csv`), the error text (`ERR-XXXX`), and the log size limit change every run. The exact values are printed in the task text when you start the lab. Copy them exactly.

## Useful man pages

- `man find`
- `man grep`
- `man ln`
- `man tar`
- `man cp`

## Lab data

- `data/inbox/`: the inbox tree, including the ledger template and its notes.
- `data/varlog/`: small log files and a non-log file used by the size search. The two large log files are generated for each run, because their size depends on the random size limit.
- `data/logs/`: application logs. Two of them contain the error text, which changes every run.
- `data/project/`: the sample project that task 5 archives.
- `data/app/config.ini.good`: the correct application settings.

Values that change every run, such as account names and tokens, are chosen when the lab starts and filled into these files.

## Other distributions

On Ubuntu, `find`, `grep`, `tar`, and `ln` behave as described here. Other distributions ship the same GNU tools, but BusyBox systems, such as Alpine Linux, have smaller versions of `find` and `grep` with fewer options.
