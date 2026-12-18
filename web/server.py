
from http.server import HTTPServer, CGIHTTPRequestHandler
from pathlib import Path
import os


WEB_DIR = Path(__file__).resolve().parent
os.chdir(WEB_DIR)


class CGIHandler(CGIHTTPRequestHandler):

    cgi_directories = ["/"]

    def do_GET(self):
        if self.path == "/":
            self.send_response(302)
            self.send_header("Location", "/index.py")
            self.end_headers()
            return

        super().do_GET()


server = HTTPServer(("localhost", 8000), CGIHandler)

print("Server running at http://localhost:8000")
server.serve_forever()
