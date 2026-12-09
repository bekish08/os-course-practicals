#!/usr/bin/env python3
"""ПР-6, вариант A, шаг 1–2. Тот же счётчик, но С блокировкой.
Заполните место с пометкой TODO. Запуск: python3 threads_lock.py"""
import threading
import time

N_THREADS = 4
N_ITER = 100_000
counter = 0
lock = threading.Lock()                  # замок уже создан


def increment(x):
    return x + 1


def worker(i):
    global counter
    for _ in range(N_ITER):
        with lock:
            counter = increment(counter)


t0 = time.perf_counter()
threads = [threading.Thread(target=worker, args=(i,)) for i in range(N_THREADS)]
for t in threads:
    t.start()
for t in threads:
    t.join()
elapsed = time.perf_counter() - t0
print(f"С блокировкой: counter = {counter}, ожидалось {N_THREADS * N_ITER}, время {elapsed:.3f} с")
assert counter == N_THREADS * N_ITER, "Гонка не устранена: результат неверный"
