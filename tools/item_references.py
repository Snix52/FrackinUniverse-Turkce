"""Cross-check searchable item names in quests, research and radio messages."""
import re
from collections import defaultdict

COLOR = re.compile(r'\^[^;\n]+;')
MARKED = re.compile(r'\^(?:orange|green|yellow|cyan|blue|#\w+);([^^\n]+)\^reset;')
# Also check uncoloured agriculture and construction names in research prose.
PLANTS = re.compile(r'\b(gold shroom|aquapod|blister pod|energiflower|algae|energy ?wood)s?\b', re.I)
QUEST = 'quests/fu_questlines/'
TURN_IN = '/scriptConfig/turnInDescription'
# These five FU templates all say "Armorworks". Their gatherItem IDs differ.
DELIVERIES = {
    'electronics': ('powerstation', 'Elektronik Merkezi'),
    'greenhouse': ('designlab', 'Sera'),
    'tinkertable': ('nanofabricator', 'İnce İşçilik Tezgâhı'),
    'growingtray': ('fu_growingtray', 'Yetiştirme Tepsisi'),
    'woodencentrifuge': ('woodencentrifuge', 'Ahşap Santrifüj'),
}
# Check production steps against the recipe group, not obsolete quest prose.
RECIPES = {
    'genetics/create_miraclegrass': ('gene design lab', 'Sera', 'designlab/crops2/miraclegrassseed', 'designlab1', 'miraclegrassseed'),
    'genetics/create_ignuschili': ('gene design lab', 'Botanik Laboratuvarı', 'designlab/throwableplants1/ignuschiliseed', 'designlab2', 'ignuschiliseed'),
    'genetics/fuquest_oonforta': ('greenhouse', 'Botanik Laboratuvarı', 'designlab/utilityplants1/oonforta', 'designlab2', 'oonfortaseed'),
    'physics/create_protocite': ('fission furnace', 'Endüstriyel Fırın', 'craftingfurnace/protocitebar', 'craftingfurnace2', 'protocitebar'),
    'physics/create_tritium': ('fission reactor', 'Atomik Fırın', 'craftingfurnace/tritium', 'craftingfurnace3', 'tritium'),
}
OVERRIDES = {(QUEST + 'tutorial/vinj/create_' + name + '.questtemplate', TURN_IN, 'armorworks'): tr
             for name, (_, tr) in DELIVERIES.items()}
OVERRIDES.update({(QUEST + 'science/' + path + '.questtemplate', '/text', key): tr
                  for path, (key, tr, *_) in RECIPES.items()})
BOARD = QUEST + 'science/electronics/create_circuitboard.questtemplate'
OVERRIDES[BOARD, '/text', 'matter assembler'] = 'İmalat Tezgâhı'
OVERRIDES[BOARD, '/text', 'copper wire'] = 'Bakır Kablo'
OVERRIDES[QUEST + 'science/physics/create_tritium.questtemplate', '/text', 'power station'] = 'Trityum Çubuğu'
# This is the command to research other uses for wood, not the currency.
OVERRIDES[('radiomessages/exploration.radiomessages', '/pickupWood/text', 'research')] = 'Araştır'
# Corruption here is a biome, not the material with the same English name.
OVERRIDES[('zb/researchTree/fu_geology.config', '/strings/research/metals_lasombrium/1', 'corruption')] = 'Yozlaşma'


def normalize(value):
    return ' '.join(COLOR.sub('', value).casefold().replace('\u0307', '').split())


def occurs(name, text):
    base = normalize(name)
    forms = [base]
    # Turkish plurals and possessive endings on compound nouns.
    if base.endswith(('ı', 'i', 'u', 'ü')):
        stem = base[:-1]
        if stem.endswith('s') and stem[-2:-1] in 'aeıioöuü':
            stem = stem[:-1]
            forms.extend(stem + suffix for suffix in ('nı', 'ni', 'nu', 'nü'))
        if stem.endswith('ğ'):
            stem = stem[:-1] + 'k'
        forms.extend(stem + suffix for suffix in ('ları', 'leri'))
        forms.extend(stem + suffix for suffix in ('ını', 'ini', 'unu', 'ünü'))
    if base.endswith(('k', 'ç', 'p', 't')):
        forms.append(base[:-1] + {'k': 'ğ', 'ç': 'c', 'p': 'b', 't': 'd'}[base[-1]])
    return any(re.search(r'(?<!\w)' + re.escape(form) + r"(?:['’]?[a-zçğıöşü]{0,7})(?!\w)", text)
               for form in forms)


def check_references(rows):
    names = defaultdict(set)
    for r in rows:
        if r['asset'].startswith(('objects/', 'items/', 'spawners/')) and r['pointer'].endswith('/shortdescription'):
            key = normalize(r['en'])
            if len(key) >= 5:
                names[key].add(normalize(r['tr']))
    count = 0
    for r in rows:
        if not r['asset'].startswith(('quests/', 'zb/researchTree/', 'radiomessages/')):
            continue
        tr = normalize(re.sub(r'\b[A-ZÇĞİÖŞÜ]+\b', lambda m: m[0].replace('I', 'ı'), r['tr']))
        if r['asset'].startswith('zb/researchTree/'):
            for term in PLANTS.findall(COLOR.sub('', r['en'])):
                key = normalize(term).replace('energywood', 'energy wood')
                if not any(occurs(name, tr) for name in names.get(key, ())):
                    raise ValueError(f"Research item mismatch: {r['asset']}{r['pointer']} {term}")
                count += 1
        for marked in MARKED.findall(r['en']):
            key = normalize(marked)
            if key not in names:
                key = key.removesuffix('s')
            override = OVERRIDES.get((r['asset'], r['pointer'], key))
            choices = {override} if override else names.get(key)
            if not choices:
                continue
            if r['asset'] == BOARD and r['pointer'] == '/text' and key == 'silicon':
                if 'silisyum' not in map(normalize, MARKED.findall(r['tr'])):
                    raise ValueError('Inventory reference mismatch: Silicon ingredient')
            if not any(occurs(name, tr) for name in choices):
                raise ValueError(f"Inventory reference mismatch: {r['asset']}{r['pointer']} {marked} -> {sorted(choices)}")
            count += 1
    return count


def check_targets(source, parse, rows):
    def load(path):
        return parse((source / path).read_text(encoding='utf-8-sig'))

    expected = {QUEST + 'tutorial/vinj/create_' + name + '.questtemplate': item
                for name, (item, _) in DELIVERIES.items()}
    expected[BOARD] = 'siliconboard'
    patch = load('recipes/furnace3/ingredients/siliconboard.recipe.patch')
    edits = {op['path']: op.get('value') for op in patch if op['op'] in ('add', 'replace')}
    if (edits.get('/input/0/item'), edits.get('/input/1/item'), edits.get('/groups/0')) != (
            'ff_silicon', 'wire', 'prototyper1'):
        raise ValueError('Silicon Board ingredients or station changed')
    machine = load('objects/crafting/matterassembler/prototyper.object')
    if 'prototyper1' not in machine['upgradeStages'][0]['interactData']['filter']:
        raise ValueError('Machining Table filter changed')
    for path, (_, _, recipe, group, item) in RECIPES.items():
        data = load('recipes/' + recipe + '.recipe')
        if group not in data['groups'] or data['output']['item'] != item:
            raise ValueError('Quest recipe changed: ' + recipe)
        expected[QUEST + 'science/' + path + '.questtemplate'] = item
    for path, item in expected.items():
        if item not in {c.get('itemName') for c in load(path)['scriptConfig']['conditions']}:
            raise ValueError('Quest target changed: ' + path)
    for item, label in DELIVERIES.values():
        candidates = [r for r in rows if r['pointer']=='/shortdescription'
                      and normalize(r['tr']) == normalize(label) and r['asset'].endswith('.object')]
        if not any(load(r['asset']).get('objectName') == item for r in candidates):
            raise ValueError('Quest inventory target missing: ' + item)


# Vanilla IDs and names used by FU quests, including the companion TR patch.
EXTERNAL_NAMES = {
    'wire': 'Bakır Kablo', 'potato': 'Patates', 'cookedalienmeat': 'Pişmiş Biftek',
    'liquidoil': 'Yağ', 'fuscienceresource': 'Araştırma', 'blackglass': 'Siyah Cam',
    'flowerred': 'Kırmızı Çiçek',
}


def check_gather_items(source, parse, rows):
    names = dict(EXTERNAL_NAMES)
    quests = defaultdict(list)
    for row in rows:
        path = row['asset']
        if path.endswith('.questtemplate'):
            quests[path].append(row['tr'])
        if row['pointer'] != '/shortdescription' or not path.startswith(('items/', 'objects/', 'bees/')):
            continue
        file = source / path
        item = parse(file.read_text(encoding='utf-8-sig')) if file.is_file() else {}
        key = item.get('itemName') or item.get('objectName')
        if not key and path.endswith('.item'):
            key = file.stem
        if key:
            names[key] = row['tr']
    checked = 0
    for path, messages in quests.items():
        file = source / path
        if not file.is_file():
            continue
        config = parse(file.read_text(encoding='utf-8-sig')).get('scriptConfig', {})
        for condition in config.get('conditions', []):
            if not isinstance(condition, dict) or not condition.get('itemName'):
                continue
            key = condition['itemName']
            # The hidden objective in this story quest would reveal the boss.
            if path.endswith('/shoggoth_defeat.questtemplate') and key == 'shoggothflesh':
                continue
            if key not in names or not occurs(names[key], normalize(' '.join(messages))):
                raise ValueError(f'Quest target name mismatch: {path} {key} {names.get(key)}')
            checked += 1
    return checked
