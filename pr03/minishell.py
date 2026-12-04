"""Мини-оболочка: запуск программ, cd, exit; команды разбираются через shlex."""
import os, shlex, subprocess

def main():
    while True:
        try: line = input(f"{os.getcwd()} $ ")
        except EOFError: print(); return
        try: args = shlex.split(line)
        except ValueError as exc: print(f"ошибка разбора: {exc}"); continue
        if not args: continue
        if args[0] == "exit": return
        if args[0] == "cd":
            try: os.chdir(args[1] if len(args)>1 else os.path.expanduser("~"))
            except (IndexError, OSError) as exc: print(f"cd: {exc}")
            continue
        try:
            # subprocess запускает дочерний процесс и ждёт его завершения.
            subprocess.run(args, check=False)
        except FileNotFoundError: print(f"команда не найдена: {args[0]}")
        except PermissionError: print(f"нет права на запуск: {args[0]}")
if __name__ == "__main__": main()
