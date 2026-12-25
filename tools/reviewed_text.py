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


def restore_gear_names(version, core):
    """Reconstruct the review copy before v0.116 inventory corrections."""
    path = Path(__file__).resolve().parents[1] / 'docs/reviews/v116-references.json'
    revisions = read(path)
    if digest(revisions) != '208d7fa5ed00d3aaa104305dba1f46ebcf3d90fac9f3e120eec3942a97d77b59':
        raise ValueError('Equipment references changed')
    revision = revisions[version]
    if digest(core) != revision['rows_sha256']:
        raise ValueError('v0.' + str(int(version)) + ' approved translation membership/content drift')
    index = {(r['asset'], r['pointer']): r for r in core}
    for asset, pointer, before, after in revision['changes']:
        row = index[asset, pointer]
        if row['tr'] != after:
            raise ValueError('Unexpected equipment reference revision')
        row['tr'] = before
