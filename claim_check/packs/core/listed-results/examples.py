SHIPPING = {"examples": [[0, 5], [49, 5], [50, 0], [51, 0]], "source": "the request: free from 50, otherwise 5"}
MIDDLE = {"examples": [[[1, 2, 3], 2], [[3, 1, 2], 2], [[4, 1, 2, 3], 2.5], [[], "<none>"]], "source": "the request"}


def middle(numbers):
    if not numbers:
        return None
    numbers = sorted(numbers)
    half = len(numbers) // 2
    return numbers[half] if len(numbers) % 2 else (numbers[half - 1] + numbers[half]) / 2


def middle_by_removing(numbers):
    while len(numbers) > 2:
        numbers.remove(max(numbers))
        numbers.remove(min(numbers))
    return sum(numbers) / 2 if len(numbers) == 2 else next(iter(numbers), None)


def good():
    yield "one rule", {"target": lambda total: 0 if total >= 50 else 5, **SHIPPING}
    yield "a table", {"target": lambda total: {0: 5}.get(total // 50, 0), **SHIPPING}
    yield "sorts first", {"target": middle, **MIDDLE}
    yield "changes its input", {"target": middle_by_removing, **MIDDLE}


def bugs():
    yield "off by one at the edge", {"target": lambda total: 0 if total > 50 else 5, **SHIPPING}
    yield "swapped branches", {"target": lambda total: 5 if total >= 50 else 0, **SHIPPING}
    yield "a default instead of the input", {"target": lambda total=0: 5, **SHIPPING}
    yield "forgot to sort", {"target": lambda n: middle(n) if len(n) != 3 else n[1], **MIDDLE}
    yield "crash when empty", {"target": lambda n: middle(n) if n else n[0], **MIDDLE}
    yield "nothing returned", {"target": lambda n: None, **MIDDLE}
    yield "text instead of a number", {"target": lambda total: "0" if total >= 50 else "5", **SHIPPING}
