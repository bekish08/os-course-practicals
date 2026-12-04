"""Сравнение стоимости обычной операции Python и системного вызова write."""
import os, statistics, time
N = 1000

def median_ns(fn):
    samples=[]
    for _ in range(7):
        start=time.perf_counter_ns()
        for _ in range(N): fn()
        samples.append((time.perf_counter_ns()-start)/N)
    return statistics.median(samples)

plain = median_ns(lambda: 1 + 1)
fd = os.open(os.devnull, os.O_WRONLY)
try:
    syscall = median_ns(lambda: os.write(fd, b"x"))
finally:
    os.close(fd)
print(f"Обычная операция Python: {plain:.0f} нс/операция")
print(f"os.write(/dev/null):     {syscall:.0f} нс/вызов")
print("Это учебное измерение: результат зависит от ОС, нагрузки и оборудования.")
