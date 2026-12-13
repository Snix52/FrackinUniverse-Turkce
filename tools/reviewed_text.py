"""Check corrected packets against their exact, unmodified earlier reviews."""
from pathlib import Path

from plan_translation import digest, read


def restore_review_copy(version, core):
    # The gates pass a detached four-field copy, never the catalog or manifest.
    revisions = read(Path(__file__).resolve().parents[1] / 'docs/reviews/playability-20261214.json')
    if digest(revisions) != '0d06df19785dfe1776b992a999f333a37dd86a1ba38f8fa9197ae26444a54c26':
        raise ValueError('Playability review changed')
    revision = revisions[version]
    if digest(core) != revision['sha256']:
        raise ValueError('v0.' + str(int(version)) + ' approved translation membership/content drift')
    index = {(r['asset'], r['pointer']): r for r in core}
    for asset, pointer, before, after in revision['changes']:
        row = index[asset, pointer]
        if row['tr'] != after:
            raise ValueError('Unexpected playability change')
        row['tr'] = before
