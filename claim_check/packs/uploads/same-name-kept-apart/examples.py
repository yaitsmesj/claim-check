from claim_check.packs.uploads.support import Store

NAMES = ('upload', 'download')


def good():
    yield "numbered files", {**Store().args(*NAMES)}
    yield "another store", {**Store(limit=50).args(*NAMES)}


def bugs():
    for bug in ['keeps the name', 'last part of the name', 'removes ../ once']:
        yield bug, {**Store(bug).args(*NAMES)}
