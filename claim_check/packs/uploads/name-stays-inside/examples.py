from claim_check.packs.uploads.support import Store

NAMES = ('upload', 'folder')


def good():
    yield "numbered files", {**Store().args(*NAMES)}
    yield "another store", {**Store("last part of the name").args(*NAMES)}


def bugs():
    for bug in ['keeps the name', 'removes ../ once', 'only looks at the start']:
        yield bug, {**Store(bug).args(*NAMES)}
