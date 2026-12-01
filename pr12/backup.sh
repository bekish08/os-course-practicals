#!/usr/bin/env bash
# Incremental backup with archive metadata and a plain-text operation log.
set -Eeuo pipefail

usage() {
  echo "Usage: $0 backup SOURCE_DIR BACKUP_DIR | restore BACKUP_DIR DEST_DIR" >&2
  exit 2
}
[[ $# -eq 3 ]] || usage
mode=$1
source_dir=$2
backup_dir=$3

case "$mode" in
  backup)
    [[ -d "$source_dir" ]] || { echo "Source directory not found: $source_dir" >&2; exit 1; }
    mkdir -p -- "$backup_dir"
    log="$backup_dir/backup.log"
    stamp=$(date -Is)
    # rsync -a copies only changed files and preserves permissions/timestamps/symlinks.
    # --itemize-changes gives an auditable record; --delete is deliberately omitted.
    tmp=$(mktemp)
    trap 'rm -f -- "$tmp"' EXIT
    rsync -a --itemize-changes -- "$source_dir"/ "$backup_dir"/ >"$tmp"
    { printf '[%s] backup %s -> %s\n' "$stamp" "$source_dir" "$backup_dir"; cat "$tmp"; } >>"$log"
    echo "Backup complete. Log: $log"
    ;;
  restore)
    [[ -d "$source_dir" ]] || { echo "Backup directory not found: $source_dir" >&2; exit 1; }
    mkdir -p -- "$backup_dir"
    rsync -a -- "$source_dir"/ "$backup_dir"/
    echo "Restore complete: $source_dir -> $backup_dir"
    ;;
  *) usage ;;
esac
