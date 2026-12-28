"""Verify v0.119 edits before checking the historical language review."""
from pathlib import Path

from plan_translation import digest, read

REVISIONS = Path(__file__).resolve().parents[1] / 'docs/reviews/v119-revisions.json'
REVISIONS_SHA256 = '19f629512cf7c7b6071519698c6f2eb9b9c7c591486e072e19d2c0f110a25374'


def prior_rows(manifest, current):
    revisions = read(REVISIONS)
    if digest(revisions) != REVISIONS_SHA256:
        raise ValueError('v0.119 revision ledger drift')
    entry = revisions[manifest]
    if digest(current) != entry['rows_sha256']:
        raise ValueError('v0.119 approved translation membership/content drift: ' + manifest)

    previous = [row.copy() for row in current]
    index = {(r['asset'], r['pointer']): r for r in previous}
    for asset, pointer, before, after in entry['changes']:
        row = index[asset, pointer]
        if row['tr'] != after:
            raise ValueError('Unexpected v0.119 revision: ' + asset + pointer)
        row['tr'] = before
    return previous
