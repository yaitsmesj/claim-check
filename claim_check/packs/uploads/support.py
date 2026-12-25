"""A pretend upload store with switches for planting bugs, and helpers for the checks of this pack."""
import base64
import tempfile
from pathlib import Path


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def refused(result) -> bool:
    return not result.ok or result.value is None or result.value is False


def put(ctx, upload, name, data):
    result = upload.call(name, b64(data))
    if refused(result):
        ctx.fail(f"uploading {name!r} with {len(data)} bytes was refused: {result.describe()}")
    return result.value


def same(result, data: bytes) -> bool:
    try:
        return result.ok and base64.b64decode(result.value, validate=True) == data
    except (TypeError, ValueError):
        return False


class Store:
    def __init__(self, bug="", limit=1000):
        self.bug, self.limit, self.files = bug, limit, 0
        self.kept = tempfile.TemporaryDirectory()  # removed when the store is no longer used
        self.place = Path(self.kept.name) / "outer" / "uploads"
        self.place.mkdir(parents=True)

    def folder(self):
        return str(self.place)

    def upload(self, name, content):
        data = base64.b64decode(content)
        if self.bug == "text only":
            data = data.decode("utf-8", "replace").encode()
        if self.bug == "line ends changed":
            data = data.replace(b"\r\n", b"\n")
        if self.bug == "cut off":
            data = data[:self.limit]
        if self.bug == "zeros removed":
            data = data.rstrip(b"\x00")
        size = len(content) if self.bug == "counts the base64" else len(data)
        if size > self.limit + (self.bug == "one too many") and self.bug != "no limit" or \
                self.bug == "one too few" and size == self.limit:
            raise ValueError("too large")
        self.files += 1
        if self.bug == "keeps the name":
            path = self.place / name
        elif self.bug == "removes ../ once":
            path = self.place / name.replace("../", "").lstrip("/")
        elif self.bug == "only looks at the start":
            if name.startswith(("..", "/")):
                raise ValueError("bad name")
            path = self.place / name
        elif self.bug == "last part of the name":
            path = self.place / name.replace("\\", "/").split("/")[-1]
        else:
            path = self.place / f"{self.files}.bin"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return str(path)

    def download(self, file):
        return b64(Path(file).read_bytes())

    def args(self, *names):
        return {n: getattr(self, n) for n in names}
