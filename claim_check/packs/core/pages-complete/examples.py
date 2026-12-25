ALL = {"everything": list(range(10))}


def pages(size=4, step=None, last=lambda end, n: end >= n):
    def read_page(marker):
        start = marker or 0
        end = start + size
        return {"items": ALL["everything"][start:end],
                "next": None if last(end, 10) else start + (size if step is None else step)}
    return {"read_page": read_page, **ALL}


def good():
    yield "by position", pages()
    yield "exact fit", pages(size=5, last=lambda end, n: end > n)


def bugs():
    yield "skips one at each edge", pages(step=5)
    yield "repeats one at each edge", pages(step=3)
    yield "never ends", pages(last=lambda end, n: False)
    yield "last page missing", pages(last=lambda end, n: end + 4 >= n)
