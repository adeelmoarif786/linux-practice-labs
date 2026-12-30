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

if [[ ! -d "${SOURCE_DIR}/labs" || ! -d "${SOURCE_DIR}/linux_practice_labs" ]]; then
  echo "This folder does not contain the labs. Run install.sh from a complete copy of Linux Practice Labs."
  exit 1
fi

# Check the new version before changing anything, including installing packages.
# A lab that is still in progress must stay checkable and finishable afterwards.
if ! CHECK_OUTPUT="$(PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="${SOURCE_DIR}" python3 - "${SOURCE_DIR}" 2>&1 <<'PY'
import json
import sys
from pathlib import Path

source = Path(sys.argv[1])
try:
    from linux_practice_labs.labs import discover_labs
    labs = discover_labs(source / "labs")
except Exception as exc:
    print(f"The labs in {source / 'labs'} could not be loaded: {exc}")
    sys.exit(1)
if not labs:
    print(f"No labs were found in {source / 'labs'}.")
    sys.exit(1)

current_path = Path("/var/lib/linux-practice-labs/current.json")
if current_path.is_file():
    try:
        current = json.loads(current_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        current = None
    if isinstance(current, dict) and current.get("status") in {"starting", "active", "finishing"}:
        lab_id = str(current.get("lab_id"))
        if lab_id not in {lab.id for lab in labs}:
            print(
                f"Lab '{lab_id}' is still in progress, and this version does not include it.\n"
                "Nothing was changed. Finish it with 'sudo lab finish', or stop it with "
                "'sudo lab abandon', then install again."
            )
            sys.exit(1)
        print(f"Lab '{lab_id}' is in progress. It will stay available after the install.")
print("Found labs: " + ", ".join(lab.id for lab in labs))
PY
)"; then
  echo "install.sh stopped before changing anything."
  echo "$CHECK_OUTPUT"
  exit 1
fi
echo "$CHECK_OUTPUT"

need_packages=()
for package in python3 acl attr lvm2 iproute2 fdisk parted cron at; do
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
cp -a "${SOURCE_DIR}/labs" "$LIB_DIR/"
find "$LIB_DIR" -name __pycache__ -type d -prune -exec rm -rf {} +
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
echo "Start a lab with: sudo lab start navigation"
