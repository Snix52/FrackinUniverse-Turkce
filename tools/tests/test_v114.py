"""Starting items and compatibility with other tooltip mods."""
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import generate_v114 as gate
from generate_v114 import build, read
from write_build_evidence import verified_patch_fields


class StartingItemTests(unittest.TestCase):
    def test_catalog_and_tooltips_are_reviewed_together(self):
        manifest = read(TOOLS / 'v114_translations.json')
        catalog = read(TOOLS / 'ceviriler.json')
        gate.validate_manifest(manifest, catalog)
        with self.assertRaisesRegex(ValueError, 'tooltip drift'):
            gate.validate_manifest(dict(manifest, tooltips={}), catalog)
        for row in manifest['translations']:
            self.assertTrue(build.allowed(row['asset'], row['pointer']))
            for key in ('/rarity', '/slotCount', '/tooltipFields', '/itemName', '/category'):
                self.assertFalse(build.allowed(row['asset'], key))

    def test_tooltip_guards_do_not_block_the_name(self):
        asset = 'objects/irradium/irradiumchestlarge.object'
        row = dict(pointer='/shortdescription', en='Irradium Chest', tr='Irradium Sandığı')
        patch = build.translation_patch(asset, [row])
        self.assertEqual(verified_patch_fields(asset + '.patch', patch), 1)
        for bad in [patch[:-1], patch[:-1] + [patch[-1][1:]], patch + [patch[-1]]]:
            with self.assertRaises(ValueError):
                verified_patch_fields(asset + '.patch', bad)
        data = dict(shortdescription=row['en'], rarity='rare', slotCount=32)
        result = build.simulate(data, patch)
        self.assertEqual(result, dict(data, shortdescription=row['tr'],
                                     tooltipFields=dict(rarityLabel='Nadir', slotCountLabel='32 yuva')))
        for other in [dict(slotCount=64), dict(rarity='legendary'), dict(tooltipFields={}),
                      dict(tooltipFields={'customLabel': 'Another mod'})]:
            source = dict(data, **other)
            self.assertEqual(build.simulate(source, patch), dict(source, shortdescription=row['tr']))

    def test_multiline_tricorder_and_no_spurious_slots(self):
        row = next(r for r in read(TOOLS / 'v114_translations.json')['translations']
                   if r['asset'].endswith('statustablet.activeitem') and r['pointer']=='/description')
        patch = build.translation_patch(row['asset'], [row])
        for linebreak in ('\n', '\r\n'):
            data = dict(description=row['en'].replace('\n', linebreak), rarity='essential')
            result = build.simulate(data, patch)
            self.assertEqual(result['description'], row['tr'])
            self.assertEqual(result['tooltipFields'], dict(rarityLabel='Temel'))
