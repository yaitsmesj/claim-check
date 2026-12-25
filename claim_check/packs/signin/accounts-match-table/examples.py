from claim_check.packs.signin.support import Accounts

NAMES = ('reset', 'sign_up', 'sign_in', 'who', 'sign_out', 'send_code', 'use_code')


def good():
    yield "small system", Accounts().args(*NAMES)
    yield "a new password leaves sessions open", Accounts("sessions stay open").args(*NAMES)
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
    for bug in ['sign-out does nothing', 'one session for each user', 'new password not saved', 'always the last user']:
        yield bug, Accounts(bug).args(*NAMES)
