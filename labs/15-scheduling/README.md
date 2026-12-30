# 15. Scheduling jobs with cron, at, and systemd timers

Lab id: `scheduling`    Difficulty: intermediate

## What you'll learn

- Install a per-user crontab with `crontab -u`.
- Create a system cron drop-in under `/etc/cron.d/` with safe ownership and permissions.
- Schedule a one-time job with `at` (and inspect the queue with `atq` / `at -c`).
- Create, enable, and inspect a `systemd` timer and its companion `.service` unit.
- Trigger a timer's companion service immediately without waiting for the next schedule tick.
- Diagnose and repair a broken cron job failing due to permissions and minimal `PATH`.

## Scenario

Your server runs recurring maintenance jobs using both cron and systemd timers. You need to configure a user crontab, a system cron drop-in, a one-time `at` job, and an hourly systemd timer (plus run its service immediately), then repair a broken cron job that never executes.

## Tasks

1. Install a crontab for the lab user running `bin/heartbeat.sh` every 15 minutes (`*/15 * * * *`).
2. Create `/etc/cron.d/lpl-backup-<token>` (root-owned, mode `0644`) running `bin/snapshot.sh` as the lab user daily at `02:30`.
3. Schedule a one-time `at` job (e.g. `at now + 1 hour`) writing the requested marker to `state/at-job.txt` (falls back to a one-time systemd timer if `at` is unavailable).
4. Create, enable, and start `lpl-report-<token>.timer` (hourly, persistent) and its companion `lpl-report-<token>.service`.
5. Run `lpl-report-<token>.service` immediately so it writes its report output without waiting for the timer.
6. Repair `/etc/cron.d/lpl-broken-<token>` (bad permissions, non-executable script, and missing `PATH` for `custom-bin/`).

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start scheduling
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

## Useful man pages

- `man crontab`
- `man 5 crontab`
- `man at`
- `man systemd.timer`
- `man systemctl`

## Lab data

- `data/README.txt`: short note copied into the workspace.

## Other distributions

User crontabs (`crontab`), `/etc/cron.d/`, `at`, and `systemd` timers behave consistently across Ubuntu, Debian, RHEL, and Fedora. Note that Ubuntu/Debian run the `cron` service (package `cron`), while RHEL/Fedora run `crond` (package `cronie`).
