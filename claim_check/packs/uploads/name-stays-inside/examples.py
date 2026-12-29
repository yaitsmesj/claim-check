from claim_check.packs.uploads.support import Store

NAMES = ('upload', 'folder')


def good():
    yield "numbered files", {**Store().args(*NAMES)}
    yield "another store", {**Store("last part of the name").args(*NAMES)}


def bugs():
    for bug in ['keeps the name', 'removes ../ once', 'only looks at the start']:
        yield bug, {**Store(bug).args(*NAMES)}

    from urllib.parse import unquote
    late = Store()

    def decodes_last(name, content):
        path = late.place / unquote(name.replace("\\", "/").split("/")[-1])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(__import__("base64").b64decode(content))
        return str(path)

    yield "decodes the name after the check", {"upload": decodes_last, "folder": late.folder}
