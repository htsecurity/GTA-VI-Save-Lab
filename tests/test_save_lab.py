import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
for directory in (TESTS.parent, TESTS):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

from fake_engine import (  # noqa: E402
    CAP_MAX, CHAR_MAX, CHEAT_IDS, CLI, FLAG, PLAYER, STATES, STATS, UNLOCKS, FakeEngineTest, attributes_apply, cheats_read, fixture,
    pack_save, unpack_save,
)
from savelab import core  # noqa: E402
from savelab.i18n import translate  # noqa: E402


class CLILanguageTest(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run(
            [sys.executable, '-X', 'utf8', str(CLI), *map(str, args)],
            capture_output=True, text=True, encoding='utf-8',
        )

    def test_default_language_is_english(self):
        result = self.invoke('--help')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('usage:', result.stdout)
        self.assertIn('Inspect and edit a local copy of a GTA VI story save.', result.stdout)
        self.assertIn('interface language (English by default)', result.stdout)
        failed = self.invoke('edit', 'missing.jsav')
        self.assertEqual(failed.returncode, 2)
        self.assertIn('the following arguments are required', failed.stderr)

    def test_help_uses_selected_language_on_main_and_subcommand(self):
        for args, heading, text in (
            (('--lang', 'es', '--help'), 'uso:', 'Examina y edita'),
            (('--lang=en', '--help'), 'usage:', 'Inspect and edit'),
            (('edit', '--lang', 'en', '--help'), 'usage:', 'unlock a cheat by name or ID'),
            (('inspect', '--lang', 'es', '--help'), 'uso:', 'muestra nombres, identificadores y condiciones'),
        ):
            with self.subTest(args=args):
                result = self.invoke(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(heading, result.stdout)
                self.assertIn(text, result.stdout)

    def test_engine_loader_errors_use_selected_language(self):
        with tempfile.TemporaryDirectory() as work:
            checkout = Path(work)
            source = checkout / 'story.jsav'
            source.write_bytes(fixture())
            for language, text in (
                ('en', 'Save Garage v1.54.0 engine. Reinstall Save Lab, or check the engine folder you chose.'),
                ('es', 'motor Save Garage v1.54.0. Reinstala Save Lab o revisa la carpeta del motor que elegiste.'),
            ):
                with self.subTest(language=language):
                    result = self.invoke('--engine', checkout, 'inspect', source, '--lang', language)
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertIn(text, result.stderr)

    def test_engine_hash_mismatch_covers_a_damaged_install_and_a_wrong_engine_folder(self):
        from savelab.i18n import translate
        for language, text in (('en', 'Reinstall Save Lab, or check the engine folder you chose.'),
                               ('es', 'Reinstala Save Lab o revisa la carpeta del motor que elegiste.')):
            with self.subTest(language=language):
                self.assertTrue(translate(language, 'engine_hash_mismatch', module='money', version='1.54.0')
                                .endswith(text))

    def test_messages_describe_the_bundled_engine(self):
        from savelab.i18n import MESSAGES
        for message_id, texts in MESSAGES.items():
            for text in texts:
                with self.subTest(message_id=message_id, text=text):
                    for stale in ('official', 'oficial', 'download', 'descarga', '--engine'):
                        self.assertNotIn(stale, text.lower())
        for language, text in (('en', 'the bundled one is used by default'), ('es', 'se usa el incluido')):
            with self.subTest(language=language):
                result = self.invoke('--lang', language, '--help')
                self.assertIn(text, ' '.join(result.stdout.split()))

    def test_max_attributes_help_mentions_the_repair(self):
        for language, text in (
            ('en', 'sets a strength above the game\'s top level back to it and repairs the body value'),
            ('es', 'devuelve al nivel máximo del juego una fuerza que lo supera y repara el valor corporal'),
        ):
            with self.subTest(language=language):
                result = self.invoke('edit', '--lang', language, '--help')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(text, ' '.join(result.stdout.split()))

    def test_required_argument_errors_use_selected_language(self):
        for language, text in (('en', 'arguments are required'), ('es', 'argumentos son obligatorios')):
            with self.subTest(language=language):
                result = self.invoke('--lang', language, 'edit', 'missing.jsav')
                self.assertEqual(result.returncode, 2)
                self.assertIn(text, result.stderr)


class SaveLabTest(FakeEngineTest):
    def test_core_apply_matches_cli_for_unlock_all_and_attributes(self):
        plan = {'cheats': 'all', 'character': {'maxAttributes': True}}
        via_core = core.apply(core.open_story(self.source, self.engine), plan, self.engine)[0]
        status, _, err = self.run_cli('edit', self.source, '--output', self.output, '--unlock-cheats', '--max-attributes')
        self.assertEqual(status, 0, err)
        self.assertEqual(via_core, self.output.read_bytes())

    def test_inspect_reports_sha256_and_scores_without_writing_files(self):
        status, stdout, err = self.run_cli('inspect', self.source)
        self.assertEqual(status, 0, err)
        report = json.loads(stdout)
        self.assertEqual(report['sha256'], hashlib.sha256(fixture()).hexdigest())
        self.assertEqual(report['players']['lucia']['profile'], -25.0)
        self.assertEqual(report['cheats']['unlocked'], 0)
        self.assertEqual(list(self.path.iterdir()), [self.source])

    def test_language_keeps_json_reports_identical(self):
        default = self.run_cli('inspect', self.source, '--list-cheats')
        spanish = self.run_cli('--lang', 'es', 'inspect', self.source, '--list-cheats')
        self.assertEqual(spanish, default)
        self.assertEqual(spanish[0], 0)

    def test_language_option_preserves_existing_list_cheats_abbreviation(self):
        status, stdout, err = self.run_cli('inspect', self.source, '--l')
        self.assertEqual(status, 0, err)
        self.assertEqual(len(json.loads(stdout)['cheats']['entries']), len(CHEAT_IDS))

    def test_attributes_preserve_every_unlock_and_original(self):
        status, stdout, err = self.run_cli(
            'edit', self.source, '--output', self.output, '--max-attributes',
            '--lucia-profile=0', '--jason-profile=-60.5', '--health', 125,
        )
        self.assertEqual(status, 0, err)
        self.assertEqual(self.source.read_bytes(), fixture())
        modified = unpack_save(self.output.read_bytes())
        self.assertEqual(modified[UNLOCKS], unpack_save(fixture())[UNLOCKS])
        self.assertEqual(modified[PLAYER]['lucia'], {'profile': 0.0, 'skills': [99] * 8, 'meter': 100})
        self.assertEqual(modified[PLAYER]['jason']['profile'], -60.5)
        self.assertEqual(modified[STATS]['growth']['lucia'], CAP_MAX)
        self.assertEqual(modified[STATS]['levels'], CHAR_MAX)
        self.assertEqual(modified[STATS]['health'], 125)
        self.assertEqual(json.loads(stdout)['output_sha256'], hashlib.sha256(self.output.read_bytes()).hexdigest())

    def test_unlock_all_preserves_story_marker_and_other_unlocks(self):
        status, _, err = self.run_cli('edit', self.source, '--output', self.output, '--unlock-cheats')
        self.assertEqual(status, 0, err)
        modified = self.output.read_bytes()
        self.assertEqual(unpack_save(modified)[UNLOCKS][STATES]['$data'], [2] * len(CHEAT_IDS) + [0, 11])
        self.assertTrue(all(c['trackerDone'] for c in cheats_read(modified)['cheats']))

    def test_one_cheat_leaves_other_cheats_locked(self):
        status, _, err = self.run_cli('edit', self.source, '--output', self.output, '--cheat', '00000007')
        self.assertEqual(status, 0, err)
        cheats = cheats_read(self.output.read_bytes())
        self.assertEqual([row['id'] for row in cheats['cheats'] if row['unlocked']], ['00000007'])

    def test_allow_before_ending_opt_in_changes_only_extra_marker(self):
        status, _, err = self.run_cli(
            'edit', self.source, '--output', self.output, '--unlock-cheats', '--allow-before-ending',
        )
        self.assertEqual(status, 0, err)
        self.assertEqual(unpack_save(self.output.read_bytes())[UNLOCKS][STATES]['$data'][FLAG:], [2, 11])

    def test_config_applies_explicit_character_value(self):
        config = self.path / 'settings.json'
        config.write_text('{"jason_profile": -60}')
        status, _, err = self.run_cli('edit', self.source, '--output', self.output, '--config', config)
        self.assertEqual(status, 0, err)
        self.assertEqual(unpack_save(self.output.read_bytes())[PLAYER]['jason']['profile'], -60)

    def test_rejects_edit_if_engine_changes_an_unrelated_unlock(self):
        def incorrect_edit(data, options):
            edited, _ = attributes_apply(data, options)
            sections = unpack_save(edited)
            sections[UNLOCKS][STATES]['$data'][-1] = 0
            return pack_save(sections), []

        self.engine.savedit.apply = incorrect_edit
        status, _, err = self.run_cli('edit', self.source, '--output', self.output, '--lucia-profile=0')
        self.assertEqual(status, 1, err)
        self.assertIn('unlock data', err)
        status, _, err = self.run_cli('--lang', 'es', 'edit', self.source, '--output', self.output, '--lucia-profile=0')
        self.assertEqual(status, 1, err)
        self.assertIn('desbloqueo', err)
        self.assertFalse(self.output.exists())

    def test_existing_outputs_and_source_are_preserved(self):
        self.output.write_bytes(b'previous result')
        for destination in (self.output, self.source):
            with self.subTest(destination=destination):
                status, _, err = self.run_cli('edit', self.source, '--output', destination, '--unlock-cheats')
                self.assertEqual(status, 1, err)
        self.assertEqual(self.output.read_bytes(), b'previous result')
        self.assertEqual(self.source.read_bytes(), fixture())

    def test_invalid_files_and_out_of_range_profiles_leave_no_output(self):
        wrong = self.path / 'wrong.jsav'
        wrong.write_bytes(b'JSAV' + b'\0' * 512)
        for source, score in ((wrong, 0), (self.source, '-100.5'), (self.source, 'NaN')):
            with self.subTest(score=score):
                status, _, err = self.run_cli('edit', source, '--output', self.output, f'--lucia-profile={score}')
                self.assertEqual(status, 1, err)
                self.assertFalse(self.output.exists())


def one_section_jsav(payload):
    """A JSAV header and a one-entry section table around payload, which need not be valid JSON."""
    entry = (1).to_bytes(4, 'little') + bytes(8) + (36).to_bytes(4, 'little') + len(payload).to_bytes(4, 'little')
    return b'JSAV' + bytes(4) + (1).to_bytes(4, 'little') + bytes(4) + entry + payload


PERMISSIONS_APPLY = os.name != 'nt' and hasattr(os, 'geteuid') and os.geteuid() != 0


class CLIFileErrorTest(FakeEngineTest):
    """File problems the CLI meets are told with the service's own localized messages, and nothing is written."""

    def assert_refused(self, message_id, *args, folder=None):
        folder = self.path if folder is None else folder
        before = sorted(folder.iterdir())
        for language in ('en', 'es'):
            with self.subTest(language=language, message_id=message_id):
                status, stdout, err = self.run_cli('--lang', language, *args)
                self.assertEqual((status, stdout), (1, ''), err)
                self.assertEqual(err, f'Error: {translate(language, message_id)}\n')
                self.assertNotIn('.save-lab-', err)
                self.assertEqual(sorted(folder.iterdir()), before)

    def locked(self, path, mode):
        path.chmod(mode)
        self.addCleanup(path.chmod, 0o700)

    def test_missing_output_folder(self):
        self.assert_refused('output_folder', 'edit', self.source, '--output', self.path / 'no folder' / 'out.jsav',
                            '--unlock-cheats')

    @unittest.skipUnless(PERMISSIONS_APPLY, 'needs POSIX permissions and a user that is not root')
    def test_read_only_output_folder(self):
        folder = self.path / 'solo lectura ñ'
        folder.mkdir()
        self.locked(folder, 0o500)
        self.assert_refused('output_folder', 'edit', self.source, '--output', folder / 'out.jsav', '--unlock-cheats',
                            folder=folder)

    @unittest.skipUnless(PERMISSIONS_APPLY, 'needs POSIX permissions and a user that is not root')
    def test_unreadable_input(self):
        secret = self.path / 'secret.jsav'
        secret.write_bytes(fixture())
        self.locked(secret, 0o000)
        self.assert_refused('input_unreadable', 'inspect', secret)
        self.assert_refused('input_unreadable', 'edit', secret, '--output', self.output, '--unlock-cheats')

    def test_files_that_are_not_story_saves(self):
        for name, payload in (('bad json', b'{"a"'), ('bad utf-8', b'\xff\xfe'), ('deep', b'[' * 200_000)):
            source = self.path / f'{name}.jsav'
            source.write_bytes(one_section_jsav(payload))
            self.assert_refused('jsav_required', 'inspect', source)
            self.assert_refused('jsav_required', 'edit', source, '--output', self.output, '--unlock-cheats')
