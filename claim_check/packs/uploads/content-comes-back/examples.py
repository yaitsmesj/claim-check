from claim_check.packs.uploads.support import Store

NAMES = ('upload', 'download')


def good():
    yield "numbered files", {**Store().args(*NAMES)}
    yield "another store", {**Store("last part of the name").args(*NAMES)}


def bugs():
    for bug in ['text only', 'line ends changed', 'zeros removed']:
        yield bug, {**Store(bug).args(*NAMES)}
