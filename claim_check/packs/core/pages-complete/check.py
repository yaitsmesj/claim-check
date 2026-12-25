from claim_check.core import equal
from claim_check.targets import short


def check(ctx, read_page, everything, items, next):
    found, marker, pages = [], None, 0
    while True:
        ctx.case()
        result = read_page.call(marker)
        if not result.ok:
            ctx.fail(f"page {pages + 1} ended with {result.describe()}")
        page = result.value
        if not isinstance(page, dict) or not isinstance(page.get(items), list):
            ctx.fail(f"page {pages + 1} is {short(page)}, not a table with a list called {items}")
        found, marker, pages = found + page[items], page.get(next), pages + 1
        if marker is None:
            break
        if pages > len(everything) + 1:
            ctx.fail(f"there is still a next page after {pages} pages for {len(everything)} items")
    for number, (got, wanted) in enumerate(zip(found, everything), 1):
        if not equal(got, wanted):
            ctx.fail(f"item {number} is {short(got)}, not {short(wanted)}")
    if len(found) != len(everything):
        ctx.fail(f"{len(found)} items came back, not {len(everything)}")
    if pages < 3:
        ctx.cannot_run(f"everything fits on {pages} pages; the check needs at least 3 to see mistakes at the edges")
