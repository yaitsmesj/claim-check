import contextlib
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer


@contextlib.contextmanager
def page(html):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(html.encode())

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        try:
            yield {"site": f"http://127.0.0.1:{server.server_port}", "paths": ["/login"]}
        finally:
            server.shutdown()


def good():
    with page('<label><input> Name</label><input type="hidden"><input type="submit">'
              '<input type="button"><input type="image">') as args:
        yield "wrapped field followed by controls", args
    with page('<select id="city"></select><label for="city">City</label>'
              '<textarea aria-label="Notes"></textarea>'
              '<input aria-labelledby="first last"><span id="last">Surname</span>') as args:
        yield "labels after fields and ARIA names", args


def bugs():
    for name, html in [
        ("missing password label", '<label>Name<input></label><input type="password">'),
        ("wrong id", '<label for="old">City</label><select id="new"></select>'),
        ("empty label", '<label> <textarea>Initial text</textarea></label>'),
        ("absent reference", '<input aria-labelledby="gone" aria-label=" ">'),
        ("option is not a label", '<label><select><option>Paris</option></select></label>'),
    ]:
        with page(html) as args:
            yield name, args
