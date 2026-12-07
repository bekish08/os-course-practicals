#!/usr/bin/env python3
"""ПР-4, вариант A. Четыре потока увеличивают общий счётчик.
Заполните только места ___ с пометкой TODO. Запуск: python3 threads_demo.py
Для шага 3 (наблюдение потоков в /proc): python3 threads_demo.py --pause"""
import os
import sys
import threading
import time

N_THREADS = 4
N_ITER = 100_000
PAUSE = "--pause" in sys.argv   # потоки «засыпают» на 30 с, чтобы успеть заглянуть в /proc

counter = 0                      # общая (глобальная) переменная — одна на все потоки


def increment(x):
    return x + 1


def worker(i):
    global counter
    for _ in range(N_ITER):
        # прочитать counter -> увеличить -> записать обратно: это ТРИ шага, а не один
        counter = increment(counter)
    if PAUSE:
        time.sleep(30)


print(f"PID процесса: {os.getpid()}")
if PAUSE:
    print(f"Во втором терминале:  grep Threads /proc/{os.getpid()}/status ;  ls /proc/{os.getpid()}/task")

threads = []
for i in range(N_THREADS):
    # TODO 1: создать поток, который выполняет функцию worker с аргументом i
    t = threading.___(target=___, args=(___,))
    threads.append(t)

# TODO 2: запустить все потоки (отдельный цикл — не ждите поток сразу после запуска!)
for t in threads:
    t.___()

# TODO 3: дождаться завершения всех потоков
for t in threads:
    t.___()

print(f"counter = {counter}, ожидалось {N_THREADS * N_ITER}")
