"""Keep the name searched in the crafting menu consistent with its hints."""
import json
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import build_validate as build

OBJECT = 'objects/generic/fu_craftinfo/fu_craftinfo.object'
PANEL = 'interface/scripted/fu_craftinfo/fu_craftinfo.config'


class LabDirectoryTests(unittest.TestCase):
    def test_name_and_object_patch(self):
        terms = json.loads((TOOLS / 'locked_terms.json').read_bytes())['terms']
        name, = [t['tr'] for t in terms if t['source'] == 'Lab Directory' and t['status'] == 'LOCKED']
        rows = json.loads((TOOLS / 'ceviriler.json').read_bytes())['translations']
        index = {(r['asset'], r['pointer']): r for r in rows}
        self.assertEqual(index[OBJECT, '/shortdescription']['tr'], '^yellow;' + name + '^reset;')
        for key in [(PANEL, '/gui/windowtitle/title'),
                    ('radiomessages/fu_stations.radiomessages', '/pickuplabdirectory/text'),
                    ('objects/scienceoutpost/scienceinfobooth/scienceinfobooth.object', '/chatOptions/14')]:
            self.assertIn(name, index[key]['tr'])
        fields = [r for r in rows if r['asset'] == OBJECT]
        self.assertEqual({r['pointer'] for r in fields},
                         {'/shortdescription', '/description', '/category', '/ponexDescription'})
        source = {'objectName': 'fu_craftinfo', 'interactData': '/' + PANEL}
        expected = source.copy()
        for row in fields:
            self.assertTrue(build.allowed(OBJECT, row['pointer']))
            source[row['pointer'][1:]] = row['en']
            expected[row['pointer'][1:]] = row['tr']
        ops = build.translation_patch(OBJECT, fields)
        self.assertEqual(build.simulate(source, ops), expected)
        self.assertFalse(build.allowed(OBJECT, '/objectName'))
        self.assertFalse(build.allowed(OBJECT, '/interactData'))
        expected['shortdescription'] = 'Özel ad'
        self.assertEqual(build.simulate(dict(source, shortdescription='Özel ad'), ops), expected)
