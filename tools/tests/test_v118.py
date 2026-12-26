"""World names, descriptions and non-racial panel text in v0.118."""
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import build_validate as build
import item_references
import qa_integrity as qa
from production_cards import _read_pinned


class WorldTextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = json.loads((TOOLS / 'v118_translations.json').read_bytes())['translations']
        cls.catalog = json.loads((TOOLS / 'ceviriler.json').read_bytes())['translations']
        cls.cards = _read_pinned(TOOLS, 'production_text.json')

    def test_manifest_is_complete_and_scope_is_display_only(self):
        index = {(r['asset'], r['pointer']): r for r in self.catalog}
        self.assertEqual(len(self.rows), 1340)
        world = [r for r in self.rows if r['section'].endswith('Dünya ve gemi nesneleri')]
        self.assertEqual(Counter(r['pointer'] for r in world),
                         {'/shortdescription': 608, '/description': 616})
        for r in self.rows:
            key = r['asset'], r['pointer']
            self.assertIn(key, build.V118_FIELDS)
            self.assertEqual(index[key], r)
            self.assertNotEqual(r['en'], r['tr'])
            self.assertNotIn(r['asset'], build.V019_DEAD_CRAFTING_ITEM_ASSETS)
            self.assertIn(r['pointer'].split('/')[-1], {
                'description', 'shortdescription', 'title', 'subtitle', 'value',
                'caption', 'message', 'failureText', 'label', 'logString'})
            self.assertFalse(r['pointer'].endswith('Description'))

    def test_foreign_fields_and_source_changes_survive(self):
        rows = [r for r in self.rows if r['asset'].endswith('/pumpoutputStandard.object')]
        self.assertEqual(len(rows), 2)
        patch = build.translation_patch(rows[0]['asset'], rows)
        original = dict(objectName='pumpoutputStandard', shortdescription='DONKEY',
                        description='custom text', category='wire', inputNodes=[[0, 0]])
        updated = build.simulate(original, patch)
        self.assertEqual(updated, dict(original, shortdescription='Sıvı Çıkışı'))

    def test_card_labels_and_references(self):
        names = {r['en']: r['tr'] for r in self.rows}
        labels = []
        for a, d in self.cards.items():
            for k, (en, tr) in d.get('text', {}).items():
                if en in names:
                    self.assertEqual(names[en], tr, a)
                labels.append(dict(asset=a, pointer=k, en=en, tr=tr))
        self.assertGreaterEqual(item_references.check_references(self.catalog + labels), 486)
        self.assertEqual(names['Shock-Shroom'], 'Şok Mantarı')
        self.assertEqual(names['Precursor Collider'], 'Precursor Çarpıştırıcısı')
        self.assertEqual(names['Field Generator'], 'Alan Jeneratörü')
        self.assertEqual(names['  Potion Brewery'].strip(), 'İksir Kazanı')

    def test_crafting_card_terms_and_format(self):
        policy = json.loads((TOOLS / 'rules/text_integrity.json').read_bytes())
        terms = qa.Terminology(json.loads((TOOLS / 'locked_terms.json').read_bytes()))
        for asset, record in self.cards.items():
            for pointer, (en, tr) in record.get('text', {}).items():
                row = dict(asset=asset, pointer=pointer, en=en, tr=tr)
                qa.validate_format(row, policy)
                terms.validate(row)
