#!/usr/bin/env python3
"""ПР-5. Дискретный симулятор алгоритмов планирования CPU.

Запуск:  python3 sched.py --algo fcfs set1.txt
         python3 sched.py --algo sjf  set1.txt
         python3 sched.py --algo rr --quantum 3 set1.txt

Соглашения (из методички):
- при равном критерии первым идёт процесс, прибывший раньше, при равном прибытии — с меньшим номером PID;
- в RR процесс, прибывший в момент t, ставится в очередь РАНЬШЕ процесса, вытесненного в тот же момент t.
"""
import argparse
from collections import deque
from dataclasses import dataclass


@dataclass
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int

    @property
    def num(self):                      # номер PID как число: "P10" -> 10 (для сравнения при равенстве)
        return int(self.pid[1:])


def read_processes(path):
    """Читает файл: строки «PID arrival burst priority», строки с # пропускаются."""
    procs = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            pid, arrival, burst, priority = line.split()
            procs.append(Process(pid, int(arrival), int(burst), int(priority)))
    return procs


# Результат любого алгоритма — список интервалов (pid, start, end): процесс pid работал с start до end.
# Если CPU простаивает, интервал не добавляется.

def fcfs(procs):
    """Первым пришёл — первым обслужен (готово, используйте как образец)."""
    intervals = []
    time = 0
    for p in sorted(procs, key=lambda p: (p.arrival, p.num)):
        if time < p.arrival:           # CPU простаивает до прибытия процесса
            time = p.arrival
        intervals.append((p.pid, time, time + p.burst))
        time += p.burst
    return intervals


def sjf(procs):
    """Кратчайшая задача первой, НЕвытесняющий вариант."""
    intervals = []
    time = 0
    waiting = sorted(procs, key=lambda p: (p.arrival, p.num))   # ещё не выполненные
    while waiting:
        ready = [p for p in waiting if p.arrival <= time]        # уже прибывшие
        if not ready:                                            # никого нет — ждём ближайшего
            time = waiting[0].arrival
            continue
        p = min(ready, key=lambda p: (p.burst, p.arrival, p.num))
        intervals.append((p.pid, time, time + p.burst))
        time += p.burst
        waiting.remove(p)
    return intervals


def rr(procs, quantum):
    """Карусель (Round Robin) с квантом quantum."""
    intervals = []
    time = 0
    pending = deque(sorted(procs, key=lambda p: (p.arrival, p.num)))  # ещё не прибывшие
    remaining = {p.pid: p.burst for p in procs}                       # сколько осталось каждому
    queue = deque()                                                   # очередь готовых

    def admit(until):
        """Поставить в очередь всех, кто прибыл к моменту until включительно."""
        while pending and pending[0].arrival <= until:
            queue.append(pending.popleft())

    admit(time)
    while queue or pending:
        if not queue:                       # CPU простаивает до следующего прибытия
            time = pending[0].arrival
            admit(time)
            continue
        p = queue.popleft()
        run = min(quantum, remaining[p.pid])
        intervals.append((p.pid, time, time + run))
        time += run
        remaining[p.pid] -= run
        admit(time)                         # сначала — прибывшие к этому моменту (соглашение!)
        if remaining[p.pid] > 0:
            queue.append(p)
    return intervals


def _append_tick(intervals, pid, time):
    if intervals and intervals[-1][0] == pid and intervals[-1][2] == time:
        old_pid, start, _end = intervals[-1]
        intervals[-1] = (old_pid, start, time + 1)
    else:
        intervals.append((pid, time, time + 1))


def srtf(procs):
    """Preemptive shortest-remaining-time-first, simulated one time unit at a time."""
    remaining = {p.pid: p.burst for p in procs}
    intervals = []
    time = min((p.arrival for p in procs), default=0)
    while any(value > 0 for value in remaining.values()):
        ready = [p for p in procs if p.arrival <= time and remaining[p.pid] > 0]
        if not ready:
            time = min(p.arrival for p in procs if remaining[p.pid] > 0)
            continue
        p = min(ready, key=lambda p: (remaining[p.pid], p.arrival, p.num))
        _append_tick(intervals, p.pid, time)
        remaining[p.pid] -= 1
        time += 1
    return intervals


def mlfq(procs, quanta=(2, 4, 8), boost=20):
    """Three-level MLFQ: higher-priority arrivals preempt; exhausted quantum demotes."""
    pending = deque(sorted(procs, key=lambda p: (p.arrival, p.num)))
    ready = [deque(), deque(), deque()]
    level = {p.pid: 0 for p in procs}
    used = {p.pid: 0 for p in procs}
    remaining = {p.pid: p.burst for p in procs}
    intervals = []
    time = min((p.arrival for p in procs), default=0)
    current = None
    while pending or any(ready) or current is not None:
        while pending and pending[0].arrival <= time:
            ready[0].append(pending.popleft().pid)
        if boost > 0 and time > 0 and time % boost == 0:
            active = ([current] if current is not None else [])
            for q in ready:
                active.extend(q)
            for q in ready:
                q.clear()
            current = None
            for pid in active:
                level[pid] = 0
                used[pid] = 0
                ready[0].append(pid)
        if current is not None and any(ready[i] for i in range(level[current])):
            ready[level[current]].appendleft(current)
            current = None
        if current is None:
            for i, q in enumerate(ready):
                if q:
                    current = q.popleft()
                    level[current] = i
                    break
        if current is None:
            if pending:
                time = pending[0].arrival
                continue
            break
        _append_tick(intervals, current, time)
        remaining[current] -= 1
        used[current] += 1
        time += 1
        if remaining[current] == 0:
            current = None
        elif used[current] >= quanta[level[current]]:
            level[current] = min(len(quanta) - 1, level[current] + 1)
            used[current] = 0
            ready[level[current]].append(current)
            current = None
    return intervals


def metrics(procs, intervals):
    """Ожидание = оборот − burst; оборот = завершение − прибытие."""
    finish = {}
    for pid, _start, end in intervals:
        finish[pid] = max(finish.get(pid, 0), end)
    rows = []
    for p in procs:
        turnaround = finish[p.pid] - p.arrival
        rows.append((p.pid, turnaround - p.burst, turnaround))
    n = len(rows)
    avg_wait = sum(r[1] for r in rows) / n
    avg_turn = sum(r[2] for r in rows) / n
    return rows, avg_wait, avg_turn


def gantt(intervals):
    """Текстовая диаграмма Ганта: | P1 0-8 | P2 8-12 | ..."""
    return "| " + " | ".join(f"{pid} {s}-{e}" for pid, s, e in intervals) + " |"


def main():
    ap = argparse.ArgumentParser(description="Симулятор планирования CPU (ПР-5)")
    ap.add_argument("--algo", choices=["fcfs", "sjf", "srtf", "rr", "mlfq"], required=True)
    ap.add_argument("--quantum", type=int, default=3)
    ap.add_argument("--boost", type=int, default=20)
    ap.add_argument("file")
    args = ap.parse_args()

    procs = read_processes(args.file)
    if args.algo == "fcfs":
        intervals = fcfs(procs)
    elif args.algo == "sjf":
        intervals = sjf(procs)
    elif args.algo == "srtf":
        intervals = srtf(procs)
    elif args.algo == "mlfq":
        intervals = mlfq(procs, boost=args.boost)
    elif args.algo == "rr":
        if args.quantum <= 0: ap.error("--quantum must be positive")
        intervals = rr(procs, args.quantum)

    rows, avg_wait, avg_turn = metrics(procs, intervals)
    title = args.algo.upper() + (f" (q = {args.quantum})" if args.algo == "rr" else "")
    print(f"{title}, файл {args.file}")
    print(gantt(intervals))
    print(f"{'PID':<5}{'ожидание':>10}{'оборот':>10}")
    for pid, w, t in rows:
        print(f"{pid:<5}{w:>10}{t:>10}")
    print(f"Среднее ожидание: {avg_wait:.2f}   Средний оборот: {avg_turn:.2f}")


if __name__ == "__main__":
    main()
