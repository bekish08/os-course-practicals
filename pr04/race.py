"""Демонстрация гонки и исправления мьютексом."""
import threading
N = 100_000
counter = 0
lock = threading.Lock()

def increment(use_lock):
    global counter
    for _ in range(N):
        if use_lock:
            with lock: counter += 1
        else:
            value = counter
            value += 1
            counter = value

def run(use_lock):
    global counter
    counter = 0
    threads=[threading.Thread(target=increment, args=(use_lock,)) for _ in range(4)]
    for t in threads: t.start()
    for t in threads: t.join()
    print(f"{'с мьютексом' if use_lock else 'без мьютекса'}: {counter} (ожидалось {4*N})")
if __name__ == "__main__":
    run(False)
    run(True)
