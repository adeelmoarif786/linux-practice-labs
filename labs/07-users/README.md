# 07. Users and groups

Lab id: `users`    Difficulty: beginner

## What you'll learn

- Create groups with `groupadd` and accounts with `useradd`.
- Add a user to a supplementary group without changing the primary group.
- Lock an account instead of deleting it.
- Create a non-login service account without a home directory.
- Diagnose an account whose login shell prevents a normal login.

## Scenario

A new operator is joining the team, a background service needs a non-login account, a contractor has left, and a helper account cannot log in.

## Tasks

1. Create the operations group named in the task.
2. Create the operator account with a home directory, login shell `/bin/bash`, and the comment `Lab operator`.
3. Add the operator to the operations group, keeping the existing primary group.
4. Lock the departed contractor's account. Do not delete it.
5. Create the non-login service account named in the task with no home directory and login shell `/usr/sbin/nologin`.
6. Repair the helper account: set its login shell to `/bin/bash` and add it to the operations group.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start users
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

- `sudo lab start users` prepares the lab and prints the scenario and tasks.
- `sudo lab check` shows which tasks are done. It does not end the lab and does not show the answers.
- `sudo lab finish` grades each task, shows the result, and removes what the lab created.
- `sudo lab reset` starts the same lab again, and `sudo lab abandon` stops it and cleans up.

Grading checks the real system state and accepts any valid method.

## Users and names

Every account and group name in this lab starts with `lpl` followed by a four-character token that changes each run. For example, for token `k7pm`:

- `lplk7pmops`: operations group you create in task 1.
- `lplk7pmmira`: operator account you create in task 2.
- `lplk7pmsvc`: non-login service account you create in task 5.
- `lplk7pmold`: departed contractor account created by the lab for task 4.
- `lplk7pmnoah`: helper account created by the lab with a `nologin` shell for task 6.

All of these accounts and groups are removed when the lab finishes or is abandoned. The lab does not change your own user account.

## Useful man pages

- `man useradd`
- `man usermod`
- `man groupadd`
- `man passwd`
- `man getent`

## Lab data

- `data/README.txt`: short note copied into the lab workspace.

## Other distributions

Ubuntu includes `adduser` as a friendlier wrapper around `useradd`. The grading accepts accounts created with either tool. On RHEL-based systems, the default `useradd` flags are similar, though the default home directory layout and the `wheel` group differ from Ubuntu's `sudo` group.
