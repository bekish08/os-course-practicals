#!/usr/bin/env bash
# Count ERROR log lines in every data/*.log file.
set -euo pipefail
DATA_DIR="${1:-data}"
total=0
max_count=-1
max_file=""
update_max() {
    if (( $2 > max_count )); then
        max_count=$2
        max_file=$1
    fi
}
shopt -s nullglob
files=("$DATA_DIR"/*.log)
if (( ${#files[@]} == 0 )); then
    echo "No .log files in $DATA_DIR" >&2
    exit 1
fi
for f in "${files[@]}"; do
    count=$(grep -c "ERROR" "$f" || true)
    total=$((total + count))
    update_max "$f" "$count"
    printf "%-14s %5d\n" "${f##*/}" "$count"
done
echo "-------------------------"
echo "Всего строк ERROR: $total"
echo "Больше всего ошибок: $max_file ($max_count)"
