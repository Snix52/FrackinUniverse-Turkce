"""Regression checks for names players must find and the new visible fields."""
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import generate_v115 as gate
from item_references import BOARD, check_references


class InventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = gate.read(TOOLS / 'ceviriler.json')
        cls.rows = cls.catalog['translations']

    def test_pinned_inventory(self):
        manifest = gate.read(TOOLS / 'v115_translations.json')
        gate.validate_manifest(manifest, self.catalog)
        for row in manifest['translations']:
            self.assertTrue(gate.build.allowed(row['asset'], row['pointer']))
        manifest['translations'][0]['pointer'] = '/itemName'
        with self.assertRaisesRegex(ValueError, 'drift'):
            gate.validate_manifest(manifest, self.catalog)

    def test_storage_and_armour_have_distinct_names(self):
        names = {r['tr'] for r in self.rows if r['en'] == 'Hellfire Chest'}
        self.assertEqual(names, {'Cehennem Ateşi Göğüslüğü', 'Cehennem Ateşi Sandığı'})

    def test_player_facing_names(self):
        self.assertGreaterEqual(check_references(self.rows), 416)
        for asset, en, tr, wrong in (
            ('quests/example', 'F4 Energy Rifle', 'F4 Enerji Tüfeğini', 'F4 Enerji Silahını'),
            ('zb/researchTree/example', 'Cattle Feed', 'Sığır Yemini', 'Hayvan Yemini'),
            ('radiomessages/example', 'Apiary Crafting Station', 'Arıcılık Üretim İstasyonunda', 'Arıcılık Masasında'),
        ):
            with self.subTest(en=en):
                item = next(r for r in self.rows if r['pointer'] == '/shortdescription'
                            and r['en'].replace('^cyan;', '').replace('^reset;', '') == en)
                row = dict(asset=asset, pointer='/text', en='^orange;' + en + '^reset;', tr=tr)
                self.assertEqual(check_references([item, row]), 1)
                with self.assertRaisesRegex(ValueError, 'reference mismatch'):
                    check_references([item, dict(row, tr=wrong)])

    def test_unmarked_research_names_follow_inventory(self):
        for name in ('Su Kapsülleri', 'Altın Mantarı', 'Enerji Çiçeği', 'Kabarcık Kapsüllerini',
                     'Enerji Odunu', 'yosunlar'):
            rows = [dict(r, tr=r['tr'].replace(name, 'Yanlış')) if r['asset'].startswith('zb/researchTree/')
                    else r for r in self.rows]
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'Research item mismatch'):
                check_references(rows)

    def test_station_and_ingredients_are_required(self):
        row = next(r for r in self.rows if r['asset'] == BOARD and r['pointer'] == '/text')
        for name in ('İmalat Tezgâhı', 'Silisyum', 'Bakır Kablo', 'Silisyum Devre Kartı'):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'reference mismatch'):
                check_references([dict(r, tr=r['tr'].replace(name, 'Yanlış', 1)) if r is row else r
                                  for r in self.rows])
