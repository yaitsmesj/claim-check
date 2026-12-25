"""Sends the order confirmation. The mail service is sometimes down."""
import logging

log = logging.getLogger("shop.mail")


class MailFailed(Exception):
    pass


def send_confirmation(service, order, tries=3):
    for number in range(1, tries + 1):
        try:
            return service.send(order)
        except ConnectionError as e:
            log.warning("confirmation %s, try %s of %s: %s", order, number, tries, e)
    raise MailFailed(f"the confirmation of {order} was not sent")


def log_order(order, card):
    """Only the last four digits of a card may be written down."""
    log.info("order %s paid with card ending in %s", order, card[-4:])
    return order
