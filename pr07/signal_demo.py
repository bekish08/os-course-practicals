#!/usr/bin/env python3
"""ПР-7, вариант A, шаг 3. Готовый пример — ничего не менять.
Процесс перехватывает SIGINT и печатает сообщение вместо завершения.
Запуск: python3 signal_demo.py
  - нажмите Ctrl+C — это отправляет SIGINT;
  - из другого терминала: kill -INT <PID>;
  - завершить: kill -TERM <PID>  (или нажать Ctrl+C три раза)."""
import os
import signal
import time

count = 0


def on_sigint(signum, frame):
    global count
    count += 1
    print(f"\nПолучен сигнал {signal.Signals(signum).name} ({signum}) — #{count}. Не завершаюсь!")
    if count >= 3:
        print("Третий SIGINT — выхожу.")
        raise SystemExit(0)


signal.signal(signal.SIGINT, on_sigint)
print(f"PID = {os.getpid()}. Ctrl+C или «kill -INT {os.getpid()}» из другого терминала.")
while True:
    time.sleep(1)
