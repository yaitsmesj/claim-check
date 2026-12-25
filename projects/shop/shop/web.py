"""The pages. Try it: python -m shop.web, then open http://localhost:8000 (ann / a-long-password)."""
import html
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

from shop.accounts import Accounts, Refused

PUBLIC = {"/": "Welcome to the shop", "/login": '<form method="post"><label>Name <input name="name"></label> '
          '<label>Password <input name="password" type="password"></label> <button>Sign in</button></form>'}
PRIVATE = {"/account": "Your account", "/orders": "Your orders", "/admin/export": "Export of products"}


def make_server(accounts, port=8000):
    class Pages(BaseHTTPRequestHandler):
        def _send(self, status, body="", **headers):
            self.send_response(status)
            for name, value in headers.items():
                self.send_header(name.replace("_", "-"), value)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(f"<!doctype html><title>Shop</title><p>{body}".encode())

        def _user(self):
            cookie = SimpleCookie(self.headers.get("Cookie", "")).get("session")
            return accounts.who(cookie.value) if cookie else None

        def do_GET(self):
            if self.path in PUBLIC:
                self._send(200, PUBLIC[self.path])
            elif self._user() is None:
                self._send(303, Location="/login")
            elif self.path in PRIVATE:
                self._send(200, f"{PRIVATE[self.path]}, {html.escape(self._user())}")
            else:
                self._send(404, "Not found")

        def do_POST(self):
            if self.path != "/login":
                return self._send(404, "Not found")
            form = parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode())
            try:
                token = accounts.sign_in(form.get("name", [""])[0], form.get("password", [""])[0])
            except Refused:
                return self._send(401, "Wrong name or password")
            self._send(303, Location="/account", Set_Cookie=f"session={token}; HttpOnly; SameSite=Lax; Path=/")

        def log_message(self, *args):
            pass

    return HTTPServer(("127.0.0.1", port), Pages)


if __name__ == "__main__":
    people = Accounts()
    people.sign_up("ann", "a-long-password")
    print("http://localhost:8000")
    make_server(people).serve_forever()
