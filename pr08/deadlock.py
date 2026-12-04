"""Два порядка захвата: упорядочивание блокировок исключает цикл ожидания."""
from threading import Lock, Thread
from time import sleep
A,B=Lock(),Lock()
def worker(first,second):
    with first:
        sleep(.02)
        with second: print("оба ресурса получены")
def main():
    # Универсальное правило: брать блокировки по возрастанию id.
    locks=sorted([A,B],key=id)
    threads=[Thread(target=worker,args=(locks[0],locks[1])) for _ in range(2)]
    for t in threads: t.start()
    for t in threads: t.join()
    print("завершено без deadlock")
if __name__ == "__main__": main()
