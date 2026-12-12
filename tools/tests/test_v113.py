"""Regression tests for the furniture and lighting translation batch."""
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import generate_v113 as gate
from plan_translation import read
from qa_integrity import validate_translation_memory


class FurnitureTests(unittest.TestCase):
    def test_fu_category_keys_survive_while_display_text_changes(self):
        for key in ('seed', 'craftingMaterial', 'farmBeastEgg', 'block',
                    'Matter Manipulator', '^orange;Extraction Device^reset;'):
            rows = [dict(pointer=path, en=key, tr='Çeviri')
                    for path in ('/category', '/shortdescription')]
            fixture = dict(category=key, shortdescription=key)
            patch = gate.build.translation_patch('test.object', rows)
            self.assertEqual(gate.build.simulate(fixture, patch),
                             dict(category=key, shortdescription='Çeviri'))
            self.assertEqual(gate.build.translation_patch('test.object', rows[:1]), [])
        custom = dict(pointer='/category', en='Unmapped Display Label', tr='Etiket')
        self.assertEqual(gate.build.runtime_text(custom), 'Etiket')

    def test_review_binds_both_text_and_pointer(self):
        manifest = read(TOOLS / 'v113_translations.json')
        catalog = read(TOOLS / 'ceviriler.json')
        review = read(TOOLS.parent / gate.REVIEW)
        gate.validate_manifest(manifest, catalog, review)
        rows = manifest['translations']
        for change in ({'pointer': '/category'}, {'en': 'Other'}, {'tr': 'Yanlış'}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'drift'):
                altered = [rows[0] | change, *rows[1:]]
                gate.validate_manifest(dict(manifest, translations=altered), catalog, review)

    def test_chest_context_does_not_leak_to_other_assets(self):
        rows = [r for r in read(TOOLS / 'ceviriler.json')['translations'] if r['en'] == 'Irradium Chest']
        policy = read(TOOLS / 'translation_memory_exceptions.json')
        self.assertEqual({r['tr'] for r in rows}, {'Irradium Sandığı', 'Irradium Göğüslüğü'})
        validate_translation_memory(rows, policy)
        with self.assertRaisesRegex(ValueError, 'memory drift'):
            validate_translation_memory(rows + [dict(rows[0], asset='objects/other.object')], policy)

    def test_only_display_fields_are_allowed(self):
        asset = 'objects/irradium/irradiumchestlarge.object'
        for pointer in ('/objectName', '/category', '/colonyTags/0', '/tooltipKind'):
            self.assertFalse(gate.build.allowed(asset, pointer))
        self.assertTrue(gate.build.allowed(asset, '/shortdescription'))
        self.assertTrue(gate.build.allowed(asset, '/glitchDescription'))
