"""Repair case-sensitive quest anchors while retaining the installed display names."""
import hashlib
import json
from pathlib import Path

ASSET = 'quests/generated/locations.config'
SHA = '29ab609a13b733dc17afbb111754aad5dfde4c744e8bd553baf693e58e824fda'


def compatibility(names):
    content = Path(__file__).with_name('location_fields.json').read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(content).hexdigest() != SHA:
        raise ValueError('Unreviewed quest location keys')
    schema = json.loads(content)
    if names.keys() != schema['fu_fields'].keys() or len(names) != 139:
        raise ValueError('FU quest locations changed')
    # Only the affected schema has the capitalized anchors and no stock roots.
    guards = []
    edits = []
    roots = {}
    for old, new, tags, radius in schema['rows']:
        root, _, leaf = new[1:].partition('/')
        if root not in roots:
            guards.append(dict(op='test', path='/' + root, inverse=True))
            roots[root] = {}
        guards.append(dict(op='test', path=old + '/Name'))
        guards.append(dict(op='test', path=old + '/Tags', value=tags))
        node = {'tags': [t.lower() for t in tags]}
        if radius is not None:
            guards.append(dict(op='test', path=old + '/Range', value=radius))
            node['range'] = radius
        if leaf:
            roots[root][leaf] = node
        else:
            roots[root] = node
        edits.append({'op': 'copy', 'from': old + '/Name', 'path': new + '/name'})
    # A missing volcanic root can interrupt the upstream add operations.
    # Preserve any additions already applied by FU or another mod.
    for path, fields in schema['fu_fields'].items():
        root, leaf = path[1:].split('/')
        node = dict(fields, name=names[path])
        if root in roots:
            roots[root][leaf] = node
        else:
            guards.append(dict(op='test', path='/' + root, inverse=True))
            roots[root] = {leaf: node}
    return [guards + [dict(op='add', path='/' + k, value=v) for k, v in roots.items()] + edits]


def quest_extensions(tools):
    catalog = json.loads((tools / 'ceviriler.json').read_bytes())
    names = {r['pointer'][:-5]: r['tr'] for r in catalog['translations']
             if r['asset'] == ASSET and r['pointer'].endswith('/name')}
    result = {ASSET + '.patch': compatibility(names)}
    raw = (tools / 'quest_fallbacks.json').read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(raw).hexdigest() != '1d6b6048e1f96dd96335e3a3c5809deef2c23bc6f1f57b805e27341bd8c79999':
        raise ValueError('Unreviewed quest or connection fields')
    for asset, rows in json.loads(raw).items():
        result[asset] = [[dict(op='test', path=p, value=en), dict(op='replace', path=p, value=tr)]
                         for p, (en, tr) in rows.items()]
    return result
