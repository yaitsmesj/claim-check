"""Connects the names the pack uses to this cache. The clock is a fake one, so nothing has to wait."""
from cache import Cache

now = 0
cache = Cache(clock=lambda: now)


def reset():
    global now, cache
    now, cache = 0, Cache(clock=lambda: now)


def set(key, value, seconds):
    cache.set(key, value, ttl=seconds)


def get(key):
    return cache.get(key)


def delete(key):
    cache.delete(key)


def advance(seconds):
    global now
    now += seconds
