"""The editor's English and Spanish copy: same keys, same placeholders, and a script bundle that matches the JSON."""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import bundle_ui_i18n  # noqa: E402

PLACEHOLDER = re.compile(r'\{(\w+)\}')
CREDIT = 'Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)'


def load(code):
    return json.loads((ROOT / 'ui' / 'i18n' / f'{code}.json').read_text(encoding='utf-8'))


class UiCopyTest(unittest.TestCase):
    def test_both_languages_have_the_same_keys(self):
        self.assertEqual(set(load('en')), set(load('es')))

    def test_placeholders_match(self):
        english, spanish = load('en'), load('es')
        for key, text in english.items():
            with self.subTest(key=key):
                self.assertEqual(set(PLACEHOLDER.findall(text)), set(PLACEHOLDER.findall(spanish[key])))

    def test_bundle_matches_the_json_files(self):
        bundle = (ROOT / 'ui' / 'i18n' / 'strings.js').read_text(encoding='utf-8')
        self.assertEqual(bundle, bundle_ui_i18n.render(ROOT / 'ui' / 'i18n'))

    def test_credit_line_is_in_the_page_untranslated(self):
        self.assertIn(CREDIT, (ROOT / 'ui' / 'index.html').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
