# 03. Viewing and editing files

Lab id: `viewing`    Difficulty: beginner

## What you'll learn

- View the beginning and end of files with `head` and `tail`.
- Combine files in order with `cat`.
- Count lines and words with `wc`.
- Page through and search long files with `less`.
- Follow an actively growing log with `tail -f`.
- Edit configuration files in place with `nano` (or `vim`).

## Scenario

A service is writing a live event stream, an event log needs inspection at both ends, a long manual hides an access key, and a broken configuration file needs editing in place.

## Tasks

1. Save the first 3 lines of `logs/events.log` to `answers/top.txt` and the last 4 lines to `answers/bottom.txt`.
2. Concatenate `parts/header.txt`, `parts/body-<token>.txt`, and `parts/footer.txt` into `answers/combined.txt`.
3. Write the line count of `logs/events.log` and word count of `parts/body-<token>.txt` to `answers/counts.txt`.
4. Search `docs/manual.txt` with `less` for `ACCESS_KEY=` and write the key value to `answers/key.txt`.
5. Follow `logs/live.log` with `tail -f` to catch `LIVE_CODE=` and write the code to `answers/live-code.txt`.
6. Edit `config/app.conf` in place with `nano` (or `vim`) to fix `mode`, `port`, and `bind`.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start viewing
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

## Useful man pages

- `man cat`
- `man less`
- `man head`
- `man tail`
- `man wc`
- `man nano`
- `man vim`

## Lab data

- `data/README.txt`: short note copied into the workspace.
- `data/app.conf`: broken configuration template edited in task 6.

## Other distributions

`cat`, `less`, `head`, `tail`, and `wc` are standard across Linux distributions. Ubuntu Server installs `nano` by default; minimal RHEL or container images may ship only `vi` until `nano` or `vim` is installed.
