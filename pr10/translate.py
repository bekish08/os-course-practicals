#!/usr/bin/env python3
"""ПР-10, вариант A. Трансляция логического адреса в физический.
Заполните функцию translate — места ___ с пометкой TODO.
Запуск: python3 translate.py refs.txt   (таблица страниц читается из pagetable.txt)"""
import sys

PAGE_SIZE = 1024                 # 1 КБ
NUM_PAGES = 16                   # адресное пространство 16 КБ


def read_pagetable(path="pagetable.txt"):
    """{номер страницы: номер кадра или None, если страница отсутствует}"""
    table = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if not parts or parts[0].startswith("#"):
                continue
            table[int(parts[0])] = None if parts[1] == "-" else int(parts[1])
    return table


def read_refs(path):
    with open(path, encoding="utf-8") as f:
        return [int(x) for x in f.read().split("\n") if x.strip() and not x.startswith("#")]


def translate(addr, table):
    """Возвращает (страница, смещение, кадр, физический_адрес, ошибка).
    Если ошибки нет — ошибка = None; если есть — кадр и физический адрес = None."""
    if not 0 <= addr < PAGE_SIZE * NUM_PAGES:
        return None, None, None, None, "адрес вне адресного пространства"
    # TODO 1: номер страницы и смещение внутри страницы
    page = addr // PAGE_SIZE
    offset = addr % PAGE_SIZE
    frame = table.get(page)
    if frame is None:
        # TODO 2: вернуть ошибку «страница отсутствует» (страничный отказ) — по образцу строки выше
        return page, offset, None, None, "страница отсутствует в памяти (страничный отказ)"
    # TODO 3: физический адрес = кадр × размер страницы + смещение
    phys = frame * PAGE_SIZE + offset
    return page, offset, frame, phys, None


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    table = read_pagetable()
    faults = 0
    print(f"{'логич.':>7} {'стр.':>5} {'смещ.':>6} {'кадр':>5} {'физич.':>7}  результат")
    for addr in read_refs(sys.argv[1]):
        page, offset, frame, phys, err = translate(addr, table)
        if err:
            faults += 1
            shown = lambda v: "-" if v is None else v
            print(f"{addr:>7} {shown(page):>5} {shown(offset):>6} {'-':>5} {'-':>7}  ОШИБКА: {err}")
        else:
            print(f"{addr:>7} {page:>5} {offset:>6} {frame:>5} {phys:>7}  ok")
    print(f"Ошибок трансляции: {faults}")


if __name__ == "__main__":
    main()
