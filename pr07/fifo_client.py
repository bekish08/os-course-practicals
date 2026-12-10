#!/usr/bin/env python3
import os, sys, uuid

if len(sys.argv) != 2:
    raise SystemExit(f'usage: {sys.argv[0]} "2 + 3"')
root='/tmp/pr07_fifo'
client=uuid.uuid4().hex[:12]
response=f'{root}_{client}_response'
os.mkfifo(response)
try:
    with open(root+'_requests','w',encoding='utf-8') as f: f.write(f'{client}|{sys.argv[1]}\n')
    with open(response,'r',encoding='utf-8') as f: print('result:',f.read().strip())
finally:
    os.unlink(response)
