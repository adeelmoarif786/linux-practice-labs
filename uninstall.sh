#!/usr/bin/env bash
# Remove the installed lab tool. Student reports in home directories are kept
# unless --purge is given. Lab resources still in progress are cleaned up first.
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "uninstall.sh needs root because it removes files from /usr/local and lab state."
  echo "Re-run with: sudo bash \"$0\""
  exit 1
fi

PURGE=0
if [[ "${1:-}" == "--purge" ]]; then
  PURGE=1
fi

if command -v lab >/dev/null 2>&1; then
  lab abandon >/dev/null 2>&1 || true
fi

rm -f /usr/local/bin/lab
rm -f /usr/local/sbin/lpl-recover-sudo
if [[ -f /usr/local/lib/linux-practice-labs/.linux-practice-labs-install ]]; then
  rm -rf /usr/local/lib/linux-practice-labs
fi
rm -rf /var/lib/linux-practice-labs/helpers

if [[ "$PURGE" -eq 1 ]]; then
  python3 - <<'PY'
import os
import pwd
from pathlib import Path

homes = {entry.pw_dir for entry in pwd.getpwall() if entry.pw_dir}
flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW

for home in sorted(homes):
    if not os.path.isabs(home) or os.path.normpath(home) == "/":
        continue
    descriptors = []
    try:
        fd = os.open(home, os.O_RDONLY | os.O_DIRECTORY)
        descriptors.append(fd)
        for part in (".local", "share", "linux-practice-labs"):
            fd = os.open(part, flags, dir_fd=fd)
            descriptors.append(fd)
        # Remove only reports written by the labs, without following symbolic links.
        for name in ("last-report.txt", "report.txt"):
            try:
                os.unlink(name, dir_fd=fd)
            except FileNotFoundError:
                pass
        os.rmdir("linux-practice-labs", dir_fd=descriptors[-2])
    except (FileNotFoundError, NotADirectoryError):
        pass
    except OSError as exc:
        print(f"Could not completely remove lab reports in {home}: {exc}")
    finally:
        for descriptor in reversed(descriptors):
            os.close(descriptor)

marker = Path("/var/lib/linux-practice-labs/created-etc-netns")
netns = Path("/etc/netns")
if marker.is_file() and netns.is_dir() and not netns.is_symlink():
    try:
        netns.rmdir()
    except OSError:
        print("/etc/netns was kept because it is not empty or could not be removed.")
PY
fi

if [[ "$PURGE" -eq 1 ]]; then
  rm -rf /var/lib/linux-practice-labs
  rm -rf /var/tmp/linux-practice-labs
  echo "Removed the lab tool, local lab state, and student reports."
else
  echo "Removed the lab tool. Local history in /var/lib/linux-practice-labs was kept."
  echo "Run sudo bash uninstall.sh --purge to remove that history too."
fi
