"""Regression checks for real objectives and misleading recipe instructions."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
from item_references import QUEST, TURN_IN, check_gather_items, check_references


class PlayabilityTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.source = Path(self.directory.name)

    def verify(self, offer, *, manual=False, delivery='Bakır Kabloyu getir.'):
        path = 'test.questtemplate'
        template = dict(script='/quests/scripts/main.lua', scriptConfig=dict(
            requireTurnIn=manual, conditions=[dict(itemName='wire', type='gatherItem')]))
        (self.source / path).write_text(json.dumps(template), encoding='utf8')
        rows = [dict(asset=path, pointer=key, tr=tr) for key, tr in (
            ('/text', offer), (TURN_IN, delivery), ('/completionText', 'Bakır Kablo hazır.'))]
        return check_gather_items(self.source, json.loads, rows)

    def test_inactive_or_completed_text_cannot_supply_missing_name(self):
        with self.assertRaisesRegex(ValueError, 'target name mismatch'):
            self.verify('Kablo üret.')
        with self.assertRaisesRegex(ValueError, 'target name mismatch'):
            self.verify('Kablo üret.', manual=True, delivery='Malzemeleri getir.')
        self.assertEqual(self.verify('Kablo üret.', manual=True), 1)

    def test_delivery_depends_on_turn_in_flag(self):
        with self.assertRaisesRegex(ValueError, 'Manual delivery'):
            self.verify('Bakır Kablo üretip bana getir.')
        self.assertEqual(self.verify('Bakır Kablo üretip bana getir.', manual=True), 1)
        self.assertEqual(self.verify('Bakır Kablo üret.'), 1)

    def test_station_overrides_are_bound_to_the_quest(self):
        item = dict(asset='objects/powerstation.object', pointer='/shortdescription',
                    en='Power Station', tr='Güç İstasyonu')
        for quest in ('create_solarpanel', 'create_watcher'):
            row = dict(asset=QUEST + 'science/electronics/' + quest + '.questtemplate',
                       pointer='/text', en='^orange;Power Station^reset;', tr='Elektronik Merkezinde üret.')
            self.assertEqual(check_references([item, row]), 1)
            with self.assertRaisesRegex(ValueError, 'mismatch'):
                check_references([item, dict(row, tr='Güç İstasyonunda üret.')])
            with self.assertRaisesRegex(ValueError, 'mismatch'):
                check_references([item, dict(row, asset='quests/other.questtemplate')])
