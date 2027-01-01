# 00b. Chapter 1 Guided Exercise: SSH Key-Based Authentication

Lab id: `ch01-ssh`    Type: guided    Difficulty: beginner

## What you'll learn

- Generate a dedicated Ed25519 SSH key pair with `ssh-keygen`.
- Copy a public key to a remote server with `ssh-copy-id`.
- Verify passwordless key-based SSH login to `servera`.

## Scenario

Follow the Chapter 1 SSH Guided Exercise in the study notes. The lab prepares a temporary password-enabled account on `servera` and checks your key pair, `authorized_keys`, and passwordless SSH login when you finish.

## Tasks

1. Generate a passphrase-free Ed25519 SSH key pair at the path printed by `sudo lab start ch01-ssh`.
2. Copy the public key to `servera` with `ssh-copy-id`.
3. Connect to `servera` with your new key, read `welcome.txt`, and save it to `answers/remote-check.txt`.

## Commands

```bash
sudo lab env check
sudo lab start ch01-ssh
sudo lab check
sudo lab finish
```

## Useful man pages

- `man ssh`
- `man ssh-keygen`
- `man ssh-copy-id`
- `man sshd_config`

## Lab data

- `data/README.txt`: short note copied into the workspace with your per-run account details.

## Other distributions

`ssh`, `ssh-keygen`, and `ssh-copy-id` behave the same on Ubuntu, Debian, RHEL, Rocky, AlmaLinux, Fedora, SUSE, and Arch. On Ubuntu and Debian the server service is `ssh`; on RHEL and Fedora it is `sshd`.
