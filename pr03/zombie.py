#!/usr/bin/env python3
"""ПР-3, вариант A. Готовый скрипт: создаёт процесс-зомби. Ничего не менять.
Запуск: python3 zombie.py
Пока скрипт работает (30 секунд), в ДРУГОМ терминале выполните команду, которую он напечатает."""
import os
import sys
import time

WAIT = int(sys.argv[1]) if len(sys.argv) > 1 else 30

pid = os.fork()
if pid == 0:
    os._exit(0)          # ребёнок сразу завершается
else:
    print(f"Родитель PID={os.getpid()}, ребёнок PID={pid} уже завершился, но родитель не вызвал wait()")
    print(f"Во втором терминале выполните:  ps -o pid,ppid,stat,cmd -p {pid}")
    print(f"Ждём {WAIT} с ... (в столбце STAT у ребёнка будет Z)")
    time.sleep(WAIT)
    print("Родитель завершается, НЕ вызвав wait(). Проверьте ps ещё раз: зомби должен исчезнуть —")
    print("его «усыновит» и уберёт процесс init/systemd (PID 1) или subreaper.")
