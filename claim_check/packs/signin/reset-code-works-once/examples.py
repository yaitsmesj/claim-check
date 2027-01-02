from claim_check.packs.signin.support import Accounts

NAMES = ('reset', 'sign_up', 'sign_in', 'send_code', 'use_code')


def good():
    accounts = Accounts()
    yield "small system", accounts.args(*NAMES)
    yield "refuses by returning nothing", Quiet().args(*NAMES)


class Quiet(Accounts):
    """Answers with nothing where the other one ends with an error."""

    def _quiet(self, action, *args):
        try:
            return action(*args) or True
        except PermissionError:
            return None

    def sign_in(self, *args):
        return self._quiet(super().sign_in, *args)

    def use_code(self, *args):
        return self._quiet(super().use_code, *args)


def bugs():
    for bug in ['code works again', 'changes everyone', 'new password not saved']:
        yield bug, Accounts(bug).args(*NAMES)

    class LastAsked(Accounts):
        def send_code(self, name):
            self.asked = name
            return super().send_code(name)

        def use_code(self, code, password):
            if code in self.codes:
                self.codes[code] = self.asked
            return super().use_code(code, password)

    yield "the code changes whoever asked last", LastAsked().args(*NAMES)
