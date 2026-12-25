from claim_check.packs.uploads.support import Store

NAMES = ('upload', 'download')


def good():
    yield "numbered files", {**Store().args(*NAMES), "limit": 1000}
    yield "another store", {**Store("last part of the name").args(*NAMES), "limit": 1000}


def bugs():
    for bug in ['no limit', 'one too many', 'one too few', 'counts the base64', 'cut off']:
        yield bug, {**Store(bug).args(*NAMES), "limit": 1000}
