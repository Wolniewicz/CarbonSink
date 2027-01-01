"""Optional read-only simulator preview on a trusted home network."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import socket

PAGE = Path(__file__).with_name("dashboard.html").read_bytes()


class Demo(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(PAGE)))
        self.end_headers()
        self.wfile.write(PAGE)


if __name__ == "__main__":
    with ThreadingHTTPServer(("0.0.0.0", 8765), Demo) as server:
        print("Open http://localhost:8765 on this machine. Ctrl+C stops sharing.")
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            if not ip.startswith("127."):
                print(f"Phone on same network: http://{ip}:8765")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
