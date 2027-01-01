# 00c. Chapter 1 Lab: Command Line, Help, and SSH Keys

Lab id: `ch01-lab`    Type: lab    Difficulty: beginner

## What you'll learn

- Inspect Ubuntu version and architecture with `/etc/os-release` and `uname`.
- Use `man` sections and `/usr/share/doc` to look up OpenSSH documentation.
- Generate a dedicated Ed25519 key pair and install it on `servera` with `ssh-copy-id`.
- Run remote commands over passwordless key-based SSH.

## Scenario

You are onboarding onto a new Ubuntu workstation. Inspect the local system, look up OpenSSH documentation, set up key-based SSH to a temporary account on `servera`, and retrieve a status report.

## Tasks

1. Record the `VERSION_ID` from `/etc/os-release` in `answers/os-version.txt` and `uname -m` in `answers/arch.txt`.
2. Write the `sshd_config` manual section number to `answers/sshd-section.txt` and list `/usr/share/doc/openssh-client` into `answers/ssh-doc.txt`.
3. Generate a dedicated Ed25519 key pair and install it for the temporary account on `servera` with `ssh-copy-id`.
4. Read `server-info.txt` from `servera` over key-based SSH and save it to `answers/servera-report.txt`.

## Commands

```bash
sudo lab env check
sudo lab start ch01-lab
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

## Useful man pages

- `man uname`
- `man 5 sshd_config`
- `man ssh-keygen`
- `man ssh-copy-id`
- `man ssh`

## Lab data

- `data/README.txt`: short note copied into the workspace with your per-run account details.

## Other distributions

`/etc/os-release`, `uname`, `man`, `/usr/share/doc`, `ssh-keygen`, and `ssh-copy-id` work the same across Ubuntu, Debian, RHEL, Rocky, AlmaLinux, Fedora, SUSE, and Arch.
