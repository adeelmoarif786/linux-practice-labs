# 09. Account lifecycle and default permissions

Lab id: `accounts`    Difficulty: beginner

## What you'll learn

- Set passwords and password aging policies with `passwd` and `chage`.
- Switch to another user's login environment with `su -`.
- Remove retired users, their home directories, and unused groups with `userdel -r` and `groupdel`.
- Control default file and directory permissions with `umask`.
- Audit directories for SUID binaries with `find`.
- Diagnose and repair an expired and locked user account.

## Scenario

You are taking over account lifecycle hygiene on a shared Linux server. A new operator account needs a password aging policy and a login-shell verification, a retired account and group must be removed, a shared umask profile is too restrictive, a directory needs an SUID audit, and an employee's account stopped working because it expired and locked.

## Tasks

1. Set a password and aging policy (min 7, max 90, warn 14 days) on the new lab account.
2. Switch to that account with a login shell (`su -`) and record its username and starting directory in `handoff/`.
3. Remove the retired user (including its home directory) and the retired group.
4. Update `profile/shared-umask.sh` to set `umask 0027`, and create the requested shared file (`0640`) and directory (`0750`).
5. Find all SUID regular files under `audit-bin/` and list their relative paths, sorted, in `answers/suid-files.txt`.
6. Repair the expired and locked lab account so its expiration is removed and its password is active.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start accounts
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

## Useful man pages

- `man passwd`
- `man chage`
- `man su`
- `man userdel`
- `man groupdel`
- `man umask`
- `man find`

## Lab data

- `data/README.txt`: short note copied into the workspace.
- `data/shared-umask.sh`: starting umask profile with overly restrictive permissions.

## Other distributions

Ubuntu and Debian store password hashes and aging fields in `/etc/shadow` and manage them with `passwd` and `chage`, matching RHEL and Fedora. Default interactive umask values are configured in `/etc/login.defs` and `/etc/profile` across mainstream distributions.
