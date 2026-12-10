#!/usr/bin/env python3
"""ПР-7, вариант A, шаг 4. Конвейер «ls | grep py» средствами subprocess.
Заполните места ___ с пометкой TODO. Запуск: python3 pipeline.py
Сравните вывод с командой  ls | grep py  в терминале."""
import subprocess

# Первый процесс: ls. Его стандартный вывод направляем в канал.
# TODO 1: какой аргумент сделает stdout каналом (pipe)?
ls = subprocess.Popen(["ls"], stdout=subprocess.PIPE)

# Второй процесс: grep py. Его вход — выход первого.
# TODO 2: что передать в stdin, чтобы grep читал вывод ls?
grep = subprocess.Popen(["grep", "py"], stdin=ls.stdout, stdout=subprocess.PIPE, text=True)

ls.stdout.close()        # родитель закрывает свою копию конца канала (как в pipe_demo.py)
out, _ = grep.communicate()
ls.wait()
print(out, end="")
print(f"Коды возврата: ls={ls.returncode}, grep={grep.returncode}")
