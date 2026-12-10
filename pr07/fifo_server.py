#!/usr/bin/env python3
"""Sequential expression server over a request FIFO and per-client response FIFOs."""
import ast
import os
import signal

ROOT = '/tmp/pr07_fifo'
REQUESTS = ROOT + '_requests'
def stop(_sig, _frame):
    raise SystemExit(0)

def calc(expression):
    tree = ast.parse(expression, mode='eval')
    allowed = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant,
               ast.Add, ast.Sub, ast.Mult, ast.FloorDiv, ast.Mod, ast.USub, ast.UAdd)
    if any(not isinstance(node, allowed) for node in ast.walk(tree)):
        raise ValueError('unsupported expression')
    return eval(compile(tree, '<expr>', 'eval'), {'__builtins__': {}}, {})

signal.signal(signal.SIGTERM, stop)
for path in (REQUESTS,):
    try: os.mkfifo(path)
    except FileExistsError: pass
print(f'FIFO server ready: {REQUESTS}', flush=True)
try:
  while True:
    # Re-open after EOF so successive clients can connect.
    with open(REQUESTS, 'r', encoding='utf-8') as stream:
        for line in stream:
            try:
                client, expression = line.rstrip('\n').split('|', 1)
                result = calc(expression)
                response = f'{result}\n'
            except Exception as exc:
                client = line.split('|', 1)[0]
                response = f'ERROR: {exc}\n'
            response_path = f'{ROOT}_{client}_response'
            try:
                with open(response_path, 'w', encoding='utf-8') as out: out.write(response)
            except FileNotFoundError:
                print(f'client response FIFO missing: {response_path}', flush=True)
            else: print(f'{client}: {response.strip()}', flush=True)
except SystemExit:
    pass
finally:
    for path in (REQUESTS,):
        try: os.unlink(path)
        except FileNotFoundError: pass
