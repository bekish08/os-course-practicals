#!/usr/bin/env python3
"""ПР-8, вариант A, шаг 1. Готовая программа с взаимоблокировкой — НЕ исправлять в этом файле.
Два потока захватывают lock_a и lock_b в РАЗНОМ порядке.
Запуск: python3 deadlock.py
Как убедиться, что программа зависла: через 5 секунд faulthandler напечатает, где стоит каждый поток,
и завершит программу. В выводе у worker_1 и worker_2 указаны номера строк —
откройте файл и посмотрите, какие это строки: там поток и ждёт.
(Альтернатива: в другом терминале  py-spy dump --pid <PID>)"""
import faulthandler
import os
import sys
import threading
import time

lock_a = threading.Lock()
lock_b = threading.Lock()


def worker_1():
    with lock_a:
        print("Поток 1: захватил lock_a, жду lock_b ...")
        time.sleep(0.5)                  # даём второму потоку успеть захватить lock_b
        with lock_b:
            print("Поток 1: захватил обе блокировки")


def worker_2():
    with lock_b:
        print("Поток 2: захватил lock_b, жду lock_a ...")
        time.sleep(0.5)
        with lock_a:
            print("Поток 2: захватил обе блокировки")


print(f"PID = {os.getpid()}")
faulthandler.dump_traceback_later(5, exit=True)   # через 5 с — стеки всех потоков и выход
t1 = threading.Thread(target=worker_1, name="worker_1")
t2 = threading.Thread(target=worker_2, name="worker_2")
t1.start(); t2.start()
t1.join(); t2.join()
faulthandler.cancel_dump_traceback_later()
print("Готово — взаимоблокировки не было")
sys.exit(0)
