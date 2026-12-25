from claim_check.packs.uploads.support import b64, put, refused, same
from claim_check.steps import whole_number


def check(ctx, upload, download, limit):
    whole_number(ctx, limit, "limit")
    if limit > 20_000_000:
        ctx.cannot_run("limit is over 20 MB; set a smaller one in the test copy")
    data = bytes(i % 251 for i in range(limit + 1))
    ctx.case()
    if not same(download.call(put(ctx, upload, "largest.bin", data[:limit])), data[:limit]):
        ctx.fail(f"a file of {limit} bytes came back different")
    ctx.case()
    if not refused(upload.call("too-large.bin", b64(data))):
        ctx.fail(f"a file of {limit + 1} bytes was accepted")
