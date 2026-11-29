# -*- coding: utf-8 -*-
# ********************************************************************
# The UI page writes the WHOLE look: the keys a preset sets are the ones
# its generated file exports (omx-panel `skin --library tk`, committed in
# zynthian-sys config/ui-looks), never a hand list here. The fixtures are
# zynthian-sys's generated stock.sh and vintage.sh at b58e377
# (lane/looks-from-skin, zynthian-sys#51), byte for byte.
#
#   python3 -m unittest discover -s tests
# ********************************************************************
import ast
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import ui_looks  # noqa: E402

FIXTURES = os.path.join(HERE, 'fixtures', 'ui-looks')
_EXPORT = re.compile(r'^export ([A-Z0-9_]+)="([^"]*)"$', re.M)


def exports(name):
    with open(os.path.join(FIXTURES, name + '.sh')) as f:
        return dict(_EXPORT.findall(f.read()))


STOCK, VINTAGE = exports('stock'), exports('vintage')


class GeneratedLooks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = os.path.join(self.tmp.name, 'config', 'ui-looks')
        shutil.copytree(FIXTURES, self.dir)
        self.looks = ui_looks.read_looks(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_fixtures_are_the_generated_files(self):
        # the counts the generator gives today (zynthian-sys#51): a change of omx-panel's skin moves these, not the code
        self.assertEqual((len(STOCK), len(VINTAGE)), (24, 73))
        self.assertEqual(VINTAGE['ZYNTHIAN_UI_LOOK'], 'vintage')
        self.assertEqual(STOCK['ZYNTHIAN_UI_LOOK'], 'stock')

    def test_a_look_is_every_key_its_file_exports(self):
        self.assertEqual(sorted(self.looks), ['stock', 'vintage'])
        self.assertEqual(self.looks['vintage']['values'], VINTAGE)
        self.assertEqual(self.looks['stock']['values'], STOCK)
        self.assertEqual(self.looks['vintage']['title'], 'OpenMixer vintage')

    def test_the_page_keys_are_the_union_of_the_looks_keys(self):
        keys = ui_looks.look_keys(self.looks)
        self.assertEqual(set(keys), set(STOCK) | set(VINTAGE))
        self.assertIn('ZYNTHIAN_UI_LOOK', keys)
        self.assertIn('ZYNTHIAN_UI_KNOB_TRAVEL', keys)

    def test_choosing_vintage_writes_the_drawing_and_every_geometry_token(self):
        args = {k: [v] for k, v in STOCK.items()}
        args['ZYNTHIAN_UI_POWER_SAVE_MINUTES'] = ['60']
        ui_looks.apply_preset(self.looks, 'vintage', dict(STOCK), args)
        self.assertEqual({k: args[k][0] for k in VINTAGE}, VINTAGE)
        self.assertEqual(args['ZYNTHIAN_UI_POWER_SAVE_MINUTES'], ['60'])

    def test_choosing_stock_after_vintage_leaves_no_vintage_token_behind(self):
        args = {k: [v] for k, v in VINTAGE.items()}
        ui_looks.apply_preset(self.looks, 'stock', dict(VINTAGE), args)
        self.assertEqual({k: args[k][0] for k in STOCK}, STOCK)
        for k in set(VINTAGE) - set(STOCK):
            self.assertEqual(args[k], [''], k)

    def test_the_current_preset_reads_every_key_of_the_look(self):
        self.assertEqual(ui_looks.current_preset(self.looks, dict(VINTAGE)), 'vintage')
        moved = dict(VINTAGE, ZYNTHIAN_UI_KNOB_TRAVEL='300')
        self.assertEqual(ui_looks.current_preset(self.looks, moved), '')

    def test_a_hand_edited_file_is_not_a_look(self):
        path = os.path.join(self.dir, 'vintage.sh')
        with open(path) as f:
            text = f.read()
        with open(path, 'w') as f:
            f.write(text.replace('ZYNTHIAN_UI_KNOB_TRAVEL="270"', 'ZYNTHIAN_UI_KNOB_TRAVEL="300"'))
        self.assertNotIn('vintage', ui_looks.read_looks(self.tmp.name))

    def test_a_file_with_no_pin_is_not_a_look(self):
        with open(os.path.join(self.dir, 'hand.sh'), 'w') as f:
            f.write('# Hand\nexport ZYNTHIAN_UI_COLOR_BG="#000000"\n')
        self.assertNotIn('hand', ui_looks.read_looks(self.tmp.name))

    def test_no_key_is_named_in_the_module(self):
        # the keys come from the files: the module names no ZYNTHIAN_UI_* variable of its own
        with open(ui_looks.__file__) as f:
            tree = ast.parse(f.read())
        named = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                 and re.fullmatch(r'ZYNTHIAN_UI_[A-Z0-9_]+', n.value)]
        self.assertEqual(named, [])


if __name__ == '__main__':
    unittest.main()
