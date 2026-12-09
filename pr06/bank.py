#!/usr/bin/env python3
"""ПР-6, вариант A, шаг 3. «Банк»: два потока переводят деньги между счетами.
Сумма всех счетов не должна меняться — это ИНВАРИАНТ, его проверяет assert в конце.
Задание: найти, где нужна блокировка, и добавить её (места с пометкой TODO).
Запуск: python3 bank.py"""
import random
import threading

N_ACCOUNTS = 5
START_BALANCE = 1000
N_TRANSFERS = 100_000

accounts = [START_BALANCE] * N_ACCOUNTS
TOTAL = sum(accounts)                    # 5000 — должно сохраниться

lock = threading.Lock()


def read_balance(i):
    return accounts[i]


def write_balance(i, value):
    accounts[i] = value


def transfer(src, dst, amount):
    """Перевести amount со счёта src на счёт dst."""
    # Перевод — одна транзакция: снимок обоих балансов и обе записи защищены вместе.
    with lock:
        a = read_balance(src)
        b = read_balance(dst)
        write_balance(src, a - amount)
        write_balance(dst, b + amount)


def clerk(seed):
    rng = random.Random(seed)
    for _ in range(N_TRANSFERS):
        src, dst = rng.sample(range(N_ACCOUNTS), 2)
        transfer(src, dst, rng.randint(1, 10))


threads = [threading.Thread(target=clerk, args=(s,)) for s in (1, 2)]
for t in threads:
    t.start()
for t in threads:
    t.join()

print("Счета:", accounts)
print(f"Сумма: {sum(accounts)}, должна быть {TOTAL}")
assert sum(accounts) == TOTAL, "Инвариант нарушен: деньги появились или исчезли!"
print("Инвариант выполнен")
