#!/usr/bin/env python3
"""Генератор numbers.txt для варианта B: 10 000 000 целых чисел, по одному в строке.
Результат одинаковый у всех (seed=2026). Запуск: python3 gen_numbers.py  (несколько секунд, ~69 МБ)
numbers.txt в репозиторий НЕ добавлять (он в .gitignore)."""
import random

N = 10_000_000
rng = random.Random(2026)
with open("numbers.txt", "w") as f:
    for start in range(0, N, 100_000):
        f.write("\n".join(str(rng.randint(0, 1_000_000)) for _ in range(100_000)))
        f.write("\n")
print("numbers.txt готов:", N, "чисел")
