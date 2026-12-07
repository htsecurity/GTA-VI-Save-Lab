import ast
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

ENGINE = ROOT / 'vendor/save-garage/engine'
# Modules that could reach the network, run programs or load native code; the engine must import none of them.
FORBIDDEN_IMPORTS = {'socket', 'urllib', 'http', 'ssl', 'ftplib', 'smtplib', 'subprocess', 'asyncio',
                     'multiprocessing', 'webbrowser', 'ctypes'}


def top_level_imports(source):
    """Every module name a source imports, at any depth (function-local imports included); a relative import is
    reported as '.', which is neither an engine module nor the standard library."""
    names = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(alias.name.split('.')[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.add(node.module.split('.')[0] if node.level == 0 and node.module else '.')
    return names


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
            self.assertLessEqual(set(completion.EVERYTHING), set(engine.savedit.COMPLETION_PARTS))
            for part in completion.EVERYTHING:
                with self.subTest(part=part):
                    module = getattr(engine, completion.PART_MODULES.get(part, part))
                    self.assertTrue(callable(getattr(module, 'read', None)))
                    self.assertTrue(callable(getattr(module, 'apply', None)))

    def test_inspect_offers_exactly_the_parts_save_lab_has_a_choice_for(self):
        with engine_loader.load_engine(engine_loader.default_engine_dir()) as engine:
            offered = [part for part in engine.savedit.COMPLETION_PARTS if part in completion.EVERYTHING]
            self.assertEqual(len(offered), 11)
            self.assertEqual(set(offered), set(completion.EVERYTHING))

    def test_engine_is_v1_54_0(self):
        self.assertEqual(engine_loader.ENGINE_VERSION, '1.54.0')
        with engine_loader.load_engine(engine_loader.default_engine_dir()) as engine:
            self.assertEqual(len(engine.challenges.cheatdata.CHEATS), 62)

    def test_no_network_or_foreign_imports(self):
        modules = lock_engine.reachable(ENGINE)
        self.assertEqual(len(modules), 88)
        allowed = modules | set(sys.stdlib_module_names)
        for name in sorted(modules):
            with self.subTest(module=name):
                imports = top_level_imports(lock_engine.read_module(ENGINE, name))
                self.assertEqual(imports - allowed, set())
                self.assertEqual(imports & FORBIDDEN_IMPORTS, set())

    def test_lock_lists_every_reachable_module(self):
        self.assertEqual(set(json.loads((ROOT / 'engine-sha256.json').read_text(encoding='utf-8'))), lock_engine.reachable(ENGINE))

    def test_attribution_files_are_vendored(self):
        notice = (ROOT / 'vendor/save-garage/NOTICE').read_text(encoding='utf-8')
        self.assertIn('ADDITIONAL TERMS', notice)
        self.assertIn('Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)', (ROOT / 'README.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
