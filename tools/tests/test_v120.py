"""Regression tests for the extended codex, stats, recipe and companion-pack names."""
import json
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

import build_validate as build
import qa_integrity as qa
from plan_translation import read, digest
from production_cards import production_patches, _read_pinned


class ReaderAndRecipeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.batch = read(TOOLS / 'v120_translations.json')
        cls.fields = {(r['asset'], r['pointer']): r for r in read(TOOLS / 'ceviriler.json')['translations']}

    def test_reader_lf_crlf_and_steam_mixed_endings(self):
        self.assertEqual(digest(self.batch), build.V120_SHA256)
        pages = [r for r in self.batch['translations'] if r['pointer'].startswith('/longContentPages/')]
        self.assertEqual((len(pages), len({r['asset'] for r in pages})), (41, 25))
        mixed = 0
        for row in pages:
            asset, path = row['asset'], row['pointer']
            self.assertIn((asset, path), self.fields)
            self.assertNotEqual(row['en'], row['tr'])
            self.assertEqual(row['en'].count('\n'), row['tr'].count('\n'))
            ops = build.translation_patch(asset, [row])
            mixed += len(ops) == 3
            for source in [g[0]['value'] for g in ops] + ['Custom page']:
                root = {'title': 'Keep'}
                build.seed(root, path, source)
                result = build.simulate(root, ops)
                self.assertEqual(result['title'], 'Keep')
                self.assertEqual(build.read_at(result, path), row['tr'] if source != 'Custom page' else source)
        self.assertEqual(mixed, 21)

    def test_meal_identity_with_and_without_turkish_companions(self):
        patches = production_patches(TOOLS)
        cards = _read_pinned(TOOLS, 'production_text.json')
        self.assertEqual(len(self.batch['food_pairs']), 47)
        for p in self.batch['food_pairs']:
            for slot in ('input', 'output'):
                asset = p[slot]['asset']
                field = '/shortdescription'
                if field not in cards.get(asset, {}).get('text', {}):
                    self.assertEqual(self.fields[asset, field]['tr'], p['tr'])
                    continue
                groups = [ops for ops in patches[asset + '.patch'] if ops[0]['path'] == field]
                self.assertTrue(groups)
                for key in [ops[0]['value'] for ops in groups] + ['Mod name']:
                    value = build.simulate({'shortdescription': key, 'price': 2}, groups)
                    target = key if key == 'Mod name' else p['tr']
                    self.assertEqual(value, {'shortdescription': target, 'price': 2})

    def test_ore_box_tiers_and_recipe_identity(self):
        boxes = [r for r in self.batch['translations'] if r['asset'].endswith('.recipe')]
        self.assertEqual({r['tr'] for r in boxes}, {f'Kaçak Cevher Sandığı (T{n})' for n in range(2, 6)})
        for r in boxes:
            obj = {'output': {'item': 'bountyrewardbag_ore', 'count': 1, 'parameters': {'shortdescription': r['en']}}}
            result = build.simulate(obj, build.translation_patch(r['asset'], [r]))
            self.assertEqual(result['output'], {'item': 'bountyrewardbag_ore', 'count': 1,
                                                'parameters': {'shortdescription': r['tr']}})

    def test_effect_fixes_are_exact(self):
        policy = read(TOOLS / 'rules/text_integrity.json')
        for row in self.batch['translations']:
            if row.get('qa', {}).get('allow_number_fix'):
                qa.validate_format(row, policy)
                with self.assertRaises(ValueError):
                    qa.validate_format(dict(row, tr=row['tr'] + ' +9%'), policy)
        self.assertEqual(build.PRINTF.findall('%Electric %Elektrik %E %s %d'), ['%E', '%s', '%d'])
        novali = self.fields['species/novali.species', '/charCreationTooltip/description']
        self.assertIn('+25% Elektrik', qa.plain(novali['tr']))
        self.assertNotIn('-15% Elektrik', qa.plain(novali['tr']))

    def test_research_and_books_use_the_inventory_names(self):
        terms = qa.Terminology(read(TOOLS / 'locked_terms.json'))
        for name in ['Cotton Wool', 'Soulleaf Spritz', 'Plasmic Fluid', 'Object Data Sensor']:
            item = next(r for r in self.fields.values() if r['en'] == name and r['pointer'] == '/shortdescription')
            self.assertTrue(any(item['tr'] in qa.plain(row['tr']) and row['pointer'] != '/shortdescription'
                                for row in self.batch['translations']))
            with self.assertRaises(ValueError):
                terms.validate(dict(item, tr='İlgisiz ad'))
