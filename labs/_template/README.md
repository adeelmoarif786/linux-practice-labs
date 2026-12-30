# NN. Template lab

Lab id: `template`    Difficulty: beginner

This folder is a starting point for a new lab. It is not listed as a lab,
because folder names that start with `_` are skipped. See
[docs/adding-a-lab.md](../../docs/adding-a-lab.md).

## What you'll learn

- The skills this lab practises.

## Scenario

Describe the situation the student walks into.

## Tasks

1. What the student must accomplish. Do not include the answer.

## Commands

```bash
sudo lab start template
sudo lab check
sudo lab finish
```

## Useful man pages

- `man command`

## Lab data

- `data/README.txt`: a static seed file copied into the workspace.
- `data/message.txt`: a seed file with a `{{token}}` placeholder that changes every run.

If a lab has no static data, delete `data/` and say so here.

## Other distributions

Say where other distributions differ.

## Multi-machine labs

Labs that configure or grade `servera` or `serverb` run inside `workstation`
and call `linux_practice_labs.remote` (`remote_run`, `remote_write_text`,
`remote_read_text`). Those helpers authenticate as `root` over `labnet`
using `/etc/linux-practice-labs/lab_root_ed25519` (mode `0600`, owned by
`root:root`). Students can verify connectivity with `sudo lab env check`.
