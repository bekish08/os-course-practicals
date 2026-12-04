"""Pipe и передача сообщения между процессами через shared memory."""
import subprocess, sys
from multiprocessing import shared_memory

def pipe_demo():
    child = "import sys; sys.stdout.buffer.write('сообщение через pipe\\n'.encode('utf-8'))"
    result = subprocess.run([sys.executable, "-c", child], capture_output=True, text=False, check=True)
    print("pipe:", result.stdout.decode("utf-8").strip())

def shared_memory_demo():
    shm = shared_memory.SharedMemory(create=True, size=64)
    try:
        child = "from multiprocessing import shared_memory; import sys; s=shared_memory.SharedMemory(name=sys.argv[1]); s.buf[:5]=b'hello'; s.close()"
        subprocess.run([sys.executable, "-c", child, shm.name], check=True)
        print("shared memory:", bytes(shm.buf[:5]).decode())
    finally:
        shm.close()
        shm.unlink()

if __name__ == "__main__":
    pipe_demo()
    shared_memory_demo()
