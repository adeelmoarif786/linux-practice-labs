#!/usr/bin/env bash
# Install Linux Practice Labs onto this Ubuntu system.
# The source folder path may contain spaces.
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "install.sh needs root because it copies files into /usr/local and may install packages."
  echo "Why: the lab command must be available system-wide, and later labs need tools such as LVM and ACLs."
  echo "Re-run with: sudo bash \"$0\""
  exit 1
fi

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PREFIX="/usr/local"
LIB_DIR="${PREFIX}/lib/linux-practice-labs"
BIN_PATH="${PREFIX}/bin/lab"
RECOVER_PATH="${PREFIX}/sbin/lpl-recover-sudo"

need_packages=()
for package in python3 acl attr lvm2 iproute2 fdisk parted; do
  if ! dpkg -s "$package" >/dev/null 2>&1; then
    need_packages+=("$package")
  fi
done

if ((${#need_packages[@]})); then
  echo "Installing required packages: ${need_packages[*]}"
  apt-get update
  DEBIAN_FRONTEND=noninteractive apt-get install -y "${need_packages[@]}"
fi

if [[ -e "$LIB_DIR" && ! -f "$LIB_DIR/.linux-practice-labs-install" ]]; then
  echo "Refusing to overwrite ${LIB_DIR}: it exists and was not created by this installer."
  exit 1
fi

rm -rf "$LIB_DIR"
mkdir -p "$LIB_DIR" "${PREFIX}/bin" "${PREFIX}/sbin"
cp -a "${SOURCE_DIR}/linux_practice_labs" "$LIB_DIR/"
install -m 0755 "${SOURCE_DIR}/bin/lab" "$BIN_PATH"
touch "$LIB_DIR/.linux-practice-labs-install"

cat > "$RECOVER_PATH" <<'EOF'
#!/usr/bin/env bash
# Remove only sudoers drop-ins created for Linux Practice Labs.
# Use this from a root console if a lab sudoers file ever stops sudo from working.
set -euo pipefail
if [[ "${EUID}" -ne 0 ]]; then
  echo "lpl-recover-sudo must be run as root."
  exit 1
fi
shopt -s nullglob
removed=0
for path in /etc/sudoers.d/lpl-*; do
  rm -f "$path"
  echo "Removed $path"
  removed=1
done
if [[ "$removed" -eq 0 ]]; then
  echo "No lab sudoers drop-ins were present."
fi
EOF
chmod 0755 "$RECOVER_PATH"

mkdir -p /var/lib/linux-practice-labs
chmod 0755 /var/lib/linux-practice-labs

echo "Installed Linux Practice Labs."
echo "List labs with: lab list"
echo "Start a lab with: sudo lab start files"
