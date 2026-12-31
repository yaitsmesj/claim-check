import contextlib
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

FORM = "name=ann&password=Correct-horse+7"


@contextlib.contextmanager
def site(*cookies, enough=({"session=abc"},)):
    """A site that sets these cookies after a sign-in. Its private page opens with any of the sets in `enough`."""
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            sent = set(self.headers.get("Cookie", "").split("; "))
            self.send_response(200 if any(group <= sent for group in enough) else 401)
            self.end_headers()

        def do_POST(self):
            right = self.rfile.read(int(self.headers["Content-Length"])).decode() == FORM
            self.send_response(303 if right else 401)
            for cookie in cookies if right else ():
                self.send_header("Set-Cookie", cookie)
            self.end_headers()

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        try:
            yield {"site": f"http://127.0.0.1:{server.server_port}", "private_path": "/account",
                   "form": {"name": "ann", "password": "Correct-horse 7"}}
        finally:
            server.shutdown()


def good():
    with site("session=abc; HttpOnly; SameSite=Lax; Path=/", "csrf=t1; SameSite=Lax; Path=/") as args:
        yield "a second cookie that scripts have to read", args
    with site("session=abc; path=/; samesite=strict; secure; httponly", "session.sig=xyz; path=/; httponly; samesite=strict; secure",
              enough=({"session=abc", "session.sig=xyz"},)) as args:
        yield "small letters, and a session in two cookies", {**args, "attributes": ["HttpOnly", "Secure", "SameSite=Strict"]}
    with site("session=old; Path=/", "session=abc; Path=/; HttpOnly; SameSite=Lax") as args:
        yield "set twice, and the browser keeps the last one", args


def bugs():
    for name, cookies, more in [
        ("scripts can read it", ["session=abc; SameSite=Lax; Path=/"], {}),
        ("HttpOnly with a typing mistake", ["session=abc; Http-Only; SameSite=Lax; Path=/"], {}),
        ("no SameSite", ["session=abc; HttpOnly; Path=/"], {}),
        ("SameSite=None", ["session=abc; HttpOnly; Secure; SameSite=None"], {}),
        ("no Secure", ["session=abc; HttpOnly; SameSite=Lax"], {"attributes": ["HttpOnly", "Secure"]}),
        ("only the other cookie is protected", ["session=abc; Path=/", "csrf=t1; HttpOnly; SameSite=Lax; Path=/"], {}),
    ]:
        with site(*cookies) as args:
            yield name, {**args, **more}
    with site("session=abc; HttpOnly; SameSite=Lax", "remember=r1; SameSite=Lax; Max-Age=2592000",
              enough=({"session=abc"}, {"remember=r1"})) as args:
        yield "scripts can read the cookie of remember me", args
