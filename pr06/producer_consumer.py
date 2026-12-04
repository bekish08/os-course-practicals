"""Ограниченный буфер: Condition защищает буфер и ожидание условия."""
from collections import deque
from threading import Condition, Thread
from time import sleep
CAPACITY=3; ITEMS=10
buffer=deque(); condition=Condition()
def producer():
    for item in range(ITEMS):
        with condition:
            while len(buffer)>=CAPACITY: condition.wait()
            buffer.append(item); print("произведено",item); condition.notify_all()
        sleep(.02)
    with condition:
        buffer.append(None); condition.notify_all()
def consumer():
    while True:
        with condition:
            while not buffer: condition.wait()
            item=buffer.popleft(); condition.notify_all()
        if item is None: break
        print("потреблено",item); sleep(.04)
if __name__ == "__main__":
    p=Thread(target=producer); c=Thread(target=consumer)
    p.start(); c.start(); p.join(); c.join()
