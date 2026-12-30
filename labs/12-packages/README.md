# 12. Package management with apt and dpkg

Lab id: `packages`    Difficulty: intermediate

## What you'll learn

- Search and install packages from an APT repository (`apt-cache search`, `apt-get install`).
- Inspect installed package files and file ownership with `dpkg -L` and `dpkg -S`.
- Check installed and candidate versions with `apt-cache policy`.
- Pin a package against upgrades with `apt-mark hold`.
- Remove a package completely, including its configuration files, with `apt-get purge`.
- Resolve a broken dependency and a half-configured package (`dpkg -i`, `apt-get -f install`, `dpkg --configure -a`).

## Safety

This lab builds tiny temporary `.deb` packages in a local file-based APT repository inside the workspace. No internet access is needed, and cleanup removes every lab package, hold, and repository source file.

## Scenario

Your server uses a local internal APT repository for small in-house tools. You need to find and install a tool package, inspect its files and version, hold it at its current version, purge a retired package and its config file, and repair a broken package installation.

## Tasks

1. Search the local APT repository for the package matching the lab tag and install it with `apt`.
2. Use `dpkg -L` and `dpkg -S` to record the installed data file path and owning package in `answers/dpkg-info.txt`.
3. Use `apt-cache policy` to record the installed version of the tool package in `answers/version.txt`.
4. Place the tool package on hold with `apt-mark hold`.
5. Completely purge the retired lab package so both the package and its config file under `/etc/` are removed.
6. Install the incoming `.deb` package, resolve its missing dependency from the local repo, fix its failing configuration file, and leave `dpkg` cleanly configured.

The exact names, paths, and values for your run are printed when the lab starts, and again with `sudo lab tasks`.

## Commands

```bash
sudo lab start packages
sudo lab tasks
sudo lab hint 1
sudo lab check
sudo lab finish
```

## Useful man pages

- `man apt`
- `man apt-get`
- `man apt-cache`
- `man apt-mark`
- `man dpkg`

## Lab data

- `data/README.txt`: short note copied into the workspace.

## Other distributions

Ubuntu and Debian use `apt` and `dpkg` with `.deb` packages. RHEL and Fedora use `dnf` and `rpm` with `.rpm` packages (`rpm -ql` for `dpkg -L`, `rpm -qf` for `dpkg -S`, `dnf versionlock` for `apt-mark hold`).
