#!/usr/bin/env bash
# Create a disposable 16 MiB ext4 image with only 128 inodes and fill it with empty files.
set -Eeuo pipefail
image=${1:-pr12.img}
mountpoint=${2:-/tmp/pr12_mnt}
if [[ -e "$image" ]]; then
  echo "Refusing to overwrite existing image: $image" >&2
  exit 1
fi
mkdir -p -- "$(dirname -- "$(realpath -m -- "$image")")" "$mountpoint"
mounted=0
cleanup() {
  if (( mounted )); then sudo umount -- "$mountpoint"; fi
}
trap cleanup EXIT

dd if=/dev/zero of="$image" bs=1M count=16 status=progress
mkfs.ext4 -F -N 128 -E "root_owner=$(id -u):$(id -g)" "$image"
sudo mount -o loop "$image" "$mountpoint"
mounted=1
echo "Before creating files:"
df -h "$mountpoint"
df -i "$mountpoint"
i=0
while :; do
  if ! : >"$mountpoint/empty-$i" 2>/dev/null; then break; fi
  ((i += 1)) || true
done
echo "Created $i empty files before inode exhaustion."
echo "After creating files:"
df -h "$mountpoint"
df -i "$mountpoint"
