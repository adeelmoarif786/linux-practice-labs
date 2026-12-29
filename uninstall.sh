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
  rm -rf /var/lib/linux-practice-labs
  rm -rf /var/tmp/linux-practice-labs
  echo "Removed the lab tool and local lab state."
else
  echo "Removed the lab tool. Local history in /var/lib/linux-practice-labs was kept."
  echo "Run sudo bash uninstall.sh --purge to remove that history too."
fi
