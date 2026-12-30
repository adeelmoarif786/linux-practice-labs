# 04. Redirection, pipes, and text processing

Lab id: `textproc`    Difficulty: beginner

## What you'll learn

- Redirect standard output (`>`, `>>`), standard error (`2>`), and standard input (`<`).
- Chain commands with pipes (`|`) and split streams with `tee`.
- Filter lines using extended regular expressions with `grep -E`.
- Sort, deduplicate, extract columns, and transform text with `sort`, `uniq`, `cut`, and `tr`.
- Select fields with `awk` and edit files in place with `sed`.

## Scenario

A noisy collector script mixes status messages with errors, CSV exports and web logs need filtering and aggregation, and a service configuration file contains stale internal hostnames and a commented-out timeout.

## Tasks

1. Run `bin/collector.sh` and save its stdout to `answers/out.txt` and its stderr to `answers/err.txt`.
2. Combine `data/batch1.txt` and `data/batch2.txt` into `answers/all-items.txt`, and write the sorted unique list to `answers/unique-items.txt`.
3. Filter `logs/auth.log` with regex `grep -E` for matching `WARN`/`ERR` lines and save them to `answers/alerts.txt`.
4. Extract the department column from `data/users.csv`, convert to uppercase, sort uniquely, and save to `answers/departments.txt`.
5. Use `awk` on `logs/requests.log` to extract `<endpoint> <ms>` for status `500`, sorted, into `answers/slow-500.txt`.
6. Use `sed` to replace every stale internal hostname and uncomment `timeout=30` in `config/service.conf`.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start textproc
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

## Useful man pages

- `man bash` (REDIRECTION and Pipelines)
- `man grep`
- `man sort`
- `man uniq`
- `man cut`
- `man tr`
- `man sed`
- `man awk`

## Lab data

- `data/README.txt`: short note copied into the workspace.
- `data/service.conf`: configuration template repaired in task 6.

## Other distributions

Ubuntu, Debian, RHEL, and Fedora ship GNU `grep`, `sed`, `sort`, `uniq`, `cut`, and `tr`. Ubuntu installs `mawk` by default rather than `gawk`, though standard `awk` field and pattern syntax used here works identically in both.
