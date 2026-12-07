#!/usr/bin/env python3
"""Локальный «медленный» HTTP-сервер: каждый ответ задерживается на DELAY секунд,
как будто файл скачивается из интернета. Интернет не нужен.
Запуск отдельно (для варианта B):  python3 slow_server.py   -> http://127.0.0.1:8000/file/1 ... /file/20"""
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DELAY = 0.2          # секунд на один «файл»
PORT = 8000
SIZE = 50_000        # байт в одном «файле»


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        time.sleep(DELAY)                   # имитация сети: ждём, процессор свободен
        body = b"x" * SIZE
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):           # не засорять вывод
        pass


def start_in_background(port=PORT):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


URLS = [f"http://127.0.0.1:{PORT}/file/{i}" for i in range(1, 21)]

if __name__ == "__main__":
    print(f"Сервер: http://127.0.0.1:{PORT}/file/1 ... /file/20 (задержка {DELAY} с). Ctrl+C — остановить.")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
