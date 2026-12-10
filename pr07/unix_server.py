#!/usr/bin/env python3
"""Fork-per-connection calculator over a Unix domain stream socket."""
import ast, os, signal, socket

SOCKET='/tmp/pr07_calc.sock'

def calc(expression):
    tree=ast.parse(expression,mode='eval')
    allowed=(ast.Expression,ast.BinOp,ast.UnaryOp,ast.Constant,ast.Add,ast.Sub,ast.Mult,ast.FloorDiv,ast.Mod,ast.USub,ast.UAdd)
    if any(not isinstance(n,allowed) for n in ast.walk(tree)): raise ValueError('unsupported expression')
    return eval(compile(tree,'<expr>','eval'),{'__builtins__':{}},{})

try: os.unlink(SOCKET)
except FileNotFoundError: pass
server=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
server.bind(SOCKET); server.listen(16)
print(f'Unix socket server ready: {SOCKET}',flush=True)
def reap_children(_sig,_frame):
    while True:
        try: pid,_=os.waitpid(-1,os.WNOHANG)
        except ChildProcessError: return
        if pid==0: return
signal.signal(signal.SIGCHLD,reap_children)
def stop(_sig,_frame):
    server.close()
    try: os.unlink(SOCKET)
    except FileNotFoundError: pass
    raise SystemExit(0)
signal.signal(signal.SIGTERM,stop)
try:
    while True:
        conn,_=server.accept()
        pid=os.fork()
        if pid==0:
            server.close()
            with conn:
                try:
                    expr=conn.recv(4096).decode().strip()
                    conn.sendall((str(calc(expr))+'\n').encode())
                except Exception as exc: conn.sendall((f'ERROR: {exc}\n').encode())
            os._exit(0)
        conn.close()
        try: os.waitpid(-1,os.WNOHANG)
        except ChildProcessError: pass
except (SystemExit,OSError):
    pass
finally:
    server.close()
    try: os.unlink(SOCKET)
    except FileNotFoundError: pass
