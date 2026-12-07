#!/usr/bin/env python3
"""ПР-4, вариант A, шаг 4. Готовый пример — ничего не менять.
Скачивает 20 «файлов» с локального медленного сервера: сначала последовательно, затем в 4 потока.
Запуск: python3 download_demo.py"""
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from slow_server import URLS, start_in_background


def download(url):
    with urllib.request.urlopen(url) as r:
        return len(r.read())


server = start_in_background()

t0 = time.perf_counter()
total = sum(download(u) for u in URLS)
t_seq = time.perf_counter() - t0
print(f"Последовательно: {len(URLS)} файлов, {total} байт, {t_seq:.2f} с")

t0 = time.perf_counter()
with ThreadPoolExecutor(max_workers=4) as pool:
    total = sum(pool.map(download, URLS))
t_thr = time.perf_counter() - t0
print(f"4 потока:        {len(URLS)} файлов, {total} байт, {t_thr:.2f} с")
print(f"Ускорение: {t_seq / t_thr:.1f}×")

server.shutdown()
