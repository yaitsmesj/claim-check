"""What the check of the reset codes says when it can't reach an answer, and where its limit is."""
import itertools
import random
import unittest

from claim_check.catalog import load_catalog
from claim_check.runner import run_intent


class ResetCodes(unittest.TestCase):
    def verdict(self, send_code, **more):
        catalog = load_catalog()
        args = {"reset": lambda: None, "sign_up": lambda name, password: None, "send_code": send_code, **more}
        result = run_intent(catalog["signin/reset-code-many-values"], args, catalog)[0]
        return result.verdict, result.detail

    def test_no_answer_is_not_a_pass(self):
        numbers = itertools.count(1)

        def limited(name):
            if next(numbers) > 5:
                raise PermissionError("too many requests")
            return f"{random.Random(1).getrandbits(128)}-{next(numbers)}"

        for says, send_code, more in [
            ("too many requests", limited, {}),
            ("request 1 for a reset code", lambda name: None, {}),
            ("as a text or a whole number", lambda name: ["a", "b"], {}),
            ("digits must be a whole number", lambda name: "a", {"digits": 0}),
        ]:
            with self.subTest(says):
                verdict, detail = self.verdict(send_code, **more)
                self.assertEqual(verdict, "could not run", detail)
                self.assertIn(says, detail)

    def test_the_limit(self):
        def nine_digits():
            rng = random.Random(3)
            return lambda name: f"{rng.randrange(10**9):09}"

        self.assertEqual(self.verdict(nine_digits(), digits=9), ("passed", ""))
        verdict, detail = self.verdict(nine_digits(), digits=10)
        self.assertEqual(verdict, "failed")
        self.assertIn("numbers with 9 digits, not 10", detail)


if __name__ == "__main__":
    unittest.main()
