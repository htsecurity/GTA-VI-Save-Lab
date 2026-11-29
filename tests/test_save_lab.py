import contextlib
import hashlib
import io
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import save_lab


IDS = '$0xc17a88eb'
STATES = '$0xd681b464'
CODE = '$0x7a47cb05'
PLAYER, STATS, CHALLENGES, UNLOCKS = 0x22A87829, 0x0635CBD9, 0x3000010D, 0x6DF5D2CF
CHEAT_IDS = list(range(61))
MARKER, OTHER = 99, 100
CAP_MAX = {'healthmax': 100, 'staminamax': 100, 'meleestaminamax': 100, 'specialabilitymax': 100}
LEVEL_MAX = {'muscle': 4, 'cardio': 3, 'focus': 3}
CLI = Path(save_lab.__file__)


def pack_save(sections):
    result = bytearray(b'JSAV' + struct.pack('<III', 3, len(sections), 0))
    result += b'\0' * (20 * len(sections))
    for index, (key, payload) in enumerate(sections.items()):
        section = json.dumps({CODE: {f'$0x{key:08x}': payload}}, separators=(',', ':')).encode()
        struct.pack_into('<IIIII', result, 16 + index * 20, key, 1, 0, len(result), len(section))
        result += section
    return bytes(result) + b'\0' * 4


def unpack_save(data):
    sections = {}
    for index in range(struct.unpack_from('<I', data, 8)[0]):
        key, _, _, start, size = struct.unpack_from('<IIIII', data, 16 + index * 20)
        sections[key] = json.loads(data[start:start + size])[CODE][f'$0x{key:08x}']
    return sections


def fixture():
    return pack_save({
        PLAYER: {who: {'profile': -25.0, 'skills': [20] * 8, 'meter': 50} for who in ('lucia', 'jason')},
        STATS: {},
        CHALLENGES: {'done': [False] * 61},
        0x038B7DFC: {IDS: {'$content': 'int_array'}, STATES: {'$content': 'char_array'}},
        UNLOCKS: {
            IDS: {'$content': 'int_array', '$data': CHEAT_IDS + [MARKER, OTHER]},
            STATES: {'$content': 'char_array', '$data': [0] * 62 + [11]},
        },
    })


def cheats_read(data):
    sections = unpack_save(data)
    values = sections[UNLOCKS][STATES]['$data']
    done = sections[CHALLENGES]['done']
    cheats = [
        {'id': f'{i:08x}', 'unlocked': bool(values[i] & 2), 'trackerDone': done[i]}
        for i in CHEAT_IDS
    ]
    return {'problem': None, 'cheats': cheats, 'unlocked': sum(c['unlocked'] for c in cheats),
            'storyFlag': {'id': f'{MARKER:08x}', 'state': values[61], 'set': bool(values[61] & 2)}}


def cheats_apply(data, choice):
    sections = unpack_save(data)
    selected = CHEAT_IDS if choice['cheats'] == 'all' else [int(key, 16) for key in choice['cheats']]
    for i in selected:
        sections[UNLOCKS][STATES]['$data'][i] |= 2
        sections[CHALLENGES]['done'][i] = True
    if choice['story_flag']:
        sections[UNLOCKS][STATES]['$data'][61] |= 2
    return pack_save(sections), []


def attributes_apply(data, edits):
    sections = unpack_save(data)
    world = edits['world']
    for who, saved in sections[PLAYER].items():
        change = world.get(who, {})
        if 'profile' in change:
            saved['profile'] = change['profile']
        if change.get('meter') == 'full':
            saved['meter'] = 100
        if 'skills' in change:
            saved['skills'] = [max(slot, change['skills']) for slot in saved['skills']]
    sections[STATS].update({key: world[key] for key in ('growth', 'levels', 'health') if key in world})
    return pack_save(sections), []


def attributes_read(data):
    return {'characters': [dict(values, key=who) for who, values in unpack_save(data)[PLAYER].items()]}


def stats_read(data, key, columns, convert):
    stored = unpack_save(data)[STATS].get(key, {})
    return {'problem': None, 'characters': [{
        'key': who, columns: {attr: convert(value) for attr, value in stored.get(who, {}).items()},
    } for who in ('lucia', 'jason')]}


class CLILanguageTest(unittest.TestCase):
    def invoke(self, *args):
        return subprocess.run(
            [sys.executable, '-X', 'utf8', str(CLI), *map(str, args)],
            capture_output=True, text=True, encoding='utf-8',
        )

    def test_help_uses_selected_language_on_main_and_subcommand(self):
        for args, heading, text in (
            (('--help',), 'uso:', 'Examina y edita'),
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
            for language, text in (('en', 'Use the official v1.36.2 source'), ('es', 'Usa el código oficial v1.36.2')):
                with self.subTest(language=language):
                    result = self.invoke('--engine', checkout, 'inspect', source, '--lang', language)
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertIn(text, result.stderr)

    def test_required_argument_errors_use_selected_language(self):
        for language, text in (('en', 'arguments are required'), ('es', 'argumentos son obligatorios')):
            with self.subTest(language=language):
                result = self.invoke('--lang', language, 'inspect', 'missing.jsav')
                self.assertEqual(result.returncode, 2)
                self.assertIn(text, result.stderr)


class SaveLabTest(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.path = Path(self.work.name)
        self.source = self.path / 'story.jsav'
        self.source.write_bytes(fixture())
        self.output = self.path / 'modified.jsav'
        self.engine = SimpleNamespace(
            challenges=SimpleNamespace(SEC=CHALLENGES, K_UNLOCK_IDS=IDS, K_UNLOCK_STATES=STATES,
                                       UNLOCKED=2, read_cheats=cheats_read, apply_cheats=cheats_apply),
            featurelib=SimpleNamespace(STATS=STATS, CODE=CODE),
            growth=SimpleNamespace(MAX=100, SEC=PLAYER, CAPACITY=CAP_MAX, read=lambda data: stats_read(
                data, 'growth', 'capacities', lambda value: {'value': value, 'consistent': True})),
            levels=SimpleNamespace(LEVEL_MAX=LEVEL_MAX, read=lambda data: stats_read(
                data, 'levels', 'levels', lambda value: {'value': value, 'stat': value})),
            player=SimpleNamespace(METER_FULL=100, SKILL_MAX=99, PROFILE_MIN=-100.0, PROFILE_MAX=0.25,
                                   profile_token=lambda v: f'{v:.6f}'.encode(), read=attributes_read),
            savedit=SimpleNamespace(apply=attributes_apply),
            world=SimpleNamespace(HEALTH_MAX=250, read=lambda data: {
                'health': unpack_save(data)[STATS].get('health', 45)
            }),
        )
        loader = patch('save_lab.load_engine', return_value=contextlib.nullcontext(self.engine))
        loader.start()
        self.addCleanup(loader.stop)

    def run_cli(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = save_lab.main(['--engine', str(self.path), *map(str, args)])
        return status, stdout.getvalue(), stderr.getvalue()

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
        english = self.run_cli('--lang', 'en', 'inspect', self.source, '--list-cheats')
        self.assertEqual(english, default)
        self.assertEqual(english[0], 0)

    def test_language_option_preserves_existing_list_cheats_abbreviation(self):
        status, stdout, err = self.run_cli('inspect', self.source, '--l')
        self.assertEqual(status, 0, err)
        self.assertEqual(len(json.loads(stdout)['cheats']['entries']), 61)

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
        self.assertEqual(modified[STATS]['levels']['jason'], LEVEL_MAX)
        self.assertEqual(modified[STATS]['health'], 125)
        self.assertEqual(json.loads(stdout)['output_sha256'], hashlib.sha256(self.output.read_bytes()).hexdigest())

    def test_unlock_all_preserves_story_marker_and_other_unlocks(self):
        status, _, err = self.run_cli('edit', self.source, '--output', self.output, '--unlock-cheats')
        self.assertEqual(status, 0, err)
        modified = self.output.read_bytes()
        self.assertEqual(unpack_save(modified)[UNLOCKS][STATES]['$data'], [2] * 61 + [0, 11])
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
        self.assertEqual(unpack_save(self.output.read_bytes())[UNLOCKS][STATES]['$data'][61:], [2, 11])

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
