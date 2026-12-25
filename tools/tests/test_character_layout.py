import json
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import character_layout as ui
from build_validate import simulate, translation_patch


class CharacterLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = json.loads((TOOLS / 'ceviriler.json').read_bytes())['translations']

    def test_all_species_preserve_stats_and_non_label_data(self):
        records = {r['asset']: r for r in self.rows if r['pointer'] == ui.DESC}
        self.assertEqual(len(records), 132)
        external = {a: r for a, r in records.items() if a not in ui.LABELS}
        self.assertEqual(len(external), 112)
        wrapped = 0
        for asset, row in external.items():
            with self.subTest(asset=asset):
                patch = translation_patch(asset, [row])
                extra = ui.layout_batches(asset, patch)
                wrapped += int(bool(extra))
                labels = ['Mod control'] * 10
                original = dict(charCreationTooltip=dict(description=row['en']), charGenTextLabels=labels)
                result = simulate(original, patch + extra)
                self.assertEqual(result['charGenTextLabels'], labels)
                self.assertEqual(result['charCreationTooltip']['description'].replace('  |  ', ' ').split(),
                                 row['tr'].split())
                self.assertEqual(ui.strip_layout(asset, patch + extra), patch)
                if extra:
                    with self.assertRaises(ValueError):
                        ui.strip_layout(asset, patch)
        self.assertEqual(wrapped, 102)
        records = {a: r for a, r in records.items() if a in ui.LABELS}
        self.assertEqual(len(records), 20)
        self.assertEqual(set(records), set(ui.LABELS))
        for asset, row in records.items():
            with self.subTest(asset=asset):
                patch = translation_patch(asset, [row])
                extra = ui.layout_batches(asset, patch)
                labels = ui.LABELS[asset]
                fixture = dict(charCreationTooltip=dict(description=row['tr']), charGenTextLabels=labels)
                result = simulate(fixture, extra)
                rendered = result['charCreationTooltip']['description']
                self.assertEqual(rendered.replace('  |  ', ' ').split(), row['tr'].split())
                if asset == 'species/nightar.species':
                    for variant in extra[-3:-1]:
                        base = variant[0]['value']
                        self.assertIn('Increases ^green;Physical Res.', base)
                        before = dict(charCreationTooltip=dict(description=base))
                        self.assertEqual(simulate(before, extra)['charCreationTooltip']['description'], rendered)
                self.assertEqual(result['charGenTextLabels'][8], labels[8])
                self.assertEqual(len(result['charGenTextLabels']), 10)
                self.assertEqual(ui.strip_layout(asset, patch + extra), patch)
                with self.assertRaises(ValueError):
                    ui.strip_layout(asset, patch + extra[:-1])
                # Already-localized controls must survive another mod's patch.
                original = dict(charGenTextLabels=['Diğer'] * 10)
                self.assertEqual(simulate(original, extra), original)

    def test_creation_layout_changes_only_display_properties(self):
        batches = ui.creator_layout()
        self.assertEqual(batches[0][0]['value'], ui.PANEL)
        self.assertEqual([b[1]['path'] for b in batches[1:]], [
            '/paneLayout/labelToggleClothing/value',
            '/paneLayout/btnToggleClothing/position',
            '/paneLayout/mode/buttons/1/data/description'])
        self.assertEqual(batches[0][-1]['value']['value'].split(';')[-1], 'KARAKTER OLUŞTUR')

    def test_unrelated_tooltip_is_not_resized(self):
        patch = json.loads((TOOLS / 'custom_assets/interface/tooltips/species.tooltip.patch').read_bytes())
        obj = dict(background=dict(fileBody='other.png'))
        self.assertEqual(simulate(obj, patch), obj)
