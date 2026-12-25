"""Connects the shop to the names used by the checks. This is all the code a project has to write."""
import base64
import tempfile
import threading

from shop import mail, products
from shop.accounts import Accounts
from shop.payments import PaymentRefused, Payments
from shop.photos import Photos
from shop.products import Prices
from shop.web import make_server

# --- accounts ---
accounts = Accounts()


def accounts_reset():
    global accounts
    accounts = Accounts()


def sign_up(name, password): accounts.sign_up(name, password)
def sign_in(name, password): return accounts.sign_in(name, password)
def who(token): return accounts.who(token)
def sign_out(token): accounts.sign_out(token)
def send_code(name): return accounts.start_reset(name)
def use_code(code, password): accounts.finish_reset(code, password)
def save_note(token, body): return accounts.save_note(token, body)
def read_note(token, note): return accounts.read_note(token, note)


def stored():
    """Everything in the database, with bytes written in base 16."""
    rows = [r for t in ("users", "sessions", "resets", "notes") for r in accounts.db.execute(f"select * from {t}")]
    return repr([[v.hex() if isinstance(v, bytes) else v for v in row] for row in rows])


# --- prices, with a clock that only moves when a check moves it ---
now = 0
prices = Prices(clock=lambda: now)


def prices_reset():
    global now, prices
    now, prices = 0, Prices(clock=lambda: now)


def price_put(key, value, seconds): prices.put(key, value, seconds)
def price_cached(key): return prices.cached(key)
def price_drop(key): prices.drop(key)
def price_change(key, value): prices.change(key, value)
def price_read(key): return prices.read(key)


def wait(seconds):
    global now
    now += seconds


# --- products ---
MANY = [{"name": f"Mug {n}", "price": n * 7 % 23} for n in range(11)]


def product_page(token): return products.page(MANY, token)


def name_holds(product, words):
    """What a search must find, written in another way than in the shop."""
    return all(product["name"].lower().count(w) > 0 for w in words.lower().split())


# --- payments, with a pretend provider that remembers what really moved ---
class Provider:
    def __init__(self):
        self.moved, self.decline = {}, False

    def charge(self, order, amount):
        if self.decline:
            self.decline = False
            raise PaymentRefused("declined")
        self.moved[order] = self.moved.get(order, 0) + amount
        return f"charge of {amount}"

    def refund(self, order, amount):
        self.moved[order] -= amount
        return f"refund of {amount}"


provider = Provider()
payments = Payments(provider)


def payments_reset():
    global provider, payments
    provider = Provider()
    payments = Payments(provider)


def charge(order, amount, key): return payments.charge(order, amount, key)
def refund(order, amount, key): return payments.refund(order, amount, key)
def total(order): return provider.moved.get(order, 0)
def decline_next(): provider.decline = True


# --- photos ---
kept = tempfile.TemporaryDirectory()
photos = Photos(f"{kept.name}/photos")


def photo_save(name, content): return photos.save(name, base64.b64decode(content))
def photo_load(place): return base64.b64encode(photos.load(place)).decode()
def photo_folder(): return str(photos.folder)


# --- mail, with a pretend service that can break ---
class Service:
    def __init__(self):
        self.sent, self.down, self.tries = [], False, 0

    def send(self, order):
        self.tries += 1
        if self.down:
            raise ConnectionError("no answer")
        self.sent.append(order)


service = Service()


def mail_reset():
    global service
    service = Service()


def confirm(): mail.send_confirmation(service, "order-1")
def mail_down(): service.down = True
def mail_up(): service.down = False
def mail_sent(): return list(service.sent)
def mail_tries(): return service.tries
def log_order(card): return mail.log_order("order-1", card)


# --- the website, on a free port and with one person signed in ---
def start_site():
    people = Accounts()
    people.sign_up("ann", "a-long-password")
    people.db.execute("insert into sessions values ('test-session', 'ann')")
    server = make_server(people, port=0)
    threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}"

