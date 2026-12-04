"""Обедающие философы: семафор ограничивает число одновременных едоков."""
from threading import Lock, Semaphore, Thread
from time import sleep
N = 5
forks = [Lock() for _ in range(N)]
room = Semaphore(N - 1)  # Не дают всем пяти удерживать по одной вилке одновременно.
def philosopher(i):
    left, right = forks[i], forks[(i + 1) % N]
    for _ in range(2):
        with room:
            with left:
                with right:
                    print(f"Философ {i} ест")
                    sleep(.01)
        print(f"Философ {i} думает")
if __name__ == "__main__":
    threads = [Thread(target=philosopher, args=(i,)) for i in range(N)]
    for thread in threads: thread.start()
    for thread in threads: thread.join()
    print("Все философы завершили два раунда")
