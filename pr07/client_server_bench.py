#!/usr/bin/env python3
"""Time 50 sequential one-line requests over the supplied FIFO and Unix servers."""
import os,signal,socket,subprocess,sys,time,uuid

ROOT='/tmp/pr07_fifo'
def run_fifo():
    server=subprocess.Popen([sys.executable,'fifo_server.py'],stdout=subprocess.DEVNULL)
    while not os.path.exists(ROOT+'_requests'): time.sleep(.01)
    lat=[]
    try:
        for i in range(50):
            client=f'bench_{os.getpid()}_{i}'
            path=f'{ROOT}_{client}_response'
            os.mkfifo(path)
            t=time.perf_counter()
            with open(ROOT+'_requests','w') as req: req.write(f'{client}|20 + 22\n')
            with open(path) as response: result=response.read().strip()
            lat.append(time.perf_counter()-t); os.unlink(path)
            assert result=='42'
    finally:
        server.send_signal(signal.SIGTERM); server.wait(timeout=3)
    return sum(lat)/len(lat)

def run_socket():
    server=subprocess.Popen([sys.executable,'unix_server.py'],stdout=subprocess.DEVNULL)
    while not os.path.exists('/tmp/pr07_calc.sock'): time.sleep(.01)
    lat=[]
    try:
        for _ in range(50):
            t=time.perf_counter()
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as client:
                client.connect('/tmp/pr07_calc.sock'); client.sendall(b'20 + 22\n')
                result=client.recv(128).decode().strip()
            lat.append(time.perf_counter()-t); assert result=='42'
    finally:
        server.send_signal(signal.SIGTERM); server.wait(timeout=3)
    return sum(lat)/len(lat)

if __name__=='__main__':
    fifo=run_fifo(); sock=run_socket()
    print(f'FIFO: requests=50, payload/request=8 bytes, mean request/response={fifo*1000:.3f} ms')
    print(f'Unix socket: requests=50, payload/request=8 bytes, mean request/response={sock*1000:.3f} ms')
