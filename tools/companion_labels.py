"""Exact localized variants from Workshop 2854928268, 2534863247 and Steam FU 6.5.8."""

import hashlib
import json
from pathlib import Path

from production_cards import _read_pinned


_costs = json.loads(Path(__file__).with_name('research_requirements_translations.json').read_bytes())
if hashlib.sha256(json.dumps(_costs, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode('utf8')).hexdigest() != 'ec8c99250431fd97b26eb663bfcfa8141deaf6d5c6908d4f18da79746b522854':
    raise ValueError('Research inventory revision drift')
COST_IDS = _costs['ids']
COST_FIELDS = {(row['asset'], row['pointer']): (row['en'], row['tr'])
               for row in _costs['translations']}

# Asset -> (upstream name, catalog name, companion localization).
LABELS = {
    'items/generic/crafting/durasteelore.item': ('Durasteel Ore', 'Durasteel Cevheri', 'Çelik Cevheri'),
    'items/generic/crafting/feroziumore.item': ('Ferozium Ore', 'Ferozium Cevheri', 'Ferozyum Cevheri'),
    'items/generic/crafting/solariumore.item': ('Solarium Ore', 'Solarium Cevheri', 'Solaryum Cevheri'),
    'items/generic/crafting/moonstoneore.item': ('Telebrium Crystal', 'Telebrium Kristali', 'Aytaşı Cevheri'),
    'items/generic/crafting/triangliumore.item': ('Trianglium Ore', 'Trianglium Cevheri', 'Triangliyum Cevheri'),
    'items/generic/crafting/violiumore.item': ('Violium Ore', 'Violium Cevheri', 'Violyum Cevheri'),
    # Steam FU 6.5.8 uses different capitalization from the pinned Git source.
    'items/materials/penumbradirtmaterial.matitem': ('Umbral Dirt', 'Gölgeli Toprak', 'Umbral dirt'),
    'items/materials/penumbrastonematerial.matitem': ('Umbral Stone', 'Gölgeli Taş', 'Umbral stone'),
    'items/armors/backitems/breathprotection/breathprotection.back': ('Breathing EPP', "Solunum EPP'si", 'Oksijen ÇKP'),
    'items/armors/backitems/coldprotection/coldprotection.back': ('Heating EPP', "Isıtma EPP'si", 'Isıtma ÇKP Yükseltmesi'),
    'items/armors/backitems/heatprotection/heatprotection.back': ('Cooling EPP', "Soğutma EPP'si", 'Soğutma ÇKP Yükseltmesi'),
    'items/armors/backitems/lanternstick/lanternstick.back': ('Lantern Stick', 'Fener Çubuğu', 'Fener Sopası'),
    'items/armors/backitems/radiationprotection/radiationprotection.back': ('Radiation EPP', "Radyasyon EPP'si", 'Radyasyon ÇKP Yükseltmesi'),
    'items/generic/crafting/alienwoodsap.item': ('Xenophagic Substance', 'Ksenofajik Madde', 'Uzaylı Ağaç Özü'),
    'items/generic/crafting/cellmateria.item': ('Cell Material', 'Hücre Materyali', 'Hücre Malzemesi'),
    'items/generic/crafting/inferiorbrain.item': ('Inferior Brain', 'Düşük Kaliteli Beyin', 'Kalitesiz Beyin'),
    'items/generic/crafting/siliconboard.item': ('Silicon Board', 'Silisyum Devre Kartı', 'Silikon Plaka'),
    'items/generic/crafting/silverbar.item': ('Silver Bar', 'Gümüş Külçesi', 'Gümüş Külçe'),
    'items/generic/mechparts/arm/mecharmdrill.item': ('Tungsten Drill Arm', 'Tungsten Matkap Kolu', 'Matkap Meka Kolu'),
    'items/generic/mechparts/arm/mecharmshielddrone.item': ('War Ward Mech Arm', 'War Ward Mech Kolu', 'Kalkan Dron Meka Kolu'),
    'items/liquids/oil.liqitem': ('Oil', 'Yağ', 'Katran'),
    'items/materials/sand.matitem': ('Loose Silt', 'Gevşek Mil', 'Gevşek Kum'),
}


# Workshop 2534863247 also writes the names of individual upgrade stages.
STAGE_LABELS = {
    ('objects/crafting/upgradeablecraftingobjects/craftingwheel/craftingwheel.object', '/shortdescription'):
        ('^orange;Spinning Wheel^white;', '^orange;Çıkrık^reset;', '^orange;Çıkrık^white;'),
    ('objects/crafting/upgradeablecraftingobjects/craftingwheel/craftingwheel.object', '/upgradeStages/0/itemSpawnParameters/shortdescription'):
        ('^orange;Spinning Wheel^white;', '^orange;Çıkrık^reset;', '^orange;Çıkrık^white;'),
    ('objects/crafting/upgradeablecraftingobjects/craftingwheel/craftingwheel.object', '/upgradeStages/1/itemSpawnParameters/shortdescription'):
        ('^orange;Sewing Machine^white;', '^orange;Dikiş Makinesi^reset;', '^orange;Dikiş Makinesi^white;'),
    ('objects/crafting/upgradeablecraftingobjects/craftingfurniture/craftingfurniture.object', '/shortdescription'):
        ('^orange;Wooden Workbench^white;', '^orange;Ahşap Tezgâh^reset;', '^orange;Ahşap Tezgah^white;'),
    ('objects/crafting/upgradeablecraftingobjects/craftingfurniture/craftingfurniture.object', '/upgradeStages/0/itemSpawnParameters/shortdescription'):
        ('^orange;Wooden Workbench^white;', '^orange;Ahşap Tezgâh^reset;', '^orange;Ahşap Tezgah^white;'),
    ('objects/crafting/upgradeablecraftingobjects/craftingfurniture/craftingfurniture.object', '/upgradeStages/1/itemSpawnParameters/shortdescription'):
        ('^orange;Industrial Workbench^white;', '^orange;Endüstriyel Tezgâh^reset;', '^orange;Endüstriyel Tezgah^white;'),
    ('objects/crafting/upgradeablecraftingobjects/inventorstable/inventorstable.object', '/shortdescription'):
        ("^orange;Inventor's Table^white;", '^orange;Mucit Tezgâhı^reset;', '^orange;Mucidin Masası^white;'),
    ('objects/crafting/upgradeablecraftingobjects/inventorstable/inventorstable.object', '/upgradeStages/0/itemSpawnParameters/shortdescription'):
        ("^orange;Inventor's Table^white;", '^orange;Mucit Tezgâhı^reset;', '^orange;Mucidin Masası^white;'),
    ('objects/crafting/upgradeablecraftingobjects/inventorstable/inventorstable.object', '/upgradeStages/1/itemSpawnParameters/shortdescription'):
        ("^orange;Engineer's Table^white;", '^orange;Mühendis Tezgâhı^reset;', '^orange;Mühendisin Masası^white;'),
    ('objects/crafting/upgradeablecraftingobjects/inventorstable/inventorstable.object', '/upgradeStages/2/itemSpawnParameters/shortdescription'):
        ("^orange;Architect's Table^white;", '^orange;Mimar Tezgâhı^reset;', '^orange;Mimarın Masası^white;'),
    ('objects/crafting/upgradeablecraftingobjects/craftinganvil/craftinganvil.object', '/shortdescription'):
        ('^orange;Anvil^white;', '^orange;Örs^reset;', '^orange;Örs^white;'),
    ('objects/crafting/upgradeablecraftingobjects/craftinganvil/craftinganvil.object', '/upgradeStages/0/itemSpawnParameters/shortdescription'):
        ('^orange;Anvil^white;', '^orange;Örs^reset;', '^orange;Örs^white;'),
    ('objects/crafting/upgradeablecraftingobjects/craftinganvil/craftinganvil.object', '/upgradeStages/1/itemSpawnParameters/shortdescription'):
        ('^orange;Forge^white;', '^orange;Dövme Ocağı^reset;', '^orange;Demirci Ocağı^white;'),
    ('objects/crafting/upgradeablecraftingobjects/craftinganvil/craftinganvil.object', '/upgradeStages/2/itemSpawnParameters/shortdescription'):
        ('^orange;Replicator^white;', '^orange;Çoğaltıcı^reset;', '^orange;Çoğaltıcı^white;'),
    ('items/armors/backitems/breathprotection/breathprotection.back', '/shortdescription'):
        ('Breathing EPP', "Solunum EPP'si", 'EPP Soluma Modülü'),
    ('objects/upgrade/techconsole/techconsole.object', '/shortdescription'):
        ('Tech Console', 'Tech Konsolu', 'Teknoloji Konsolu'),
    ('items/generic/crafting/siliconboard.item', '/shortdescription'):
        ('Silicon Board', 'Silisyum Devre Kartı', 'Silikon Levha'),
    ('items/materials/sand.matitem', '/shortdescription'):
        ('Loose Silt', 'Gevşek Mil', 'Alüvyon'),
    ('items/generic/crafting/goldbar.item', '/shortdescription'):
        ('Gold Bar', 'Altın Külçe', 'Altın Külçesi'),
    ('items/generic/crafting/moltencore.item', '/shortdescription'):
        ('Molten Core', 'Erimiş Çekirdek', 'Eriyik Çekirdek'),
    ('items/generic/crafting/prisiliteore.item', '/shortdescription'):
        ('Prism Shard', 'Prizma Parçası', 'Prizma Kırığı'),
    ('items/generic/crafting/biosample.item', '/shortdescription'):
        ('Bio Sample', 'Biyolojik Örnek', 'Biolojik Numune'),
    ('items/generic/crafting/plutoniumore.item', '/shortdescription'):
        ('Plutonium Ore', 'Plütonyum Cevheri', 'Plutonyum Cevheri'),
}


_texts = json.loads(Path(__file__).with_name('companion_texts.json').read_bytes())
if hashlib.sha256(json.dumps(_texts, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode('utf8')).hexdigest() != 'f44cf19d90ce9da3eeb014f399074cd588e05036c29be43ddc941ffce148edee':
    raise ValueError('Companion text revision drift')
TEXT_ALIASES = {}
for asset, path, source, translation, alternate in _texts:
    key = (asset, path, source, translation)
    TEXT_ALIASES[key] = TEXT_ALIASES.get(key, ()) + (alternate,)


def _reviewed_aliases():
    # Preserve exact-match compatibility when a signed edit changes the target
    # of an existing rule. The historical text and its aliases stay immutable.
    revision = _read_pinned(Path(__file__).parent, 'v132_translations.json')
    result = {}
    for edit in revision['edits']:
        field = edit['asset'], edit['pointer'], edit['en']
        previous = (*field, edit['previous'])
        if previous in TEXT_ALIASES:
            result[(*field, edit['tr'])] = TEXT_ALIASES[previous]
    return result


REVIEWED_ALIASES = _reviewed_aliases()


def companion_labels(asset, path, source, translation):
    key = asset, path, source, translation
    aliases = TEXT_ALIASES.get(key, REVIEWED_ALIASES.get(key))
    if aliases is not None:
        return aliases
    if path == '/shortdescription' and COST_FIELDS.get((asset, path)) == (source, translation):
        return tuple(_costs['aliases'].get(asset, ()))
    entries = [STAGE_LABELS.get((asset, path))]
    if path == '/shortdescription':
        entries.append(LABELS.get(asset))
    return tuple(entry[2] for entry in entries if entry and entry[:2] == (source, translation))
