"""Settings come from environment variables."""
import os

CURRENCIES = {"eur": "€", "usd": "$", "gbp": "£"}


def currency_sign():
    name = os.environ.get("SHOP_CURRENCY", "eur")
    if name not in CURRENCIES:
        raise ValueError(f"SHOP_CURRENCY must be one of {', '.join(CURRENCIES)}, not {name!r}")
    return CURRENCIES[name]


def parse_quantity(text):
    """1 to 99. Used by the order form."""
    if not (text.isascii() and text.isdigit()) or not 1 <= int(text) <= 99:
        raise ValueError("choose a number from 1 to 99")
    return int(text)
