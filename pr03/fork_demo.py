#!/usr/bin/env python3
"""ПР-3, вариант A. Создание процесса через fork и ожидание его завершения.
Заполните только места ___ с пометкой TODO. Запуск: python3 fork_demo.py"""
import os

print(f"До fork: PID={os.getpid()}")

# TODO 1: создать дочерний процесс (функция модуля os)
pid = os.___()

if pid == 0:
    # Эта ветка выполняется в РЕБЁНКЕ: fork вернул ему 0
    # TODO 2: вывести PID ребёнка и PID его родителя (функция модуля os)
    print(f"Я ребёнок, PID={os.getpid()}, PPID={os.___()}")
    os._exit(7)          # ребёнок завершается с кодом 7 и дальше не идёт
else:
    # Эта ветка выполняется в РОДИТЕЛЕ: fork вернул ему PID ребёнка
    print(f"Я родитель, PID={os.getpid()}, мой ребёнок PID={pid}")
    # TODO 3: дождаться завершения ребёнка (функция модуля os без аргументов)
    child, status = os.___()
    print(f"Ребёнок {child} завершился с кодом {os.waitstatus_to_exitcode(status)}")
