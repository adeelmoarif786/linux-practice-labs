# Linux Practice Labs

Hands-on Linux system administration labs for students. You work in a disposable
Ubuntu Server virtual machine, start a lab with one command, do the tasks in
your own shell, and finish with another command that grades the real system
state.

The tool stays on the machine. It does not use a hosted service, and it does
not send results anywhere.

## What you need

Use a disposable VM. Do not run the labs on a machine that holds real work.

| | Minimum | Recommended |
| --- | --- | --- |
| CPU | 1 vCPU | 2 vCPU |
| RAM | 2 GB | 4 GB |
| VM disk | 10 GB | 16 GB |
| Host free space | 16 GB | 25 GB |

The VM disk figures leave room for Ubuntu Server 26.04 LTS, the lab packages,
and one lab at a time. The host figures also leave room for the installer ISO
and one VirtualBox snapshot. A dynamically allocated VirtualBox disk only uses
the space the guest has actually written.

Ubuntu Server's own published floor is lower, but a 5 GB disk is too small once
updates, lab packages, and a snapshot are included.

## Create the Ubuntu VM in VirtualBox

1. Install [VirtualBox](https://www.virtualbox.org/) on your computer.
2. Download the Ubuntu Server 26.04 LTS ISO from
   [https://ubuntu.com/download/server](https://ubuntu.com/download/server).
3. In VirtualBox, choose **New**.
   - Name: `ubuntu-labs`
   - Type: Linux
   - Version: Ubuntu (64-bit)
   - Memory: 2048 MB minimum, 4096 MB recommended
   - Create a virtual hard disk, VDI, dynamically allocated, 10 GB minimum or
     16 GB recommended
4. Open the VM settings, then **Storage**, and attach the Ubuntu ISO to the
   optical drive.
5. Start the VM and install Ubuntu Server.
   - Use the whole virtual disk.
   - Create your own user and password.
   - Install OpenSSH if you want to log in from a terminal. The labs themselves
     do not need SSH.
6. After the install finishes, remove the ISO from the virtual drive and reboot.
7. Log in and take a snapshot before the first lab:
   - Shut the VM down.
   - In VirtualBox, open **Snapshots** and choose **Take**.
   - Name it `clean-install`.
   If a lab or a sudo mistake ever leaves the VM awkward to use, restore that
   snapshot.

## Install the labs

Inside the Ubuntu VM:

```bash
sudo apt-get update
sudo apt-get install -y git
git clone <this-repository-url>
cd linux-practice-labs
sudo bash install.sh
```

The install works when the folder path contains spaces. Quote the path if you
`cd` into it.

`install.sh` copies the tool to `/usr/local` and installs packages the labs
need, such as `acl` and `lvm2`, when they are missing.

To remove the tool later:

```bash
sudo bash uninstall.sh
```

## Student commands

```bash
lab list
sudo lab start files
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
sudo lab reset
sudo lab abandon
lab report
sudo lab status
```

- `lab list` shows each lab's topic, difficulty, and whether you have completed it.
- `sudo lab start <id>` prepares that lab and prints the scenario and tasks.
- `sudo lab tasks` prints the tasks again.
- `sudo lab hint <n>` reveals the next hint for one task. Each hint subtracts
  5 points. The lab tells you this when it starts.
- `sudo lab check` shows which tasks are done. It does not end the lab and does
  not give the answers.
- `sudo lab finish` grades each task from the real system state, shows what you
  practised and what to revisit, then removes the resources that lab created.
- `sudo lab reset` cleans up and starts the same lab again.
- `sudo lab abandon` cleans up and stops.
- `lab report` shows strengths and weaknesses across finished labs. The report
  stays on this machine.

Grading accepts any valid method. It does not read your shell history.

## Labs

| ID | Topic | Difficulty |
| --- | --- | --- |
| `files` | Finding and managing files | beginner |
| `users` | Users and groups | beginner |
| `permissions` | Permissions, SGID, sticky bit, and ACLs | intermediate |
| `sudo` | Sudo with least privilege | intermediate |
| `storage` | Partitions, LVM, filesystems, and mounts | intermediate |
| `networking` | Addresses, routes, ports, and name resolution | intermediate |

The storage lab uses a file-backed loop disk. It does not need a second virtual
disk. The networking lab works inside network namespaces so SSH to the VM stays
up.

## Safety

- The tool refuses to start a lab when the system does not look like a VM.
  Override that only if you mean to, with `--allow-non-vm`.
- A lab removes only resources it created and tracked.
- If a user, group, path, or other name already exists, the lab stops instead of
  changing the existing object.
- Root is requested only for commands that need it, and the tool says why.
- The sudo lab never installs a broken sudoers file for you. Check every
  sudoers file with `visudo -cf` before installing it. If sudo ever stops
  working, restore the VirtualBox snapshot or, from a root console, run
  `lpl-recover-sudo`.

## After a reboot

If the VM reboots during a lab, log in and run `sudo lab status`. Storage and
network labs try to reattach the resources they created. If the workspace is
no longer usable, run `sudo lab reset`.

## Running the full test suite

Inside a disposable Ubuntu 26.04 VM, from the project folder:

```bash
sudo bash tests/run-root-tests.sh
```

That command runs the unit tests and every lab: start, an untouched finish, a
partial solution, a full solution, and cleanup. It prints a pass or fail line
for each lab, confirms that cleanup left no loop devices, LVM volumes,
namespaces, users, groups, or sudoers files behind, and exits non-zero if
anything failed.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/adding-a-lab.md](docs/adding-a-lab.md).

## Licence

MIT. See [LICENSE](LICENSE).
