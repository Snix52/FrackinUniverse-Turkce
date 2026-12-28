"""Guarded presentation patches for FU screens."""
import json
from pathlib import Path

from companion_labels import companion_labels

LABELS = json.loads(Path(__file__).with_name('character_labels.json').read_text(encoding='utf8'))
CREATOR = 'interface/windowconfig/charcreation.config'
DESC = '/charCreationTooltip/description'
PANEL = '/interface/title/charactercreation.png'
TERMS = {
    'beak': 'Gaga', 'beard style': 'Sakal Stili', 'belly colour': 'Karın Rengi',
    'body colour': 'Gövde Rengi', 'brand': 'Damga', 'carapace': 'Sırt Kabuğu',
    'core colour': 'Çekirdek Rengi', 'crest': 'Tepe Tüyü', 'detail': 'Ayrıntı',
    'detail colour': 'Detay Rengi', 'ears': 'Kulaklar', 'eye colour': 'Göz Rengi',
    'feather colour': 'Tüy Rengi', 'fin colour': 'Yüzgeç Rengi', 'fins': 'Yüzgeçler',
    'flower colour': 'Çiçek Rengi', 'fluff': 'İnce Tüyler', 'foliage': 'Yapraklar',
    'fur colour': 'Kürk Rengi', 'gas colour': 'Gaz Rengi', 'gem': 'Kristal',
    'gem colour': 'Kristal Rengi', 'hair': 'Saç', 'hair colour': 'Saç Rengi',
    'hair style': 'Saç Stili', 'head mod': 'Baş Modeli', 'hide colour': 'Deri Rengi',
    'horn style': 'Boynuz Tipi', 'horns': 'Boynuzlar', 'leaf colour': 'Yaprak Rengi',
    'legwear': 'Pantolon', 'legwear colour': 'Pantolon Rengi', 'lights colour': 'Işık Rengi',
    'marking colour': 'Desen Rengi', 'markings': 'Desenler', 'paint colour': 'Boya Rengi',
    'personality': 'Duruş', 'plate colour': 'Plaka Rengi', 'plumage': 'Tüy Biçimi',
    'scale colour': 'Pul Rengi', 'setae colour': 'Kıl Rengi', 'shell': 'Kabuk',
    'shirt': 'Gömlek', 'shirt colour': 'Gömlek Rengi', 'skin colour': 'Ten Rengi',
    'underwear': 'İç Çamaşırı',
}


def compact(text):
    # Keep every stat, color tag and word. Let the wider tooltip wrap within
    # each section instead of spending a separate line per perk or heading.
    sections = []
    for block in text.split('\n\n'):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if lines:
            sections.append(' '.join(lines[:2]) + ''.join('  |  ' + line for line in lines[2:]))
    return '\n'.join(sections[:2]) + '\n\n' + '\n\n'.join(sections[2:])


def pair(path, source, value):
    return [{'op': 'test', 'path': path, 'value': source},
            {'op': 'replace', 'path': path, 'value': value}]


def creator_layout():
    mask = {'type': 'image', 'position': [179, 327], 'zlevel': 2,
            'file': PANEL + '?crop=20;236;150;247?replace;102f64ed=102f64ff?scalenearest=1.28'}
    title = {'type': 'label', 'position': [262, 329], 'zlevel': 3, 'hAnchor': 'mid',
             'value': '^#d6e6ff;KARAKTER OLUŞTUR', 'fontSize': 12}
    return [[{'op': 'test', 'path': '/paneLayout/background/fileBody', 'value': PANEL},
             {'op': 'test', 'path': '/paneLayout/fuTrHeader', 'inverse': True},
             {'op': 'test', 'path': '/paneLayout/fuTrTitle', 'inverse': True},
             {'op': 'add', 'path': '/paneLayout/fuTrHeader', 'value': mask},
             {'op': 'add', 'path': '/paneLayout/fuTrTitle', 'value': title}],
            pair('/paneLayout/labelToggleClothing/value', 'Kıyafetleri göster', 'Giysileri göster'),
            pair('/paneLayout/btnToggleClothing/position', [226, 215], [222, 215]),
            pair('/paneLayout/mode/buttons/1/data/description',
                 'Hayatta kalmak için ye; ölünce eşyaların düşer.',
                 'Yemek gerekir. Ölünce eşyaların düşer.')]


COCKPIT = 'interface/cockpit/cockpit.config'
RACIALIZER = 'interface/objectcrafting/fu_racializer/fu_racializer.config'
ROUTER = 'interface/kheAA/kheAA_router/kheAA_routerGui.config'


def optional_description(asset, patch):
    # FU can supply tooltip text for external species with their own controls.
    if asset.startswith('species/') and asset.endswith('.species') and asset not in LABELS:
        for group in patch:
            if (len(group) == 2 and group[0].get('path') == DESC
                    and group[0].get('op') == 'test' and group[1].get('op') == 'replace'
                    and group[1].get('path') == DESC):
                value = group[1]['value']
                if isinstance(value, str) and '\n' in value:
                    return value
    return None


def layout_batches(asset, patch):
    if asset == COCKPIT:
        # Workshop 2854928268 replaces the whole array and drops level six.
        path = '/objectThreatText/available'
        original = ['None', 'Moderate', 'Risky', 'Dangerous', 'Extreme', 'Lethal']
        labels = ['Yok', 'Orta', 'Riskli', 'Tehlikeli', 'Aşırı', 'Ölümcül']
        if not all(pair(f'{path}/{i}', key, labels[i]) in patch for i, key in enumerate(original)):
            raise ValueError('Unexpected FU threat labels')
        return [pair(path, ['Yok <T3', 'Düşük T3', 'Orta T4', 'Tehlikeli T5', 'Ekstrem T6'], labels)]
    if asset == RACIALIZER:
        return [pair('/gui/lblCost/position', [112, 38], [108, 38])]
    if asset == ROUTER:
        # Leave a margin for the locked caption in both button states.
        root = '/gui/roundRobinSlotMode/'
        batch = [{'op': 'test', 'path': root + 'caption', 'value': 'Yuvaya Böl'}]
        for key in ('base', 'baseImage', 'baseImageChecked'):
            state = 'Checked' if key == 'baseImageChecked' else ''
            image = '/interface/kheAA/kheAA_router/slotItemGrey' + state + '.png'
            batch.extend(pair(root + key, image, image + '?scalenearest=1.14;1'))
        return [batch]
    if asset == CREATOR:
        return creator_layout()
    if asset not in LABELS:
        value = optional_description(asset, patch)
        return [] if value is None else [pair(DESC, value, compact(value).rstrip())]
    result = []
    for i, label in enumerate(LABELS[asset]):
        if not label or i == 8:
            continue  # the species name is not an appearance control
        translated = TERMS[label.lower().replace('color', 'colour')]
        path = '/charGenTextLabels/' + str(i)
        result.append(pair(path, label, translated))
        for alternate in companion_labels(asset, path, label, translated):
            result.append(pair(path, alternate, translated))
    text = next(batch[1]['value'] for batch in patch if batch[0]['path'] == DESC)
    if asset == 'species/nightar.species':
        # Steam can expose the base description instead of FU's overlay.
        # Accept only the reviewed alternate sentence and its CRLF form.
        source = next(batch[0]['value'] for batch in patch if batch[0]['path'] == DESC)
        original = '^green;Physical Res. +^reset; and ^green;Damage +^reset;'
        if source.count(original) != 1:
            raise ValueError('Nightar source variant drift')
        base = source.replace(original, 'Increases ^green;Physical Res.^reset; and ^green;Damage^reset;')
        for variant in (base, base.replace('\n', '\r\n')):
            result.append(pair(DESC, variant, text))
    result.append(pair(DESC, text, compact(text)))
    return result


def strip_layout(asset, operations):
    """Verify the exact presentation suffix before counting catalog fields."""
    if (asset not in LABELS and asset not in (CREATOR, COCKPIT, RACIALIZER, ROUTER)
            and optional_description(asset, operations) is None):
        return operations
    suffix = layout_batches(asset, operations)
    if operations[-len(suffix):] != suffix:
        raise ValueError('Character layout mismatch: ' + asset)
    return operations[:-len(suffix)]
