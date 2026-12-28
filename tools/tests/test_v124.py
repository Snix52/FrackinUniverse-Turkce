import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import build_validate as build
from plan_translation import digest, read


class FinalTextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = read(TOOLS / 'v124_translations.json')
        cls.rows = cls.manifest['translations']

    def test_inventory(self):
        self.assertEqual(digest(self.manifest), build.V124_SHA256)
        self.assertEqual(len(self.rows), 53)
        self.assertEqual(len(self.manifest['retained']), 591)
        self.assertTrue(all(build.allowed(t['asset'], t['pointer']) for t in self.rows))

    def test_legacy_item_allowlist_is_exact(self):
        old = [r for r in self.rows if r['asset'] in build.V019_DEAD_CRAFTING_ITEM_ASSETS]
        self.assertEqual(len(old), 50)
        for row in old:
            self.assertTrue(build.reviewed_legacy_text(row))
            for change in ({'pointer': '/category'}, {'tr': 'Başka'}, {'en': 'Another'}):
                self.assertFalse(build.reviewed_legacy_text({**row, **change}))

    def test_technical_keys_are_not_patched(self):
        fields = set(build.V124_FIELDS)
        for row in self.manifest['retained']:
            self.assertNotIn((row['asset'], row['pointer']), fields)
            if row['reason'] == 'category_id':
                self.assertEqual(row['pointer'], '/category')

    def test_existing_terms(self):
        translations = {r['en']: r['tr'] for r in self.rows}
        self.assertEqual(translations['Ghast'], 'Hortlak')
        self.assertEqual(translations['Toxictop Blotter'], 'Zehirbaşı Kâğıdı')
        self.assertEqual(translations['Circuit Board'], 'Devre Kartı')
        self.assertEqual(translations['A bouncy paste.'], 'Zıplayan bir macun.')

    def test_localized_tooltips_preserve_rarity_and_existing_labels(self):
        self.assertEqual(len(self.manifest['rarities']), 27)
        for asset, rarity in self.manifest['rarities'].items():
            patch = [build.tooltip_batch(asset)]
            source = {'rarity': rarity}
            doc = build.simulate(source, patch)
            self.assertEqual(doc['rarity'], rarity)
            self.assertIn(doc['tooltipFields']['rarityLabel'],
                          {'Efsanevi', 'Yaygın', 'Nadir', 'Sıra Dışı', 'Temel'})
            changed = {'rarity': 'different'}
            self.assertEqual(build.simulate(changed, patch), changed)
            other = {**source, 'tooltipFields': {'rarityLabel': 'Other'}}
            self.assertEqual(build.simulate(other, patch), other)
