# 14. systemd services and journald

Lab id: `systemd`    Difficulty: intermediate

## What you'll learn

- Write a custom systemd `.service` unit file, reload systemd, and start the service.
- Enable a service at boot with `[Install]` and `systemctl enable`.
- Override service settings cleanly using drop-in files (`systemctl edit` / `.service.d/*.conf`).
- Query unit logs by service, priority, and time range with `journalctl -u`, `-p`, and `--since`.
- Stop and disable an unwanted service with `systemctl disable --now`.
- Diagnose and repair a failing systemd service through the journal.

## Safety

This lab creates only `lpl-`-prefixed units under `/etc/systemd/system`. Cleanup stops, disables, resets, and removes every lab unit and drop-in directory, then runs `systemctl daemon-reload`.

## Scenario

You are managing application services on an Ubuntu server. You need to deploy a new worker service, enable it at boot, add a restart policy via a drop-in override, pull an error code from a service's journal logs, disable a noisy service, and diagnose and repair a service that fails to start.

## Tasks

1. Create and start `lpl-worker-<token>.service` running `bin/worker.sh`.
2. Add an `[Install]` section (`WantedBy=multi-user.target`) and enable `lpl-worker-<token>.service`.
3. Add a drop-in override under `/etc/systemd/system/lpl-worker-<token>.service.d/` setting `Restart=on-failure`, `RestartSec=2`, and `Environment=LAB_TAG=<token>`, then reload and restart.
4. Use `journalctl -u` and `-p err` to find the error code logged by `lpl-logger-<token>.service` and write it to `answers/journal-err.txt`.
5. Stop and disable `lpl-noisy-<token>.service`.
6. Diagnose `lpl-broken-<token>.service` with `journalctl`, fix its `ExecStart=` path, reload systemd, and start it cleanly.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start systemd
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

## Useful man pages

- `man systemctl`
- `man systemd.unit`
- `man systemd.service`
- `man journalctl`

## Lab data

- `data/README.txt`: short note copied into the workspace.

## Other distributions

`systemd`, unit files under `/etc/systemd/system`, drop-in overrides (`.d/*.conf`), `systemctl`, and `journalctl` work identically on Ubuntu, Debian, RHEL, and Fedora.
