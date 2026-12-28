import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_validate import simulate
from generate_v133 import MANIFEST, check_links
from production_cards import _read_pinned, reviewed_production_patches
from rule_data import TOOLS


class InventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = _read_pinned(TOOLS, MANIFEST)
        cls.patches = reviewed_production_patches(TOOLS)

    def test_same_visible_name_for_both_installations(self):
        for asset, fields in self.data['display'].items():
            pair = fields['/shortdescription']
            ops = [batch for batch in self.patches[asset + '.patch']
                   if isinstance(batch, list) and len(batch) == 2
                   and batch[0].get('path') == '/shortdescription']
            for source in (pair['en'], pair.get('also', pair['en']), pair['tr'], 'Bağımsız metin'):
                doc = {'shortdescription': source, 'price': 170, 'rarity': 'Rare'}
                expected = source if source == 'Bağımsız metin' else pair['tr']
                self.assertEqual(simulate(doc, ops), dict(doc, shortdescription=expected), asset)

    def test_exact_case_and_item_identity(self):
        item = 'solidfuel'
        asset, name = self.data['inventory'][item]
        self.assertEqual(name, 'Kristal Erchius Yakıtı')
        data = dict(self.data, references=[['q', '/text', item, None]])
        text = {(asset.lower(), '/shortdescription'): name, ('q', '/text'): '^green;' + name + '^reset; bul.'}
        self.assertEqual(check_links(text, data), 1)
        for wrong in ('Erchius Kristali', 'Kristal Erchius yakıtı', 'Erchius Yakıtı'):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                check_links({**text, ('q', '/text'): wrong}, data)

    def test_upgrade_stage_is_not_interchangeable(self):
        asset, first = self.data['inventory']['craftingfurnace']
        key = asset.lower(), '/upgradeStages/2/itemSpawnParameters/shortdescription'
        last = self.data['stages']['craftingfurnace/2']
        data = dict(self.data, references=[['q', '/text', 'craftingfurnace', 2]])
        self.assertNotEqual(last, first)
        self.assertEqual(check_links({key: last, ('q', '/text'): last}, data), 1)
        with self.assertRaises(ValueError):
            check_links({key: last, ('q', '/text'): first}, data)
        with self.assertRaises(ValueError):
            check_links({key: first, ('q', '/text'): last}, data)
