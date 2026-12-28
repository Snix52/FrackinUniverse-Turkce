"""Load original game assets explicitly shipped alongside translation patches."""
from __future__ import annotations

import json
from pathlib import Path, PurePosixPath


def load_custom_assets(tools: Path) -> dict[str, bytes]:
    manifest = tools / 'custom_assets.json'
    root = tools / 'custom_assets'
    if not manifest.is_file():
        if root.exists():
            raise ValueError('Custom assets exist without a manifest')
        return {}

    specs = json.loads(manifest.read_text(encoding='utf-8'))['assets']
    if not isinstance(specs, list) or not specs or len(specs) != len(set(specs)):
        raise ValueError('Invalid custom asset inventory')
    files = {}
    for name in specs:
        if (not isinstance(name, str) or not name or '\\' in name
                or PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts):
            raise ValueError('Unsafe custom asset path: ' + repr(name))
        source = root.joinpath(*PurePosixPath(name).parts)
        if not source.is_file() or source.is_symlink():
            raise ValueError('Missing or symlinked custom asset: ' + name)
        files[name] = source.read_bytes()
    discovered = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    if discovered != set(files):
        raise ValueError('Unlisted custom assets: ' + repr(sorted(discovered - set(files))))
    from item_tooltips import equipment_patches
    from crafting_cards import category_batches, crafting_patches
    labels = equipment_patches(tools)
    labels.update(crafting_patches(tools))
    labels.update(inspection_patches(tools))
    if files.keys() & labels.keys():
        raise ValueError('Duplicate equipment label patch')
    categories = 'items/categories.config.patch'
    if categories in files and labels:
        batches = json.loads(files[categories]) + category_batches()
        files[categories] = json.dumps(batches, ensure_ascii=False).encode('utf8')
    files.update(labels)
    return files


# FU's Slime patches still target pre-move paths for these five vanilla clues.
CLUE_OBJECTS = {
    'floran': ('championspeardisplay', 'floranhunterpainting', 'ixolingpike'),
    'glitch': ('glitchchess',),
    'hylotl': ('pagodaaquarium',),
}


def inspection_patches(tools: Path) -> dict[str, bytes]:
    manifest = tools / 'v123_translations.json'
    if not manifest.is_file():
        return {}
    pointer = '/slimepersonDescription'
    rows = {r['asset']: r for r in json.loads(manifest.read_text(encoding='utf-8'))['translations']
            if r['pointer'] == pointer}
    patches = {}
    for species, objects in CLUE_OBJECTS.items():
        for name in objects:
            relative = f'{species}/{name}/{name}.object'
            source = 'objects/' + relative
            row = rows.get(source)
            if not row or row.get('qa', {}).get('source_patch') != source + '.patch':
                raise ValueError('Missing FU inspection source: ' + source)
            identity = {'op': 'test', 'path': '/objectName', 'value': name}
            batches = [
                [identity, {'op': 'test', 'path': pointer, 'inverse': True},
                 {'op': 'add', 'path': pointer, 'value': row['tr']}],
                [identity, {'op': 'test', 'path': pointer, 'value': row['en']},
                 {'op': 'replace', 'path': pointer, 'value': row['tr']}],
            ]
            patches['objects/clues/' + relative + '.patch'] = json.dumps(
                batches, ensure_ascii=False, indent=2).encode('utf8')
    return patches
