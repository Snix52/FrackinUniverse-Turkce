"""Regression coverage for the combined object publication."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import generate_v110 as gate
from audit_remaining import visible_confidence
from plan_translation import read
from qa_integrity import Terminology


class ObjectFamilyTests(unittest.TestCase):
    def test_exact_manifest_rejects_technical_pointer(self):
        manifest = read(TOOLS / 'v110_translations.json')
        catalog = read(TOOLS / 'ceviriler.json')
        review = read(TOOLS.parent / manifest['language_review'])
        gate.validate_manifest(manifest, catalog, review)
        translations = [dict(row) for row in manifest['translations']]
        translations[0]['pointer'] = '/turnInQuests/0'
        with self.assertRaisesRegex(ValueError, 'membership'):
            gate.validate_manifest(dict(manifest, translations=translations), catalog, review)

    def test_smart_box_category_is_an_engine_key(self):
        asset = 'objects/smartbox/comparer/comparer.object'
        self.assertIsNone(visible_confidence(asset, ['category'], 'Smart Box'))
        self.assertEqual(visible_confidence(asset, ['subtitle'], 'Smartbox'), 'confirmed')
        self.assertFalse(gate.build.allowed(asset, '/category'))
        self.assertTrue(gate.build.allowed(asset, '/subtitle'))

    def test_exact_map_lock_does_not_force_unrelated_wording(self):
        engine = Terminology(read(TOOLS / 'locked_terms.json'))
        occurrence = dict(asset='objects/questmaps/alienjunglemap.object', pointer='/shortdescription')
        engine.validate(dict(occurrence, en='Strange Map', tr='Tuhaf Harita'))
        with self.assertRaisesRegex(ValueError, 'LOCKED'):
            engine.validate(dict(occurrence, en='Strange Map', tr='Bilinmeyen Harita'))
        engine.validate(dict(occurrence, en='A strange map leads to an island.',
                             tr='Acayip bir harita bir adaya götürüyor.'))

    def test_source_gate_accepts_runtime_crlf_and_rejects_other_drift(self):
        row = dict(asset='objects/smartbox/example.object', pointer='/description', en='First line.\nSecond line.')
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / row['asset']
            source.parent.mkdir(parents=True)
            source.write_bytes(json.dumps(dict(description='First line.\r\nSecond line.')).encode('utf-8'))
            gate.validate_source([row], root)
            with self.assertRaisesRegex(ValueError, 'pinned source mismatch'):
                gate.validate_source([dict(row, en='First line.\nOther line.')], root)
