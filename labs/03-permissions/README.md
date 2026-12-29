# 03. Permissions, special bits, and ACLs

Lab id: `permissions`    Difficulty: intermediate

## What you'll learn

- Set exact file modes and ownership with `chmod` and `chown`.
- Use the setgid bit so new files inherit a directory's group.
- Use the sticky bit on a directory that everyone can write to.
- Grant one user access with a POSIX ACL, using `setfacl` and `getfacl`.
- Notice when a file cannot be read because its directory lacks execute permission.

## Scenario

A project directory was copied with loose permissions. Shared folders, a drop directory, and a private plan all need the right access.

## Tasks

1. Set `docs/report.txt` so it is owned by the writer account and the developer group, with mode 640.
2. Set `shared` to the developer group with mode 770.
3. Set the developer group and mode 2770 on `teamdrop`, so new files inherit the group.
4. Set mode 1777 on `scratch`, which adds the sticky bit and leaves it writable by everyone.
5. Give the reader account read permission on `secret/plan.txt` with an ACL, without making the file world-readable.
6. Repair the `vault` directory so its owner can search it and read `vault/data.txt` again, without changing the file contents.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start permissions
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

- `sudo lab start permissions` prepares the lab and prints the scenario and tasks.
- `sudo lab check` shows which tasks are done. It does not end the lab and does not show the answers.
- `sudo lab finish` grades each task, shows the result, and removes what the lab created.
- `sudo lab reset` starts the same lab again, and `sudo lab abandon` stops it and cleans up.

Grading checks the real system state and accepts any valid method.

## Users and names

The account and group names are generated when the lab starts, so they are different every run. The exact names for your run are printed in the task text. Copy them exactly, including lower case.

Each name starts with `lpl`, followed by four random characters, followed by a fixed ending:

| Name | Pattern | Example (the random part is `k7qm`) | Who creates it |
| --- | --- | --- | --- |
| Developer group | `lplXXXXdev` | `lplk7qmdev` | The lab, before you start |
| Writer account | `lplXXXXdevu` | `lplk7qmdevu` | The lab, before you start. It is a member of the developer group |
| Reader account | `lplXXXXread` | `lplk7qmread` | The lab, before you start |

You do not create any account or group in this lab. You change owners, groups, modes, and an ACL on the lab files. The files in the workspace belong to your own login account at the start. `sudo lab finish` removes the group and both accounts of that run.

## Useful man pages

- `man chmod`
- `man chown`
- `man setfacl`
- `man getfacl`

## Lab data

- `data/docs/report.txt`: the report file whose owner, group, and mode you change.
- `data/secret/plan.txt`: the private plan that gets an ACL.
- `data/vault/data.txt`: the file inside the vault directory that cannot be read at the start.

Values that change every run, such as account names and tokens, are chosen when the lab starts and filled into these files.

## Other distributions

Ubuntu stores POSIX ACLs on ext4 and shows them with `getfacl` from the `acl` package. Most other distributions support the same ACL commands, but some minimal images do not install `acl` by default.
