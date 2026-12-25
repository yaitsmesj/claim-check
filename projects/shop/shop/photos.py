"""Photos of products, sent in by people."""
import secrets
from pathlib import Path


class Photos:
    def __init__(self, folder, limit=2000):
        self.folder, self.limit = Path(folder), limit
        self.folder.mkdir(parents=True, exist_ok=True)

    def save(self, name, data):
        """The name is only used for its ending. The place on disk gets a name of our own."""
        if len(data) > self.limit:
            raise ValueError("the photo is too large")
        ending = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        place = secrets.token_hex(12) + (f".{ending}" if ending in ("jpg", "png", "gif") else "")
        (self.folder / place).write_bytes(data)
        return place

    def load(self, place):
        return (self.folder / place).read_bytes()
