#!/usr/bin/env python3
"""ПР-7, вариант A, шаг 1. Канал (pipe) между родителем и ребёнком.
Заполните места ___ с пометкой TODO. Запуск: python3 pipe_demo.py"""
import os

r, w = os.pipe()

pid = os.fork()
if pid == 0:
    # ---- РЕБЁНОК: пишет в канал ----
    # TODO 2: закрыть неиспользуемый конец — ребёнок НЕ читает
    os.close(r)
    message = f"Привет от ребёнка, PID={os.getpid()}\n"
    os.write(w, message.encode("utf-8"))
    os.close(w)                          # закончил писать — закрыл свой конец
    os._exit(0)
else:
    # ---- РОДИТЕЛЬ: читает из канала ----
    # TODO 3: закрыть неиспользуемый конец — родитель НЕ пишет.
    #         Если забыть, read ниже никогда не получит конец данных (EOF) и программа зависнет.
    os.close(w)
    data = b""
    while True:
        chunk = os.read(r, 1024)         # пустой chunk = EOF: все пишущие концы закрыты
        if not chunk:
            break
        data += chunk
    os.close(r)
    os.waitpid(pid, 0)                   # убрать ребёнка, чтобы не остался зомби
    print(f"Родитель PID={os.getpid()} получил: {data.decode('utf-8').strip()}")
