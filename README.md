# Linux Practice Labs

Hands-on Linux system administration labs for students. You work in a disposable
Ubuntu Server virtual machine, start a lab with one command, do the tasks in
your own shell, and finish with another command that grades the real system
state.

The tool stays on the machine. It does not use a hosted service, and it does
not send results anywhere.

Each lab lives in its own folder under [`labs/`](labs), with its own README,
code, data, and tests.

## What you need

Use a disposable virtual machine (VM), which is a separate computer that runs
in a window on your own computer. Do not run the labs on a machine that holds
real work.

This setup was tested with the following VM:

| | Tested setup |
| --- | --- |
| VirtualBox | 7.2 |
| Guest | Ubuntu Server 26.04.1 LTS |
| CPU | 2 vCPU |
| RAM | 4096 MB |
| VM disk | 25 GB, dynamically allocated |
| Installer ISO | `ubuntu-26.04.1-live-server-amd64.iso` (about 2.9 GB) |

Smaller values may work, but they were not tested. After installation, Ubuntu
used about 5.4 GB of the disk.

You also need an internet connection inside the VM, because the installer
downloads git and the packages the labs need if they are missing.

## Create the VM in VirtualBox 7.2

1. Install [VirtualBox](https://www.virtualbox.org/) on your computer.
2. Download the Ubuntu Server 26.04.1 LTS ISO from
   [https://ubuntu.com/download/server](https://ubuntu.com/download/server).
3. In VirtualBox, choose **New** and create the VM:
   - Name: `ubuntu-labs`
   - Type: Linux
   - Version: Ubuntu (64-bit)
   - Processors: 2
   - Memory: 4096 MB
   - Hard disk: create a virtual hard disk, VDI, dynamically allocated, 25 GB
4. Open the VM's **Settings**, then **Storage**, and attach the Ubuntu ISO to
   the optical drive.

VirtualBox 7.2 opens on its **Home** page, which does not list your VMs. To see
them, click **Machines**, the second icon in the strip on the left.

## Install Ubuntu

1. Start the VM and install Ubuntu Server.
2. Use the whole virtual disk. This is the VM's own disk, not your computer's.
3. When asked for your name, your server's name, and your username:
   - Your server's name (hostname): `workstation`
   - Your username: `dev` (the account you will use for all examples in this guide)
   - Choose a password you will remember.
4. Tick **Install OpenSSH server** when it asks.
5. When the install finishes, choose **Reboot Now**. If it asks you to remove
   the installation medium, press Enter.
6. Log in as `dev`, using the password you chose for this account during the
   installation.

With the default storage layout, the installer puts the root filesystem on LVM
(Logical Volume Manager, a way of managing disk space) and uses part of the
disk for it. On the tested 25 GB disk, the root partition
was 12 GB and the rest stayed free for later.

The labs also work if your user has another name. If so, replace `dev` with
your own user name in the commands and examples below.

Before the first lab, you can shut the VM down and take a snapshot: in
VirtualBox, open **Snapshots** and choose **Take**, and name it
`clean-install`. If a mistake ever leaves the VM awkward to use, restore that
snapshot.

## Optional: connect to the VM with SSH

You can do all the labs in the VM's own window in VirtualBox. If you prefer,
you can instead use SSH to open a terminal in the VM from your own computer.
This uses the OpenSSH server you selected during the Ubuntu installation. The
labs themselves do not need SSH.

1. In VirtualBox, open the VM's **Settings**, then **Network**, then
   **Adapter 1**, then **Advanced**, then **Port Forwarding**.
2. Add a rule from host IP `127.0.0.1`, host port `2222`, to guest port
   `22`. The host is your own computer, and the guest is the VM.
3. In a terminal on your own computer, run this command:

   ```bash
   ssh -p 2222 dev@127.0.0.1
   ```

In this command, `dev` is the Ubuntu account you created during installation,
and `127.0.0.1` with port `2222` uses the port-forwarding rule to reach the
VM. When SSH asks for a password, enter the password you chose for `dev`. If
your Ubuntu user has another name, use that name instead of `dev`.

## Get the labs

Inside the Ubuntu VM, logged in as `dev`, download `get-labs.sh` and run it
as your normal user. Do not put `sudo` in front of it. `sudo` runs a command
with administrator rights, and the installer asks for those rights itself when
it needs them:

```bash
curl -fsSL https://raw.githubusercontent.com/adeelmoarif786/linux-practice-labs/main/get-labs.sh -o get-labs.sh
bash get-labs.sh
```

`get-labs.sh` installs git if needed, downloads the labs from
[https://github.com/adeelmoarif786/linux-practice-labs](https://github.com/adeelmoarif786/linux-practice-labs)
to `~/linux-practice-labs`, and runs the installer. `~` means your home
directory, `/home/dev` for the `dev` account. The installer asks for your
password when it needs administrator rights.

To install from a copy you already have instead:

```bash
cd linux-practice-labs
sudo bash install.sh
```

The install works when the folder path contains spaces. Quote the path if you
`cd` into it.

Installing sets up no lab. It only installs the `lab` command and the
packages the labs need, such as `acl` and `lvm2`. A lab's files, accounts,
and other resources are created only when you run `sudo lab start <id>`, one
lab at a time, and they are removed by `sudo lab finish`. Replace `<id>`
with a lab ID from the `lab list` output below, such as `navigation`.

Check the install:

```bash
lab list
```

```text
Available labs

ID             DIFFICULTY     TOPIC          STATE        TITLE
navigation     beginner       navigation     not started  Shell navigation and help
filemgmt       beginner       filemgmt       not started  Creating and managing files
viewing        beginner       viewing        not started  Viewing and editing files
textproc       beginner       textproc       not started  Redirection, pipes, and text processing
files          beginner       files          not started  Finding and managing files
environment    beginner       environment    not started  Environment and shell configuration
users          beginner       users          not started  Users and groups
permissions    intermediate   permissions    not started  Permissions, special bits, and ACLs
sudo           intermediate   sudo           not started  Sudo with least privilege
storage        intermediate   storage        not started  Storage, LVM, and mounts
networking     intermediate   networking     not started  Networking in isolated namespaces

Start a lab with: sudo lab start <id>
```

## Run your first lab

Start the files lab:

```bash
sudo lab start files
```

It prints the scenario and the tasks. The workspace path and some names change
every run, so yours will look different:

```text
Finding and managing files
Topic: files    Difficulty: beginner

Find files, follow links, search text, and build archives.

Workspace: /var/tmp/linux-practice-labs/files-3dfb77d3b0

Scenario
You are covering the fileserver for a small team. An export went missing, logs need sorting, and an application config is broken.

Tasks
1. Find the ledger
   A finance export named ledger-hgvd.csv was left somewhere under /var/tmp/linux-practice-labs/files-3dfb77d3b0/inbox. Copy that file to /var/tmp/linux-practice-labs/files-3dfb77d3b0/answers/ledger.csv.
2. List large logs
   Under /var/tmp/linux-practice-labs/files-3dfb77d3b0/varlog, find every file whose name ends in .log and whose size is greater than 16 KiB. Write their paths, relative to /var/tmp/linux-practice-labs/files-3dfb77d3b0/varlog, one per line, sorted, into /var/tmp/linux-practice-labs/files-3dfb77d3b0/answers/large-logs.txt.
3. Create links
   Create a hard link at /var/tmp/linux-practice-labs/files-3dfb77d3b0/answers/hardlink-ledger.csv that points to /var/tmp/linux-practice-labs/files-3dfb77d3b0/answers/ledger.csv. Also create a symbolic link at /var/tmp/linux-practice-labs/files-3dfb77d3b0/answers/ledger-link whose target is the relative path ledger.csv.
4. Search application logs
   Search every file under /var/tmp/linux-practice-labs/files-3dfb77d3b0/logs for the text ERR-HGVD. Write each matching line, and nothing else, to /var/tmp/linux-practice-labs/files-3dfb77d3b0/answers/errors.txt. Order does not matter.
5. Archive the project
   Create a gzip-compressed tar archive at /var/tmp/linux-practice-labs/files-3dfb77d3b0/answers/backup.tar.gz that contains the directory /var/tmp/linux-practice-labs/files-3dfb77d3b0/project and the files inside it.
6. Repair the broken config
   /var/tmp/linux-practice-labs/files-3dfb77d3b0/app/config.ini is a broken symbolic link, so the application cannot read its settings. Make /var/tmp/linux-practice-labs/files-3dfb77d3b0/app/config.ini a readable regular file whose contents match /var/tmp/linux-practice-labs/files-3dfb77d3b0/app/config.ini.good.

Hints: sudo lab hint <task-number>
Each hint you reveal subtracts 5 points from this lab's score. The first hint is general; later hints are more specific.
Check progress without ending the lab: sudo lab check
Finish and clean up: sudo lab finish

Other distributions: On Ubuntu, find, grep, tar, and ln behave as described here. On some other distributions the default tar options are the same, but BusyBox systems may ship smaller versions of find and grep.
```

Go to the workspace and do the tasks with normal commands. For example, task 1:

```bash
cd /var/tmp/linux-practice-labs/files-3dfb77d3b0
find inbox -name ledger-hgvd.csv
```

```text
inbox/2026/q4/region-west/ledger-hgvd.csv
```

```bash
cp inbox/2026/q4/region-west/ledger-hgvd.csv answers/ledger.csv
```

Check your progress at any time. A check does not end the lab:

```bash
sudo lab check
```

```text
Progress for Finding and managing files

Task 1: done  Find the ledger
Task 2: not yet  List large logs
Task 3: not yet  Create links
Task 4: not yet  Search application logs
Task 5: not yet  Archive the project
Task 6: not yet  Repair the broken config

This check does not end the lab and does not show the answers.
```

(The output above is from a run where only task 1 was done.)

When you are done, finish the lab. It grades each task, shows the result, and
removes the workspace:

```bash
sudo lab finish
```

```text
Results for Finding and managing files

Task 1: PASS  Find the ledger
  The ledger was found and copied.
Task 2: PASS  List large logs
  The large log files were listed correctly.
Task 3: PASS  Create links
  The hard link and symbolic link are both correct.
Task 4: PASS  Search application logs
  The matching log lines were collected.
Task 5: PASS  Archive the project
  The project archive is present and readable.
Task 6: PASS  Repair the broken config
  The application config is a readable regular file again.

Score: 100/100
Lab result: passed

Skills practised successfully:
  find
  links
  grep
  archives
  break-fix

Weaknesses and what to practise next:
  none

Temporary resources created by this lab have been released.
If your terminal is still inside the lab workspace, run: cd ~
```

If you finish without doing the tasks, every task is marked FAIL and the lab
is not passed. You can start it again with `sudo lab start files`.

Each hint you reveal with `sudo lab hint <n>` subtracts 5 points from that
lab's score.

## Commands

| Command | What it does |
| --- | --- |
| `lab list` | Shows each lab's topic, difficulty, and whether you have completed it. |
| `sudo lab start <id>` | Prepares that lab and prints the scenario and tasks. |
| `sudo lab tasks` | Prints the tasks of the current lab again. |
| `sudo lab hint <n>` | Reveals the next hint for one task. Each hint subtracts 5 points. |
| `sudo lab check` | Shows which tasks are done. It does not end the lab and does not give the answers. |
| `sudo lab finish` | Grades each task from the real system state, shows what you practised and what to revisit, then removes the resources that lab created. |
| `sudo lab reset` | Cleans up the current lab and starts it again. |
| `sudo lab abandon` | Cleans up and stops the current lab. |
| `lab report` | Shows strengths and weaknesses across finished labs. It counts every attempt, including failed ones. |
| `sudo lab status` | Shows whether a lab is in progress. |
| `lab --help` | Lists all commands. |

Grading accepts any valid method. It does not read your shell history.

Only one lab can be in progress at a time. Finish, reset, or abandon it before
starting another.

## Labs

Labs are ordered progressively from shell basics to system administration. See
[docs/CURRICULUM.md](docs/CURRICULUM.md) for prerequisites and the planned Linux
track.

| ID | Lab | Topic | Difficulty |
| --- | --- | --- | --- |
| `navigation` | [labs/01-navigation](labs/01-navigation/README.md) | Shell navigation and help | beginner |
| `filemgmt` | [labs/02-filemgmt](labs/02-filemgmt/README.md) | Creating and managing files | beginner |
| `viewing` | [labs/03-viewing](labs/03-viewing/README.md) | Viewing and editing files | beginner |
| `textproc` | [labs/04-textproc](labs/04-textproc/README.md) | Redirection, pipes, and text processing | beginner |
| `files` | [labs/05-files](labs/05-files/README.md) | Finding files, links, and archives | beginner |
| `environment` | [labs/06-environment](labs/06-environment/README.md) | Environment and shell configuration | beginner |
| `users` | [labs/07-users](labs/07-users/README.md) | Users and groups | beginner |
| `permissions` | [labs/08-permissions](labs/08-permissions/README.md) | Permissions, SGID, sticky bit, and ACLs | intermediate |
| `sudo` | [labs/10-sudo](labs/10-sudo/README.md) | Sudo with least privilege | intermediate |
| `storage` | [labs/17-storage](labs/17-storage/README.md) | Partitions, LVM, filesystems, and mounts | intermediate |
| `networking` | [labs/20-networking](labs/20-networking/README.md) | Addresses, routes, ports, and name resolution | intermediate |

The storage lab uses a file-backed loop disk. It does not need a second virtual
disk. The networking lab works inside network namespaces so SSH to the VM stays
up.

Some labs use account and group names that change every run. The exact names
are printed in the task text. Copy them exactly. Each lab's README explains the
name pattern and says which accounts the lab creates for you.

## Update

Run `get-labs.sh` again inside the VM:

```bash
bash get-labs.sh
```

It updates `~/linux-practice-labs` and installs the new version. If you
downloaded `get-labs.sh` into another folder, run it from there.

If a lab is in progress during an update, it stays in progress, and you can
still check and finish it afterwards.

## Uninstall

From the labs folder:

```bash
cd ~/linux-practice-labs
sudo bash uninstall.sh
```

This removes the `lab` command. If a lab is in progress, it is cleaned up
first. Your lab history and reports are kept. To remove those too, including each user's
reports in ~/.local/share/linux-practice-labs and the /etc/netns directory if
the labs created it and it is empty:

```bash
sudo bash uninstall.sh --purge
```

The downloaded folder `~/linux-practice-labs` is not removed. Delete it
yourself if you no longer need it.

## Troubleshooting

**`bash get-labs.sh` says "Run this as your normal user, without sudo."**
Run it without `sudo`. It asks for your password itself when it needs it.

**`lab: command not found`**
The labs are not installed, or were uninstalled. Run `bash get-labs.sh` again.

**`Lab 'files' is already in progress.`**
Only one lab can be in progress at a time. Run `sudo lab status` to see which
one, then `sudo lab finish`, `sudo lab reset`, or `sudo lab abandon`.

**`No lab is in progress. Start one with: sudo lab start <id>`**
You ran `check`, `finish`, or another lab command when no lab was started.

**`Unknown lab 'nosuch'. Run 'lab list' to see the available labs.`**
Check the lab id with `lab list`.

**The shell says it cannot access the current directory after `sudo lab finish`.**
Your terminal was inside the lab workspace, which finishing removed. Run
`cd ~`.

**sudo stops working after the sudo lab.**
Restore the `clean-install` snapshot or, from a root console, run
`lpl-recover-sudo`. It removes only the sudoers files created by the labs.

## Safety

- The tool refuses to start a lab when the system does not look like a VM.
  Override that only if you mean to, with `--allow-non-vm`.
- A lab removes only resources it created and tracked.
- If a user, group, path, or other name already exists, the lab stops instead of
  changing the existing object.
- Root is requested only for commands that need it, and the tool says why.
- The sudo lab never installs a broken sudoers file for you. Check every
  sudoers file with `visudo -cf` before installing it.

## After a reboot

If the VM reboots during a lab, log in and run `sudo lab status`. Storage and
network labs try to reattach the resources they created. If the workspace is
no longer usable, run `sudo lab reset`.

## Running the full test suite

Inside a disposable Ubuntu 26.04 VM, from the project folder:

```bash
sudo bash tests/run-root-tests.sh
```

That command runs the unit tests, the folder tests in each `labs/*/test_lab.py`,
and every lab: start, an untouched finish, a partial solution, a full solution,
and cleanup. It prints a pass or fail line for each lab, confirms that cleanup
left no loop devices, LVM volumes, namespaces, users, groups, or sudoers files
behind, and exits non-zero if anything failed.

## How to add a lab

Copy `labs/_template` to a new folder under `labs/`, for example
`labs/07-example`. Each lab folder holds `README.md`, `lab.py`, `data/`,
and `test_lab.py`. The labs are discovered from these folders, so adding a
folder adds a lab. See [docs/adding-a-lab.md](docs/adding-a-lab.md) and
[CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

MIT. See [LICENSE](LICENSE).
