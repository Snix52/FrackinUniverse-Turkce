import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_validate import read_at, seed, simulate, translation_patch
from companion_labels import companion_labels
from write_build_evidence import verified_patch_fields
from generate_v132 import apply_edits, validate_changes
from production_cards import _read_pinned, apply_shared, reviewed_production_patches
from rule_data import TOOLS


class EditorialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.revision = _read_pinned(TOOLS, 'v132_translations.json')

    def test_review_is_bound_to_both_source_and_previous_translation(self):
        change = self.revision['edits'][0]
        row = dict(change, tr=change['previous'])
        self.assertEqual(apply_edits([row], [change])[0]['tr'], change['tr'])
        self.assertEqual(row['tr'], change['previous'])
        for field in ('en', 'tr', 'asset', 'pointer'):
            with self.subTest(field=field), self.assertRaises(ValueError):
                apply_edits([{**row, field: 'unreviewed'}], [change])

    def test_reject_duplicate_or_damaged_text(self):
        change = self.revision['edits'][0]
        with self.assertRaises(ValueError):
            validate_changes([change, change])
        for suffix in ('\n', ' ^red;', ' <test>', ' 70', ' [(pause)1]'):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                validate_changes([dict(change, tr=change['tr'] + suffix)])

    def test_only_recognized_alternatives_change(self):
        row = next(r for r in self.revision['shared'] if 'fakelicense1.item' in r['asset'])
        patch = reviewed_production_patches(TOOLS)[row['asset'] + '.patch']
        for original in (row['en'], row['also'], row['tr'], 'Bağımsız bir çeviri'):
            doc = {'description': original, 'price': 300}
            expected = original if original.startswith('Bağımsız') else row['tr']
            self.assertEqual(simulate(copy.deepcopy(doc), patch), dict(doc, description=expected))
        with self.assertRaises(ValueError):
            apply_shared({}, [row])

    def test_ship_label_and_guide_match(self):
        rows = self.revision['edits']
        label = next(r['tr'] for r in rows if r['en'] == 'Vanilla Ship')
        mentions = [r for r in rows if 'Vanilla Ship' in r['en']]
        self.assertGreaterEqual(len(mentions), 4)
        self.assertTrue(all(label in r['tr'] for r in mentions))

    def test_existing_companion_inputs_survive_copy_editing(self):
        checked = 0
        for row in self.revision['edits']:
            asset, key = row['asset'], row['pointer']
            sources = companion_labels(asset, key, row['en'], row['previous'])
            if not sources:
                continue
            ops = translation_patch(asset, [row])
            self.assertEqual(verified_patch_fields(asset + '.patch', ops), 1)
            for original in sources:
                doc = {}
                seed(doc, key, original)
                self.assertEqual(read_at(simulate(doc, ops), key), row['tr'])
            checked += 1
        self.assertEqual(checked, 3)
