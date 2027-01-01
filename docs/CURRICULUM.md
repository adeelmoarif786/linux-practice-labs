# Linux Practice Labs Curriculum

This course follows a chapter-by-chapter structure modeled on the Red Hat RH199 workbook, adapted from the ground up for Ubuntu Server 24.04/26.04 LTS.

Each chapter teaches one topic at a time with real Ubuntu commands and output, guided exercises (`type: guided`) that mirror the study notes step by step, and graded chapter labs (`type: lab`) that test real system state and report skills and weaknesses on `sudo lab finish`.

Existing graded labs keep their original IDs and map cleanly into the chapter order below.

## Chapter Map

1. **Accessing the command line and getting help**
   Terminal, shell prompt, command syntax, `man`, `--help`, `info`, `apropos`/`man -k`, `/usr/share/doc`, and SSH from `workstation` to `servera` with key-based authentication.
   - Guided exercises: `ch01-help`, `ch01-ssh`
   - Chapter lab: `ch01-lab`

2. **Navigating and managing files**
   Filesystem hierarchy, absolute and relative paths, creating/copying/moving/removing files, links, globbing, and archives.
   - Guided exercises: `ch02-files`, `ch02-links`
   - Chapter labs: `navigation`, `filemgmt`, `files`

3. **Viewing and editing text**
   `less`, `head`, `tail`, `nano` and `vim` basics, redirection, pipes, `grep`, `sed`, and `awk`.
   - Labs: `viewing`, `textproc`

4. **Shell environment and scripting basics**
   Environment variables, `PATH`, aliases, startup files, and Bash scripting fundamentals.
   - Labs: `environment`, `scripting`

5. **Local users and groups, and superuser access**
   Account records, groups, password aging, switching users, and least-privilege `sudo`.
   - Labs: `users`, `accounts`, `sudo`

6. **Controlling access to files**
   Standard permissions, special bits (SUID, SGID, sticky bit), `umask`, and POSIX ACLs.
   - Lab: `permissions`

7. **AppArmor (Ubuntu's counterpart to SELinux)**
   AppArmor profiles, enforce vs complain modes, inspecting denials, and troubleshooting confined services.
   - Planned

8. **Processes and performance**
   Listing processes, job control, priorities (`nice`/`renice`), signals, and basic resource monitoring.
   - Lab: `processes`

9. **Installing and updating software with apt**
   `apt` and `dpkg`, repositories, package inspection, holds, and clean removal.
   - Lab: `packages`

10. **Basic storage**
    Block devices, partitioning, filesystems, mounting, `/etc/fstab`, and swap.
    - Lab: `storage`

11. **Services and the boot process**
    `systemd` units, targets, enabling/masking services, `journald`, and boot troubleshooting.
    - Lab: `systemd`

12. **Networking**
    Interfaces, routing, Netplan, DNS resolution, and network troubleshooting.
    - Lab: `networking`

13. **Logs and time**
    `rsyslog`, `journalctl`, `logrotate`, `timedatectl`, and NTP/chrony time synchronization.
    - Planned

14. **Advanced storage (LVM)**
    Physical volumes, volume groups, logical volumes, extending filesystems, and snapshots.
    - Planned (basic LVM is also introduced in `storage`)

15. **Scheduling**
    One-time jobs with `at`, recurring jobs with `cron`, and `systemd` timers.
    - Lab: `scheduling`

16. **NFS and autofs**
    Exporting and mounting NFS shares between `servera` and `workstation`, and on-demand mounts with `autofs`.
    - Planned

17. **Firewall (ufw / nftables)**
    Host firewall rules with `ufw` and `nftables`, testing connectivity across `workstation`, `servera`, and `serverb`.
    - Planned

18. **Comprehensive review**
    End-to-end multi-machine review combining skills from Chapters 1 through 17.
    - Planned
