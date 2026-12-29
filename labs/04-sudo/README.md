# 04. Sudo with least privilege

Lab id: `sudo`    Difficulty: intermediate

## What you'll learn

- Write a sudoers rule that allows one command instead of full root access.
- Allow one command without a password using `NOPASSWD`.
- Install a sudoers drop-in with root ownership and mode 0440.
- Check what an account may run with `sudo -l`.
- Find syntax errors in a sudoers file and validate it with `visudo -cf` before installing it.

## Scenario

A deploy account needs to run two service helpers as root and nothing else. A draft sudoers file was left behind with syntax errors.

## Tasks

1. Allow the deploy account to run the status helper as root through sudo, with the rule in the lab drop-in named in the task.
2. Also allow the deploy account to run the restart helper as root without a password, limited to that command.
3. Make sure the drop-in is owned by root, has mode 0440, and passes `visudo -cf`. Do not edit `/etc/sudoers`.
4. Confirm that the deploy account cannot run every command as root.
5. Fix the syntax errors in `draft-sudoers`, validate it with `visudo -cf`, and make sure the installed drop-in is valid.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start sudo
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

- `sudo lab start sudo` prepares the lab and prints the scenario and tasks.
- `sudo lab check` shows which tasks are done. It does not end the lab and does not show the answers.
- `sudo lab finish` grades each task, shows the result, and removes what the lab created.
- `sudo lab reset` starts the same lab again, and `sudo lab abandon` stops it and cleans up.

Grading checks the real system state and accepts any valid method.

## Users and names

The deploy account name is generated when the lab starts, so it is different every run. The exact name for your run is printed in the task text. Copy it exactly, including lower case.

| Name | Pattern | Example (the random part is `k7qm`) | Who creates it |
| --- | --- | --- | --- |
| Deploy account | `lplXXXXdep` | `lplk7qmdep` | The lab, before you start |
| Sudoers drop-in | `/etc/sudoers.d/lpl-XXXX` | `/etc/sudoers.d/lpl-k7qm` | You, during the tasks |

The two helper commands are in `/var/lib/linux-practice-labs/helpers/`, and their full paths are printed in the task text. Do not change your own login account or `/etc/sudoers`. `sudo lab finish` removes the deploy account and the drop-in of that run.

## Useful man pages

- `man sudo`
- `man sudoers`
- `man visudo`

## Lab data

- `data/svc-status` and `data/svc-restart`: the two helper scripts the deploy account may run. They are installed under `/var/lib/linux-practice-labs/helpers/`.
- `data/draft-sudoers`: the draft with syntax errors that task 5 repairs.
- `data/README.txt`: the note placed in the lab workspace.

Values that change every run, such as account names and tokens, are chosen when the lab starts and filled into these files.

## Other distributions

Ubuntu reads extra sudo rules from `/etc/sudoers.d` and expects those files to be mode 0440. Other distributions also use sudo, but some use a different admin group, and a few do not enable `/etc/sudoers.d` by default.
