#!/usr/bin/env bash
# Build and inspect a disposable ext4 image. Run only on a Linux VM with sudo.
set -Eeuo pipefail
if [[ $# -ne 2 ]]; then echo "Usage: sudo $0 IMAGE_FILE MOUNTPOINT" >&2; exit 2; fi
image=$(realpath -m -- "$1")
mountpoint=$(realpath -m -- "$2")
if [[ -e "$image" ]]; then echo "Refusing to overwrite existing image: $image" >&2; exit 1; fi
mkdir -p -- "$(dirname -- "$image")" "$mountpoint"
mounted=0
cleanup() {
  if [[ $mounted -eq 1 ]]; then umount -- "$mountpoint" || true; fi
}
trap cleanup EXIT

# 64 MiB image with a deliberately low inode count.
dd if=/dev/zero of="$image" bs=1M count=64 status=progress
mkfs.ext4 -F -N 1024 "$image"
mount -o loop "$image" "$mountpoint"
mounted=1
echo "Initial inode counters:"
df -i "$mountpoint"
echo "Creating empty files until the filesystem returns ENOSPC..."
i=0
while :; do
  if ! : > "$mountpoint/empty-$i" 2>/dev/null; then break; fi
  ((i+=1)) || true
done
echo "Created $i empty files before inode allocation failed."
df -h "$mountpoint"
df -i "$mountpoint"
echo "The image remains at: $image"
