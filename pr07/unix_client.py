#!/usr/bin/env python3
import socket,sys
if len(sys.argv)!=2: raise SystemExit(f'usage: {sys.argv[0]} "2 + 3"')
with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
    sock.connect('/tmp/pr07_calc.sock'); sock.sendall((sys.argv[1]+'\n').encode())
    print('result:',sock.recv(4096).decode().strip())
