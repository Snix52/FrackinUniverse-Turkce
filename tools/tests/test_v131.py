import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
from build_validate import simulate
from generate_v131 import EASEL, STOCK, is_display
from production_cards import _read_pinned, production_patches, shared_display_batches


class MerchantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = _read_pinned(TOOLS, 'v131_translations.json')
        cls.files = production_patches(TOOLS)
        cls.text = shared_display_batches(cls.data)

    def test_only_matched_text_is_changed(self):
        self.assertNotIn(STOCK + '.patch', self.text)
        for name, groups in self.text.items():
            asset = name[:-6]
            for group in groups:
                check, write = group
                key = check['path']
                self.assertTrue(is_display(asset, key), (asset, key))
                self.assertEqual(check['op'], 'test')
                self.assertEqual(write['op'], 'replace')
                self.assertEqual(key, write['path'])
                self.assertIn(group, self.files[name])
                self.assertEqual(write['value'], self.data['display'][asset][key]['tr'])
                self.assertIsInstance(write['value'], str)
        for key in ('/price', '/items/0/item', '/itemName', '/rarity', '/category',
                    '/storeInventory/deeds/1', '/interactData/items/0/price'):
            self.assertFalse(is_display('objects/example.object', key))

    def test_standard_shop_and_custom_names(self):
        name = 'interface/windowconfig/merchant.config.patch'
        for title in ('Buy', 'Satın almak', 'Özel başlık'):
            source = {'paneLayout': {'buySellTabs': {'tabs': [{'tabTitle': title, 'count': 3}]}}}
            out = simulate(source, self.files[name])
            tab = out['paneLayout']['buySellTabs']['tabs'][0]
            self.assertEqual(tab['count'], 3)
            expected = title if title == 'Özel başlık' else 'Satın Al'
            self.assertEqual(tab['tabTitle'], expected)

    def test_schematic_keeps_item_substitution(self):
        doc = {'description': 'Unlocks the <item> crafting schematic.', 'category': 'Blueprint'}
        result = simulate(doc, self.files['blueprint.config.patch'])
        self.assertEqual(result['description'], '<item> üretim planını açar.')
        self.assertEqual(result['category'], doc['category'])

    def test_sign_editor_keeps_other_script_lists(self):
        original = ['/scripts/util.lua', '/scripts/vec2.lua', '/interface/easel/signstoregui.lua',
                    '/objects/outpost/signstore/customeasel-data.lua']
        patch = self.files[EASEL + '.patch']
        doc = simulate({'scripts': original}, patch)
        self.assertEqual(doc['scripts'], original + ['/scripts/fu_tr_easel.lua'])
        self.assertEqual(simulate(doc, patch), doc)
        custom = {'scripts': original + ['/custom.lua']}
        self.assertEqual(simulate(custom, patch), custom)

    def test_known_item_and_price(self):
        path = next(name for name in self.text if name.endswith('/redapple.consumable.patch'))
        doc = {'shortdescription': 'Red Apple', 'price': 65, 'itemName': 'redapple'}
        out = simulate(doc, self.text[path])
        self.assertEqual(out, {**doc, 'shortdescription': 'Kırmızı Elma'})
        doc['shortdescription'] = 'Özel Elma'
        self.assertEqual(simulate(doc, self.text[path]), doc)


if __name__ == '__main__':
    unittest.main()
