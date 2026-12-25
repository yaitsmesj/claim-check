import contextlib
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

SESSION = {"Cookie": "session=abc"}


@contextlib.contextmanager
def site(refuse=(302, "/login"), open_paths=()):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get("Cookie") == SESSION["Cookie"] or self.path in open_paths:
                self.send_response(200)
            else:
                self.send_response(refuse[0])
                if refuse[1]:
                    self.send_header("Location", refuse[1])
            self.end_headers()

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()


BASE = {"paths": ["/account", "/orders"], "signed_in": SESSION}


def good():
    with site() as redirecting, site(refuse=(401, "")) as refusing:
        yield "sent to login", {"site": redirecting, **BASE}
        yield "refused", {"site": refusing, **BASE}


def bugs():
    with site(open_paths=("/orders",)) as one, site(refuse=(302, "/orders/public")) as two, \
            site(refuse=(200, "")) as three:
        yield "one forgotten page", {"site": one, **BASE}
        yield "sent somewhere else", {"site": two, **BASE}
        yield "error page with status 200", {"site": three, **BASE}
