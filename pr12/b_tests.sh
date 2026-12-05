#!/usr/bin/env bash
# Самопроверка backup.sh и dedup.py. Запуск из корня репозитория: bash tests/b_tests.sh
source "$(dirname "$(realpath "$0")")/show.sh"
HERE=$(realpath "$(dirname "$(realpath "$0")")/..")
rm -rf /tmp/pr12_b && mkdir -p /tmp/pr12_b && cd /tmp/pr12_b
cp "$HERE/backup.sh" "$HERE/dedup.py" .

echo "## backup"
run 'mkdir -p src/sub; echo "один" > src/a.txt; echo "два" > src/sub/b.txt; chmod 600 src/sub/b.txt'
run 'bash backup.sh backup src bak'
run 'bash backup.sh backup src bak'
sleep 1
run 'echo "изменено" >> src/a.txt'
run 'bash backup.sh backup src bak'
run 'bash backup.sh backup src/ bak'
run 'stat -c "%a %n" src/sub/b.txt bak/sub/b.txt'
run 'cut -d" " -f3- bak/.backup.log'
run 'bash backup.sh backup src src/bak'
echo
echo "## restore"
run 'echo "ИСПОРЧЕНО" > src/a.txt; rm src/sub/b.txt'
run 'bash backup.sh restore bak src'
run 'cat src/a.txt src/sub/b.txt'
run 'cat src/a.txt.before_restore'
echo
echo "## dedup"
run 'mkdir dup; head -c 100000 /dev/urandom > dup/photo1.jpg'
run 'cp dup/photo1.jpg dup/photo1_copy.jpg; cp dup/photo1.jpg dup/photo1_copy2.jpg'
run 'echo "уникальный" > dup/note.txt; touch dup/empty1 dup/empty2'
run 'du -sb dup'
run 'python3 dedup.py dup'
run 'ls -li dup'
run 'du -sb dup'
run 'python3 dedup.py dup'
