"""Check merchant text, item cards, script guards and shop-specific labels."""
import argparse
from pathlib import Path, PurePosixPath
import re

from build_validate import parse_jsonc
from plan_translation import read
from production_cards import _read_pinned, shared_display_batches
from qa_integrity import Terminology, validate_format
from write_build_evidence import verify_source

TOOLS = Path(__file__).resolve().parent
DIALOG = {'dialog/merchant.config', 'dialog/oremerchant.config'}
STOCK = 'npcs/merchantpools.config'
EASEL = 'interface/easel/signstoregui.config'
WINDOW = re.compile(r'/(interactData/paneLayoutOverride|scriptConfig/(merchant/paneLayoutOverride|guiConfig/gui))'
                    r'/windowtitle/(title|subtitle)')
INSPECTION = re.compile(r'/(apex|avian|floran|glitch|human|hylotl|novakid|slimeperson|generic)Description')


def is_display(asset, path):
    if asset in DIALOG:
        return path.split('/')[-1].isdigit()
    if asset.endswith('.npctype'):
        return bool(WINDOW.fullmatch(path) or
                    (path.startswith('/scriptConfig/dialog/') and path.split('/')[-1].isdigit()))
    if asset.startswith('interface/') and asset.endswith('.config'):
        return (path.startswith(('/gui/', '/paneLayout/', '/tooltip/')) and
                path.rsplit('/', 1)[-1] in ('title', 'subtitle', 'caption', 'tabTitle', 'value', 'hint'))
    if asset.endswith('.weaponability'):
        return path == '/ability/name'
    if asset.endswith('.codex'):
        return path in ('/title', '/description') or bool(re.fullmatch(r'/contentPages/\d+', path))
    if asset == 'blueprint.config':
        return path == '/description'
    if asset.endswith('.object') and (WINDOW.fullmatch(path) or INSPECTION.fullmatch(path) or path == '/subtitle'):
        return True
    if asset.endswith('.activeitem') and path in ('/altAbility/name', '/upgradeParameters2/altAbility/name',
                                                '/primaryAbility/name'):
        return True
    return (asset.endswith(('.object', '.item', '.activeitem', '.augment', '.back', '.chest', '.legs',
                            '.head', '.consumable', '.currency', '.flashlight', '.instrument',
                            '.liqitem', '.matitem', '.miningtool', '.thrownitem'))
            and path in ('/shortdescription', '/description'))


def validate(source):
    data = _read_pinned(TOOLS, 'v131_translations.json')
    if (data['translation_version'] != '0.131.0-beta' or
            data['source_commit'] != read(TOOLS / 'ceviriler.json')['source_commit']):
        raise ValueError('Unexpected merchant revision')
    terms = Terminology(read(TOOLS / 'locked_terms.json'))
    rules = read(TOOLS / 'rules/text_integrity.json')
    shared_display_batches(data)
    paths = set(data['display']) | set(data['cards'])
    if len(paths) != len({a.casefold() for a in paths}):
        raise ValueError('Case collision in vendor assets')
    for asset in paths:
        if (PurePosixPath(asset).is_absolute() or '\\' in asset or '..' in PurePosixPath(asset).parts
                or asset == STOCK or asset.endswith(('.lua', '.patch', '.recipe'))):
            raise ValueError('Unexpected shop asset: ' + asset)
        for key, pair in data['display'].get(asset, {}).items():
            if not is_display(asset, key) or pair['en'] == pair['tr']:
                raise ValueError('Unexpected or unchanged merchant text: ' + asset + key)
            row = dict(asset=asset, pointer=key, **pair)
            terms.validate(row)
            validate_format(row, rules)
        if asset in data['cards']:
            card = data['cards'][asset]
            if (set(card) - {'rarity', 'slots'} or not isinstance(card.get('rarity'), str)
                    or not isinstance(card.get('slots', 1), int) or card.get('slots', 1) < 1):
                raise ValueError('Unexpected card: ' + asset)
            path = source / asset
            if path.is_file():
                obj = parse_jsonc(path.read_text(encoding='utf-8-sig'))
                obj = obj.get('itemConfig', obj) if asset.endswith('.codex') else obj
                if obj['rarity'] != card['rarity'] or ('slots' in card and obj['slotCount'] != card['slots']):
                    raise ValueError('Unmatched stock: ' + asset)
    if not (source / (STOCK + '.patch')).is_file():
        raise ValueError('Missing FU merchant pools')
    return len(paths)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    directory = parser.parse_args().source.resolve()
    verify_source(directory)
    print('v0.131 merchant assets PASS', validate(directory))
