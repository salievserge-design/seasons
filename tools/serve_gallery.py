#!/usr/bin/env python3
"""Статический сервер для галереи с поддержкой Range (докачка/возобновление загрузки).

Стандартный http.server игнорирует Range: большой ZIP через превью обрывается
и браузер не может продолжить загрузку. Здесь Range реализован корректно.
"""
import os, sys, mimetypes, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "seasons_output")
PORT = int(sys.argv[2] if len(sys.argv) > 2 else 8000)
mimetypes.add_type("image/jpeg", ".jpg")
mimetypes.add_type("text/html", ".html")


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def translate(self):
        p = urllib.parse.unquote(self.path.split("?")[0])
        p = os.path.normpath(os.path.join(ROOT, p.lstrip("/")))
        if not p.startswith(ROOT):
            return None
        if os.path.isdir(p):
            p = os.path.join(p, "index.html")
        return p

    def do_GET(self, head=False):
        path = self.translate()
        if not path or not os.path.isfile(path):
            self.send_response(404); self.send_header("Content-Length", "0")
            self.end_headers(); return
        size = os.path.getsize(path)
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        start, end = 0, size - 1
        rng = self.headers.get("Range")
        partial = False
        if rng and rng.startswith("bytes="):
            a, _, b = rng[6:].partition("-")
            try:
                if a:
                    start = int(a)
                    if b:
                        end = min(int(b), size - 1)
                elif b:
                    start = max(0, size - int(b))
                partial = True
            except ValueError:
                partial = False
        if start > end:
            self.send_response(416); self.send_header("Content-Range", f"bytes */{size}")
            self.send_header("Content-Length", "0"); self.end_headers(); return
        length = end - start + 1
        self.send_response(206 if partial else 200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        if partial:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        if ctype == "application/zip":
            self.send_header("Content-Disposition", 'attachment; filename="seasons_4k.zip"')
        self.end_headers()
        if head:
            return
        with open(path, "rb") as f:
            f.seek(start)
            left = length
            while left > 0:
                chunk = f.read(min(262144, left))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    return
                left -= len(chunk)

    def do_HEAD(self):
        self.do_GET(head=True)

    def log_message(self, fmt, *a):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % a))


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
