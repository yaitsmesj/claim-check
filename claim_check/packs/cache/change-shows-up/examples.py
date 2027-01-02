def store(clear="one"):
    data, cache = {}, {}

    def write(key, value):
        data[key] = value
        if clear == "one":
            cache.pop(key, None)
        elif clear == "all":
            cache.clear()
        elif clear == "first time":
            cache.setdefault(key, value)
        elif clear == "wrong key":
            cache.pop("key:" + key, None)

    def read(key):
        if key not in cache:
            cache["a" if clear == "one key for all" else key] = data[key]
        return cache.get(key)

    return {"write": write, "read": read}


def good():
    yield "drops the old copy", store()
    yield "drops everything", store("all")
    numbers = store()
    yield "only takes numbers", {**numbers, "write": lambda key, value: numbers["write"](key, int(value))}


def bugs():
    yield "never drops the copy", store("none")
    yield "drops a differently written key", store("wrong key")
    yield "keeps the first copy", store("first time")
    yield "one place for all keys", store("one key for all")

    data, cache = {}, {}

    def write(key, value):
        data[key] = value
        if value:
            cache.pop(key, None)

    def read(key):
        if key not in cache:
            cache[key] = data[key]
        return cache[key]

    yield "a change to 0 or empty text is not noticed", {"write": write, "read": read}

    loses = store()

    def write_numbers(key, value):
        loses["write"](key, None)
        loses["write"](key, int(value))

    yield "a refused change loses the old value", {"write": write_numbers, "read": loses["read"]}
