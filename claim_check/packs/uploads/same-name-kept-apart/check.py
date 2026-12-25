from claim_check.packs.uploads.support import put, same


def check(ctx, upload, download):
    files = [("photo.jpg", b"first"), ("photo.jpg", b"second"), ("PHOTO.jpg", b"third")]
    stored = [put(ctx, upload, *file) for file in files]
    for (name, data), place in zip(files, stored):
        ctx.case()
        back = download.call(place)
        if not same(back, data):
            ctx.fail(f"{name} with {data!r} came back different after another file with that name: {back.describe()}")
