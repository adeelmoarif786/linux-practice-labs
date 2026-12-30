# 11. Processes and signals

Lab id: `processes`    Difficulty: intermediate

## What you'll learn

- Find running processes with `ps` and `pgrep`.
- Inspect live process metadata in `/proc/<pid>`.
- Change scheduling priority with `nice` and `renice`.
- Stop processes gracefully with `SIGTERM` versus force-killing with `SIGKILL`.
- Start background jobs with `&` and custom niceness.
- Reload a daemon's configuration without restarting it using `SIGHUP`.

## Scenario

Several background services are running on your server. You need to locate a worker process, inspect its `/proc` entries, lower a batch job's priority, shut down a service gracefully, launch a low-priority background job, terminate a runaway process that ignores `SIGTERM`, and reload a daemon after fixing its config file.

## Tasks

1. Find the PID of the running `lpl-worker` process and write it to `answers/worker.pid`.
2. Read the worker's parent PID and current working directory from `/proc/<pid>` and write them to `answers/proc-info.txt`.
3. Lower the priority of the running `lpl-batch` process to niceness `10` using `renice`.
4. Stop the `lpl-graceful` process cleanly with `SIGTERM` so it writes its shutdown marker.
5. Start `bin/bg-job.sh` in the background with niceness `5` using `nice`.
6. Force-kill the runaway `lpl-runaway` process (which ignores `SIGTERM`), fix `etc/daemon.conf` to `MODE=active`, and send `SIGHUP` to `lpl-daemon` without restarting it.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start processes
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

## Useful man pages

- `man ps`
- `man pgrep`
- `man kill`
- `man 7 signal`
- `man nice`
- `man renice`
- `man 5 proc`

## Lab data

- `data/README.txt`: short note copied into the workspace.
- `data/daemon.conf`: initial broken configuration for the lab daemon.

## Other distributions

Process inspection (`ps`, `pgrep`, `/proc`), signals (`kill`), and scheduling priorities (`nice`, `renice`) work identically across Ubuntu, Debian, RHEL, and Fedora.
