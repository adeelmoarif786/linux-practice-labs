#!/usr/bin/env bash
# Download Linux Practice Labs from GitHub, or update an existing copy, then install it.
# Run this inside your Ubuntu practice virtual machine, never on a computer with real work.
set -euo pipefail

main() {
  local repo_url="${LABS_REPO_URL:-https://github.com/adeelmoarif786/linux-practice-labs.git}"
  local target="${LABS_DIR:-$HOME/linux-practice-labs}"

  if [[ "${EUID}" -eq 0 ]]; then
    echo "Run this as your normal user, without sudo. It asks for your password when it needs it."
    exit 1
  fi

  if ! command -v apt-get >/dev/null 2>&1; then
    echo "This installer supports Ubuntu and other systems that use apt."
    exit 1
  fi

  if [[ "$(systemd-detect-virt 2>/dev/null || true)" == "none" && "${LABS_ALLOW_REAL_MACHINE:-}" != "yes" ]]; then
    echo "This looks like a real computer, not a virtual machine."
    echo "The labs change users, disks, and network settings, so run this inside your practice VM."
    exit 1
  fi

  if ! command -v git >/dev/null 2>&1; then
    echo "Installing git..."
    sudo apt-get update
    sudo apt-get install -y git
  fi

  if [[ -d "$target/.git" ]]; then
    echo "Updating the labs in $target"
    git -C "$target" pull --ff-only "$repo_url" main
  elif [[ -e "$target" ]]; then
    echo "$target already exists and is not a copy of the labs. Move it away, then run this again."
    exit 1
  else
    echo "Downloading the labs to $target"
    git clone --branch main "$repo_url" "$target"
  fi

  sudo bash "$target/install.sh"
  echo
  lab list
}

main "$@"
