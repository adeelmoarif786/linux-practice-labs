# 02. Users and groups

Lab id: `users`    Difficulty: beginner

## What you'll learn

- Create groups with `groupadd` and accounts with `useradd`.
- Add a user to a supplementary group without changing the primary group.
- Lock an account instead of deleting it.
- Set the owner, group, and mode of a shared directory.
- Diagnose an account whose login shell prevents a normal login.

## Scenario

A new operator is joining the team, a contractor has left, and a helper account cannot log in.

## Tasks

1. Create the operations group named in the task.
2. Create the operator account with a home directory, login shell `/bin/bash`, and the comment `Lab operator`.
3. Add the operator to the operations group, keeping the existing primary group.
4. Lock the departed contractor's account. Do not delete it.
5. Make the `shared` directory in the workspace owned by the operator and the operations group, with mode 2770.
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

The account and group names are generated when the lab starts, so they are different every run. The exact names for your run are printed in the task text. Copy them exactly, including lower case.

Each name starts with `lpl`, followed by four random characters, followed by a fixed ending:

| Name | Pattern | Example (the random part is `k7qm`) | Who creates it |
| --- | --- | --- | --- |
| Operations group | `lplXXXXops` | `lplk7qmops` | You, in task 1 |
| Operator account | `lplXXXXmira` | `lplk7qmmira` | You, in task 2 |
| Helper account | `lplXXXXnoah` | `lplk7qmnoah` | The lab, before you start. You repair it in task 6 |
| Departed contractor | `lplXXXXold` | `lplk7qmold` | The lab, before you start. You lock it in task 4 |

Do not change your own login account or any other existing account. `sudo lab finish` removes the group and the three accounts of that run.

## Useful man pages

- `man useradd`
- `man groupadd`
- `man usermod`
- `man passwd`
- `man chown`
- `man chmod`
- `man getent`

## Lab data

- `data/README.txt`: the note placed in the lab workspace when the lab starts.

Values that change every run, such as account names and tokens, are chosen when the lab starts and filled into these files.

## Other distributions

Ubuntu uses `useradd`, `usermod`, and `passwd` from the passwd package. On RHEL-family systems the same commands exist, but `useradd` defaults and the admin group (`wheel` instead of `sudo`) differ from Ubuntu.
