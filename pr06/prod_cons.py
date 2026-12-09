#!/usr/bin/env python3
"""ПР-6, вариант A, шаг 4. Готовый пример «производитель–потребитель» на queue.Queue. Ничего не менять.
Производитель кладёт 20 задач быстро, потребитель обрабатывает медленно. Очередь вмещает только 5.
Запуск: python3 prod_cons.py   — следите, когда производитель «застревает» на put()."""
import queue
import threading
import time

q = queue.Queue(maxsize=5)               # ограниченный размер!
N_ITEMS = 20
STOP = None                              # специальный элемент «работа окончена»
t0 = time.perf_counter()


def now():
    return f"{time.perf_counter() - t0:5.2f} с"


def producer():
    for i in range(1, N_ITEMS + 1):
        print(f"[{now()}] производитель: кладу задачу {i:2d} (в очереди {q.qsize()})")
        q.put(i)                         # если очередь полна — поток ЖДЁТ здесь
    q.put(STOP)
    print(f"[{now()}] производитель: всё положил")


def consumer():
    done = 0
    while True:
        item = q.get()                   # если очередь пуста — поток ЖДЁТ здесь
        if item is STOP:
            break
        time.sleep(0.1)                  # медленная обработка
        done += 1
        print(f"[{now()}]     потребитель: обработал задачу {item:2d}")
    print(f"[{now()}]     потребитель: обработано {done} задач")


threads = [threading.Thread(target=producer), threading.Thread(target=consumer)]
for t in threads:
    t.start()
for t in threads:
    t.join()
