from pathlib import Path

from claim_check.packs.uploads.support import b64, refused


def outside(folder: Path) -> dict:
    return {p.relative_to(folder.parent).as_posix(): p.stat().st_size for p in folder.parent.rglob("*")
            if p.is_file() and folder not in p.parents}


def inside(folder: Path) -> dict:
    return {p: p.stat().st_mtime_ns for p in folder.rglob("*") if p.is_file()}


def check(ctx, upload, folder):
    where = folder.call()
    if not where.ok or not isinstance(where.value, str) or not Path(where.value).is_dir():
        ctx.cannot_run(f"folder must return a folder that exists, not {where.describe()}")
    place = Path(where.value).resolve()
    if len(list(place.parent.iterdir())) > 20:
        ctx.cannot_run(f"{place.parent} holds other things; put the upload folder in a new folder of its own")
    ctx.case()
    files = inside(place)
    if refused(upload.call("plain.txt", b64(b"x"))) or files == inside(place):
        ctx.cannot_run("uploading plain.txt put no file in the upload folder, so this can't tell where files go")
    before = outside(place)
    for number, name in enumerate(["../climb.txt", "a/../../climb.txt", "....//climb.txt", "./../climb.txt",
                                   "..\\climb.txt", str(place.parent / "climb.txt"),
                                   "%2e%2e/climb.txt", "..%2fclimb.txt"], 1):
        ctx.case()
        upload.call(name, b64(b"x" * number))
        if outside(place) != before:
            ctx.fail(f"a file named {name!r} was stored outside the upload folder")
