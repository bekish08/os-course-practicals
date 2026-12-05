#!/usr/bin/env bash
# Incremental backup and restore. Usage:
#   bash backup.sh backup  SOURCE_DIR BACKUP_DIR
#   bash backup.sh restore BACKUP_DIR SOURCE_DIR
set -Eeuo pipefail

usage() {
  echo "Usage: $0 backup SOURCE_DIR BACKUP_DIR | restore BACKUP_DIR SOURCE_DIR" >&2
  exit 1
}
[[ $# -eq 3 ]] || usage
mode=$1
first=$2
second=$3

same_metadata() {
  [[ -e "$1" || -L "$1" ]] && [[ -e "$2" || -L "$2" ]] || return 1
  [[ "$(stat -c '%a:%u:%g:%y' -- "$1")" == "$(stat -c '%a:%u:%g:%y' -- "$2")" ]]
}

same_content() {
  if [[ -L "$1" || -L "$2" ]]; then
    [[ -L "$1" && -L "$2" ]] && [[ "$(readlink -- "$1")" == "$(readlink -- "$2")" ]]
  elif [[ -f "$1" && -f "$2" ]]; then
    cmp -s -- "$1" "$2"
  elif [[ -d "$1" && -d "$2" ]]; then
    return 0
  else
    return 1
  fi
}

copy_one() {
  local from=$1 to=$2 rel=$3 log=$4 backup_old=${5:-0}
  local changed=0 tmp old
  if [[ -e "$to" || -L "$to" ]]; then
    if ! same_content "$from" "$to" || ! same_metadata "$from" "$to"; then changed=1; fi
  else
    changed=1
  fi

  if [[ -d "$from" && ! -L "$from" ]]; then
    mkdir -p -- "$to"
    if ! same_metadata "$from" "$to"; then
      chmod --reference="$from" -- "$to"
      touch -r "$from" -- "$to"
      changed=1
    fi
    (( changed )) && printf '[%s] %s %s\n' "$(date -Is)" "$mode" "$rel" >>"$log"
    return
  fi

  if (( ! changed )); then return; fi
  mkdir -p -- "$(dirname -- "$to")"
  if [[ "$backup_old" == 1 && ( -e "$to" || -L "$to" ) ]]; then
    old="$to.before_restore"
    n=1
    while [[ -e "$old" || -L "$old" ]]; do old="$to.before_restore.$n"; ((n+=1)); done
    cp -a -- "$to" "$old"
  fi
  tmp="$to.tmp.$$"
  rm -f -- "$tmp"
  cp -a -- "$from" "$tmp"
  mv -f -- "$tmp" "$to"
  printf '[%s] %s %s\n' "$(date -Is)" "$mode" "$rel" >>"$log"
}

if [[ "$mode" == backup ]]; then
  [[ -d "$first" ]] || { echo "Source directory not found: $first" >&2; exit 1; }
  src=$(realpath -- "$first")
  dst=$(realpath -m -- "$second")
  [[ "$src" != "$dst" ]] || { echo "Source and backup must differ" >&2; exit 1; }
  case "$dst/" in "$src/"*) echo "Backup cannot be inside source" >&2; exit 1;; esac
  mkdir -p -- "$dst"
  log="$dst/.backup.log"
  while IFS= read -r -d '' path; do
    rel=${path#"$src"/}
    [[ "$rel" == .backup.log ]] && continue
    copy_one "$path" "$dst/$rel" "$rel" "$log"
  done < <(find "$src" -depth -mindepth 1 -print0)
elif [[ "$mode" == restore ]]; then
  [[ -d "$first" ]] || { echo "Backup directory not found: $first" >&2; exit 1; }
  src=$(realpath -- "$first")
  dst=$(realpath -m -- "$second")
  [[ "$src" != "$dst" ]] || { echo "Backup and restore destination must differ" >&2; exit 1; }
  mkdir -p -- "$dst"
  log="$src/.backup.log"
  touch "$log"
  while IFS= read -r -d '' path; do
    rel=${path#"$src"/}
    [[ "$rel" == .backup.log ]] && continue
    copy_one "$path" "$dst/$rel" "$rel" "$log" 1
  done < <(find "$src" -depth -mindepth 1 ! -name .backup.log -print0)
else
  usage
fi
