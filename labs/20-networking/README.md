# 20. Networking in isolated namespaces

Lab id: `networking`    Difficulty: intermediate

## What you'll learn

- Assign addresses and bring links up with `ip`.
- Check connectivity with `ping` and add a static route.
- Find a listening TCP port with `ss`.
- Control name resolution for one namespace with its own hosts file.
- Trace a failed connection to a wrong hosts entry.

## Scenario

Two lab namespaces are wired together, but they have no addresses yet. A hostname in one namespace points at the wrong place. The VM's SSH network must stay untouched.

## Tasks

1. Give the lab links in both namespaces the addresses in the task and bring them up, and bring up loopback in both namespaces.
2. Make the first namespace able to ping the second. Then add the extra address on loopback in the second namespace and add a route in the first namespace to the extra network through the peer.
3. Find the TCP port that the lab service listens on in the second namespace, and write only that port number to `answers/port.txt`.
4. Make the lab hostname resolve to the peer address inside the first namespace.
5. Repair name resolution so the hostname resolves to the peer address and a TCP connection by name to the service succeeds.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start networking
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

- `sudo lab start networking` prepares the lab and prints the scenario and tasks.
- `sudo lab check` shows which tasks are done. It does not end the lab and does not show the answers.
- `sudo lab finish` grades each task, shows the result, and removes what the lab created.
- `sudo lab reset` starts the same lab again, and `sudo lab abandon` stops it and cleans up.

Grading checks the real system state and accepts any valid method.

## Users and names

This lab does not create or change any user or group. You run its commands with `sudo`, as your own login account.

The two network namespace names are generated when the lab starts. They start with `lpl`, followed by four random characters, followed by `a` or `b`, for example `lplk7qma` and `lplk7qmb` (the random part is `k7qm`). The addresses, port, and hostname also change every run. The exact values for your run are printed in the task text. Copy them exactly. `sudo lab finish` removes both namespaces of that run.

## Useful man pages

- `man ip`
- `man ip-netns`
- `man ip-address`
- `man ip-route`
- `man ss`
- `man ping`
- `man hosts`

## Lab data

- `data/hosts`: the hosts file installed for the first namespace, with the lab hostname pointing at the wrong address.
- `data/README.txt`: the note placed in the lab workspace.

Values that change every run, such as account names and tokens, are chosen when the lab starts and filled into these files.

## Other distributions

Ubuntu uses iproute2 for addresses, routes, and network namespaces. Older `ifconfig` workflows still appear on some systems, but `ip` is the supported tool on current Ubuntu Server.
