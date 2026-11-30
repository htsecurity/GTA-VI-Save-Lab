import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for directory in (ROOT, ROOT / 'scripts'):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

import engine_loader  # noqa: E402
import lock_engine  # noqa: E402
from savelab import completion  # noqa: E402


class EngineVendorTest(unittest.TestCase):
    def test_default_engine_is_the_vendored_copy(self):
        environment = {key: value for key, value in os.environ.items() if key != 'SAVE_LAB_ENGINE'}
        with patch.dict(os.environ, environment, clear=True):
            self.assertEqual(engine_loader.default_engine_dir().resolve(), (ROOT / 'vendor/save-garage').resolve())

    def test_every_main_module_imports_from_the_vendored_engine(self):
        with engine_loader.load_engine(engine_loader.default_engine_dir()) as engine:
            for name in engine_loader.MAIN_MODULES:
                self.assertTrue(hasattr(engine, name))

    def test_every_completion_part_has_a_choice_and_a_module_that_reads_and_applies_it(self):
        with engine_loader.load_engine(engine_loader.default_engine_dir()) as engine:
            self.assertEqual(set(completion.EVERYTHING), set(engine.savedit.COMPLETION_PARTS))
            for part in engine.savedit.COMPLETION_PARTS:
                with self.subTest(part=part):
                    module = getattr(engine, completion.PART_MODULES.get(part, part))
                    self.assertTrue(callable(getattr(module, 'read', None)))
                    self.assertTrue(callable(getattr(module, 'apply', None)))

    def test_lock_lists_every_reachable_module(self):
        self.assertEqual(set(json.loads((ROOT / 'engine-sha256.json').read_text())), lock_engine.reachable(ROOT / 'vendor/save-garage/engine'))

    def test_attribution_files_are_vendored(self):
        notice = (ROOT / 'vendor/save-garage/NOTICE').read_text()
        self.assertIn('ADDITIONAL TERMS', notice)
        self.assertIn('Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)', (ROOT / 'README.md').read_text())


if __name__ == '__main__':
    unittest.main()
