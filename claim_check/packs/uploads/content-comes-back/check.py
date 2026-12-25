from claim_check.packs.uploads.support import put, same

CONTENTS = {"plain text": b"hello", "every byte": bytes(range(256)), "two kinds of line end": b"a\r\nb\nc\r",
            "bytes that are not text": b"\xff\xfe\x00\x80", "zeros at the end": b"end\x00\x00", "one space": b" "}


def check(ctx, upload, download):
    stored = {what: put(ctx, upload, f"file{i}.bin", data) for i, (what, data) in enumerate(CONTENTS.items())}
    for what, data in CONTENTS.items():
        ctx.case()
        back = download.call(stored[what])
        if not same(back, data):
            ctx.fail(f"the file with {what} came back different: {back.describe()}")
