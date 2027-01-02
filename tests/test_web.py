"""The website target, and what the check of the session cookie says when it can't reach an answer."""
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from claim_check.catalog import load_catalog
from claim_check.runner import run_intent
from claim_check.targets import make_target

GOOD = "session=abc; HttpOnly; SameSite=Lax"


class Web(unittest.TestCase):
    def site(self, *cookies, opens=lambda sent: sent == "session=abc"):
        class Handler(BaseHTTPRequestHandler):
            def answer(self, status, body=b""):
                self.send_response(status)
                for cookie in cookies:
                    self.send_header("Set-Cookie", cookie)
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                self.answer(200 if opens(self.headers.get("Cookie", "")) else 401)

            def do_POST(self):
                self.answer(303, self.rfile.read(int(self.headers["Content-Length"])))

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}"

    def verdict(self, *cookies, opens=lambda sent: sent == "session=abc", **more):
        catalog = load_catalog()
        args = {"site": self.site(*cookies, opens=opens), "form": {"name": "ann"}, "private_path": "/account", **more}
        result = run_intent(catalog["signin/session-cookie-flags"], args, catalog)[0]
        return result.verdict, result.detail

    def test_a_form_is_sent_and_every_cookie_comes_back(self):
        answer = make_target(self.site("a=1", "b=2; HttpOnly")).call("/login", form={"name": "ann & bo"}).value
        self.assertEqual((answer["status"], answer["body"]), (303, "name=ann+%26+bo"))
        self.assertEqual(answer["cookies"], ["a=1", "b=2; HttpOnly"])

    def test_other_answers_leave_cookies_out(self):
        """core/same-output-as-before compares whole answers, and a new cookie each time is not another page."""
        self.assertEqual(set(make_target(self.site("a=1")).call("/").value), {"status", "location", "body"})

    def test_no_answer_is_not_a_pass(self):
        turns = iter([False, True] + [False] * 9)
        for says, cookies, more in [
            ("opens without signing in", [GOOD], {"opens": lambda sent: True}),
            ("0 cookies", [], {}),
            ("don't open /account", ["visitor=1"], {}),
            ("answers differently each time", [GOOD], {"opens": lambda sent: next(turns)}),
            ("not ['HttpOnly ']", [GOOD], {"attributes": ["HttpOnly "]}),
            ("not nothing", [GOOD], {"attributes": []}),
        ]:
            with self.subTest(says):
                verdict, detail = self.verdict(*cookies, **more)
                self.assertEqual(verdict, "could not run", detail)
                self.assertIn(says, detail)

    def test_one_value_of_samesite(self):
        self.assertEqual(self.verdict(GOOD, attributes=["samesite=lax"])[0], "passed")
        self.assertEqual(self.verdict(GOOD, attributes=["SameSite=Strict"])[0], "failed")


if __name__ == "__main__":
    unittest.main()
