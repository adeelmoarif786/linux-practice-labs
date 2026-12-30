# 17. Storage, LVM, and mounts

Lab id: `storage`    Difficulty: intermediate

## What you'll learn

- Attach a file as a disk with `losetup`.
- Create a GPT partition table and a partition with `parted` or `fdisk`.
- Build LVM storage: physical volume, volume group, and logical volume.
- Create an ext4 filesystem and mount it.
- Grow a logical volume and its ext4 filesystem.

## Scenario

A spare file-backed disk is available for a small data volume. The VM's real disks must stay untouched.

## Tasks

1. Attach the lab disk image `disk.img` as a loop device. Do not use the VM's real disks.
2. Create a GPT partition table on the loop disk and add one Linux partition that uses most of the disk.
3. Create an LVM physical volume on that partition, the volume group named in the task, and a logical volume named `data` with the starting size given in the task.
4. Create an ext4 filesystem on the `data` logical volume and mount it at `mnt/data`.
5. Grow the `data` logical volume to at least the size given in the task, and grow the ext4 filesystem to match.
6. Create a second logical volume named `rescue`, format it ext4, and mount it at `mnt/rescue`. This is the break-and-fix task.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start storage
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

- `sudo lab start storage` prepares the lab and prints the scenario and tasks.
- `sudo lab check` shows which tasks are done. It does not end the lab and does not show the answers.
- `sudo lab finish` grades each task, shows the result, and removes what the lab created.
- `sudo lab reset` starts the same lab again, and `sudo lab abandon` stops it and cleans up.

Grading checks the real system state and accepts any valid method.

## Users and names

This lab does not create or change any user or group. You run its commands with `sudo`, as your own login account.

The volume group name is generated when the lab starts. It starts with `lplvg`, followed by four random characters, for example `lplvgk7qm` (the random part is `k7qm`). The exact name for your run is printed in the task text. Copy it exactly. The logical volumes are named `data` and `rescue`. `sudo lab finish` removes the volume group, its logical volumes, and the loop device of that run.

## Useful man pages

- `man losetup`
- `man parted`
- `man fdisk`
- `man lvm`
- `man pvcreate`
- `man lvcreate`
- `man lvextend`
- `man mkfs.ext4`
- `man mount`
- `man resize2fs`

## Lab data

- `data/README.txt`: the note placed in the lab workspace. The lab disk itself, `disk.img`, is an empty file created for each run, so it is not stored here.

Values that change every run, such as account names and tokens, are chosen when the lab starts and filled into these files.

## Other distributions

Ubuntu uses LVM2, ext4, and the loop driver from the stock kernel. The same tools exist on other distributions, but device names and the packages that provide `fdisk` or `parted` can differ.
