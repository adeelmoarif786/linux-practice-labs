# Linux Curriculum

This curriculum focuses strictly on Linux system administration, ordered so each
lab builds only on skills taught in earlier labs. DevOps topics (Git, CI/CD,
containers, Ansible, Terraform, monitoring, Kubernetes) are deferred until the
Linux track is complete.

Folder prefixes leave numbering gaps so planned labs can be added in place
without renumbering existing folders. Lab IDs stay stable.

## Built and planned order

| Order | Folder | ID | Status | Prerequisites | Scope |
| --- | --- | --- | --- | --- | --- |
| 01 | `labs/01-navigation` | `navigation` | built | None | `pwd`, `cd`, `ls -la`, absolute/relative paths, hidden files, filesystem layout, `file`, `man`/`--help`/`apropos`, `/etc/os-release`, `uname` |
| 02 | `labs/02-filemgmt` | `filemgmt` | built | `navigation` | `mkdir -p`, `touch`, `cp -r`, `mv`, `rm`, `rmdir`, names with spaces and leading dashes, basic globs |
| 03 | `labs/03-viewing` | `viewing` | built | `navigation`, `filemgmt` | `cat`, `less`, `head`, `tail`, `tail -f`, `wc`, editing with `nano` (and `vim`) |
| 04 | `labs/04-textproc` | `textproc` | built | `navigation`–`viewing` | `>`, `>>`, `2>`, `<`, `|`, `tee`, `grep -E`, `sort`, `uniq`, `cut`, `tr`, `sed`, `awk` basics |
| 05 | `labs/05-files` | `files` | built | `navigation`–`textproc` | `find` by name and size, hard and symbolic links, recursive `grep`, `tar -czf`, broken symlink repair |
| 06 | `labs/06-environment` | `environment` | built | `navigation`–`files` | Shell vs exported variables, `export`, `PATH`, `which`/`type`, aliases, isolated `.bashrc` and `.profile` |
| 07 | `labs/07-users` | `users` | built | `navigation`–`environment` | `groupadd`, `useradd`, supplementary groups, locking accounts, non-login service accounts, fixing login shells |
| 08 | `labs/08-permissions` | `permissions` | built | `users` | `chown`, `chmod`, setgid, sticky bit, POSIX ACLs (`setfacl`/`getfacl`), directory execute permission |
| 09 | `labs/09-accounts` | `accounts` | planned | `users`, `permissions` | Switching users (`su -`), passwords and aging (`chage`), deleting accounts/groups, `umask`, SUID audit |
| 10 | `labs/10-sudo` | `sudo` | built | `users`, `permissions` | Least-privilege sudoers drop-ins, `NOPASSWD`, `0440` root ownership, `sudo -l`, `visudo -cf` |
| 11 | `labs/11-processes` | `processes` | planned | `environment`, `sudo` | `ps`, `top`, `pgrep`, `kill` signals, `nice`/`renice`, job control (`jobs`, `fg`, `bg`) |
| 12 | `labs/12-packages` | `packages` | planned | `sudo`, `processes` | `apt`, `dpkg`, package holds, purge, signed repositories, broken dependencies |
| 13 | `labs/13-scripting` | `scripting` | planned | `textproc`, `environment`, `permissions` | Bash scripts, arguments, quoting, exit codes, conditionals, loops, `set -euo pipefail`, `shellcheck` |
| 14 | `labs/14-systemd` | `systemd` | planned | `processes`, `sudo`, `viewing` | `systemctl`, custom service units, drop-ins, `journalctl`, persistent journals |
| 15 | `labs/15-scheduling` | `scheduling` | planned | `systemd`, `scripting` | `cron`/`crontab`, `at`, systemd timers |
| 16 | `labs/16-backups` | `backups` | planned | `files`, `scheduling` | Extracting archives, `gzip`/`bzip2`, `rsync`, checksums, verified restore |
| 17 | `labs/17-storage` | `storage` | built | `sudo`, `navigation`–`permissions` | Loop disks, GPT partitions, LVM PV/VG/LV, `ext4`, mounting, online volume and filesystem growth |
| 18 | `labs/18-storage-adv` | `storage-adv` | planned | `storage` | Persistent `/etc/fstab` by UUID, XFS/VFAT, swap, `df -i` inode exhaustion, `fsck`, automounts |
| 19 | `labs/19-boot-kernel` | `boot-kernel` | planned | `systemd`, `storage-adv` | Time sync (`timedatectl`/chrony), boot targets, persistent `sysctl`, kernel modules, user resource limits |
| 20 | `labs/20-networking` | `networking` | built | `sudo`, `textproc` | Network namespaces, `ip addr`/`link`/`route`, `ping`, `ss`, per-namespace hosts resolution |
| 21 | `labs/21-netplan-dns` | `netplan-dns` | planned | `networking`, `systemd` | Persistent Netplan config, IPv4/IPv6, `dig`, `resolvectl`, `tcpdump` |
| 22 | `labs/22-ssh-basics` | `ssh-basics` | planned (two-machine) | `networking`, `permissions` | `ssh`, `ssh-keygen`, `ssh-copy-id`, `~/.ssh/config`, `scp`/`rsync` between workstation and target hosts |
| 23 | `labs/23-ssh-hardening` | `ssh-hardening` | planned (two-machine) | `ssh-basics`, `systemd` | `sshd_config` hardening, disabling root/password login, `sshd -t`, jump host access |
| 24 | `labs/24-firewall` | `firewall` | planned (two-machine) | `netplan-dns`, `ssh-hardening` | `ufw` default-deny and allow rules, port redirection, NAT |
| 25 | `labs/25-remote-fs` | `remote-fs` | planned (two-machine) | `storage-adv`, `firewall` | NFS mounts, automounting remote shares, bridging/bonding |
| 26 | `labs/26-hardening` | `hardening` | planned | `accounts`, `firewall`, `systemd` | AppArmor (`aa-status`, complain/enforce), Fail2ban, security and audit logs |
| 27 | `labs/27-ldap` | `ldap` | planned (two-machine) | `users`, `networking` | Central LDAP user and group authentication across hosts |
| 28 | `labs/28-performance` | `performance` | planned | `processes`, `storage-adv`, `networking` | CPU/memory/I/O triage, `lsof` (deleted-but-open files), `strace`, OOM events |

## Notes

- Labs marked `two-machine` use `servera` (`172.25.250.10`) and `serverb` (`172.25.250.11`) on the internal `labnet` network, reachable only from `workstation` (`172.25.250.9`). Build the three-VM environment with [linux-practice-labs-setup](https://github.com/adeelmoarif786/linux-practice-labs-setup) and verify it inside `workstation` with `sudo lab env check`.
- Every lab sets up its resources only when the student runs `sudo lab start <id>`, starts with all tasks unfinished, and cleans up after itself on `finish` or `abandon`.
