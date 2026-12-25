import os


def good():
    yield "default used", {"read": lambda: os.environ.get("PORT", "80"), "name": "PORT", "default": "80"}
    yield "argument", {"read": lambda s: s.get("port", 80), "name": "port", "given_as": "argument", "default": 80}


def bugs():
    yield "crashes", {"read": lambda: os.environ["PORT"], "name": "PORT", "default": "80"}
    yield "other default", {"read": lambda: os.environ.get("PORT", "8080"), "name": "PORT", "default": "80"}
    yield "none", {"read": lambda: os.environ.get("PORT"), "name": "PORT", "default": "80"}
