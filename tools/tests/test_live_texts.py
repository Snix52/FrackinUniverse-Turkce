"""Compatibility with the two Turkish Workshop packs, including array changes."""
import json
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import build_validate as build
from character_layout import COCKPIT, DESC, LABELS, layout_batches, strip_layout
from companion_labels import TEXT_ALIASES
from write_build_evidence import verified_patch_fields


class LiveTextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = json.loads((TOOLS / 'ceviriler.json').read_bytes())['translations']
        cls.fields = {(r['asset'], r['pointer']): r for r in rows}

    def test_known_alternates_only(self):
        self.assertEqual(len(TEXT_ALIASES), 338)
        self.assertEqual(sum(map(len, TEXT_ALIASES.values())), 353)
        for (asset, path, en, tr), aliases in TEXT_ALIASES.items():
            self.assertEqual(len(aliases), len(set(aliases)))
            if path.startswith('/charGenTextLabels/'):
                index = int(path.split('/')[-1])
                self.assertEqual(LABELS[asset][index], en)
                row = self.fields[asset, DESC]
                ops = layout_batches(asset, build.translation_patch(asset, [row]))
                for value in (en, *aliases, 'Özel metin'):
                    labels = ['Diğer'] * len(LABELS[asset])
                    labels[index] = value
                    expected = labels.copy()
                    if value != 'Özel metin':
                        expected[index] = tr
                    result = build.simulate({'charGenTextLabels': labels}, ops)
                    self.assertEqual(result['charGenTextLabels'], expected)
                continue
            row = self.fields[asset, path]
            self.assertEqual((row['en'], row['tr']), (en, tr))
            ops = build.translation_patch(asset, [row])
            self.assertEqual(verified_patch_fields(asset + '.patch', ops), 1)
            for value in (en, *aliases, 'Özel metin'):
                root = {}
                build.seed(root, path, value)
                result = build.read_at(build.simulate(root, ops), path)
                self.assertEqual(result, tr if value != 'Özel metin' else value)

    def test_missing_level_only_on_known_array(self):
        rows = [r for (a, p), r in self.fields.items() if a == COCKPIT]
        ops = build.translation_patch(COCKPIT, rows)
        suffix = layout_batches(COCKPIT, ops)
        self.assertEqual(strip_layout(COCKPIT, ops + suffix), ops)
        with self.assertRaises(ValueError):
            strip_layout(COCKPIT, ops)
        path = '/objectThreatText/available'
        alt = ['Yok <T3', 'Düşük T3', 'Orta T4', 'Tehlikeli T5', 'Ekstrem T6']
        for labels in (alt, alt[:-1], alt + ['Özel']):
            root = {}
            build.seed(root, path, labels)
            result = build.read_at(build.simulate(root, ops + suffix), path)
            expected = ['Yok', 'Orta', 'Riskli', 'Tehlikeli', 'Aşırı', 'Ölümcül']
            self.assertEqual(result, expected if labels == alt else labels)
