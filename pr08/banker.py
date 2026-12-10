#!/usr/bin/env python3
"""ПР-8, вариант A, шаг 3–4. Алгоритм банкира.
Заполните места ___ с пометкой TODO (функции need и is_safe).
Запуск:  python3 banker.py bank1.txt
         python3 banker.py bank2.txt
         python3 banker.py bank1.txt --request P1 1 0 2"""
import sys


def read_state(path):
    """Возвращает (available, names, allocation, maximum)."""
    available, names, allocation, maximum = None, [], [], []
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if not parts or parts[0].startswith("#"):
                continue
            if parts[0] == "available":
                available = [int(x) for x in parts[1:]]
                continue
            m = len(available)
            nums = [int(x) for x in parts[1:]]
            names.append(parts[0])
            allocation.append(nums[:m])
            maximum.append(nums[m:])
    return available, names, allocation, maximum


def need(allocation, maximum):
    """Need[i][j] = Max[i][j] − Allocation[i][j]."""
    return [[m - a for a, m in zip(alloc, maximum_row)]
            for alloc, maximum_row in zip(allocation, maximum)]


def is_safe(available, names, allocation, maximum):
    """Проверка безопасности. Возвращает (True, последовательность) или (False, [])."""
    nd = need(allocation, maximum)
    work = list(available)
    finish = [False] * len(names)
    sequence = []
    progress = True
    while progress:                       # проходы по процессам P0 … Pn−1, пока кто-то завершается
        progress = False
        for i in range(len(names)):
            # TODO 2: процесс i ещё не завершён и ВСЕ его Need[i][j] <= Work[j]?
            if not finish[i] and all(n <= w for n, w in zip(nd[i], work)):
                # TODO 3: «процесс завершился и вернул ресурсы»: Work += Allocation[i]
                work = [w + a for w, a in zip(work, allocation[i])]
                finish[i] = True
                sequence.append(names[i])
                progress = True
    if all(finish):
        return True, sequence
    return False, []


def request(available, names, allocation, maximum, pid, vector):
    """Готовая функция: можно ли выдать процессу pid ресурсы vector? Ничего не менять."""
    i = names.index(pid)
    nd = need(allocation, maximum)
    if any(r > n for r, n in zip(vector, nd[i])):
        return False, "ошибка: запрос больше заявленного максимума (Need)"
    if any(r > a for r, a in zip(vector, available)):
        return False, "процесс должен ждать: ресурсов сейчас нет"
    # пробно выдаём и проверяем безопасность
    new_avail = [a - r for a, r in zip(available, vector)]
    new_alloc = [row[:] for row in allocation]
    new_alloc[i] = [a + r for a, r in zip(new_alloc[i], vector)]
    safe, seq = is_safe(new_avail, names, new_alloc, maximum)
    if safe:
        return True, "запрос выполнен, состояние безопасно: " + ", ".join(seq)
    return False, "запрос отклонён: состояние стало бы небезопасным (откат)"


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    available, names, allocation, maximum = read_state(sys.argv[1])
    if "--interactive" in sys.argv:
        print("Вводите запрос: PID A B C (exit — выход)")
        for line in sys.stdin:
            text = line.strip()
            if text.lower() in {"exit", "quit"}: break
            parts = text.split()
            if len(parts) != len(available) + 1 or parts[0] not in names:
                print("Формат: PID " + " ".join(f"R{i}" for i in range(len(available))))
                continue
            pid, vector = parts[0], [int(x) for x in parts[1:]]
            ok, msg = request(available, names, allocation, maximum, pid, vector)
            print(msg)
            if ok:
                i = names.index(pid)
                available = [a-r for a, r in zip(available, vector)]
                allocation[i] = [a+r for a, r in zip(allocation[i], vector)]
                print("Новое безопасное состояние:", ", ".join(is_safe(available, names, allocation, maximum)[1]))
        return
    print("Need:")
    for n, row in zip(names, need(allocation, maximum)):
        print(f"  {n}: {row}")
    if "--request" in sys.argv:
        k = sys.argv.index("--request")
        pid = sys.argv[k + 1]
        vector = [int(x) for x in sys.argv[k + 2:]]
        ok, msg = request(available, names, allocation, maximum, pid, vector)
        print(f"Запрос {pid} {tuple(vector)}: {msg}")
        return
    safe, seq = is_safe(available, names, allocation, maximum)
    print("SAFE: " + ", ".join(seq) if safe else "UNSAFE")


if __name__ == "__main__":
    main()
