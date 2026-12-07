"""The JSON-RPC editor service, in process with the fake engine and once as a real subprocess."""

import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from fake_engine import FLOAT_GROUP, INT_GROUP, fixture, make_engine, money_fixture, stats_fixture
from savelab import i18n
from savelab import service
from savelab.service import Service


ROOT = Path(__file__).resolve().parent.parent
FAKE_ENGINE = make_engine()


class ServiceTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.tmp = Path(work.name)
        self.source = self.tmp / 'story ñ.jsav'
        self.source.write_bytes(fixture())
        self.sha = hashlib.sha256(fixture()).hexdigest()
        self.sdimg_like = self.tmp / 'sdimg_story'
        self.sdimg_like.write_bytes(b'\x00sdimg_' + bytes(range(256)) * 4)
        self.next_id = 0

    def req(self, method, params=None):
        self.next_id += 1
        request = {'jsonrpc': '2.0', 'id': self.next_id, 'method': method}
        if params is not None:
            request['params'] = params
        return request

    def opened(self, data=None, name='opened.jsav'):
        if data is not None:
            self.source = self.tmp / name
            self.source.write_bytes(data)
        svc = Service(lambda: FAKE_ENGINE)
        self.assertIn('result', svc.handle(self.req('open', {'path': str(self.source)})))
        return svc

    def listing(self):
        return sorted(path.name for path in self.tmp.iterdir())

    # The brief's three tests.

    def test_open_inspect_save_round_trip(self):
        svc = Service(lambda: FAKE_ENGINE)
        self.assertEqual(svc.handle({'jsonrpc': '2.0', 'id': 1, 'method': 'open', 'params': {'path': str(self.source)}})['result']['sha256'], self.sha)
        out = self.tmp / 'edited JSAV ñ'
        res = svc.handle({'jsonrpc': '2.0', 'id': 2, 'method': 'save', 'params': {'plan': {'cheats': 'all'}, 'output': str(out)}})
        self.assertEqual(res['result']['output'], str(out)); self.assertTrue(out.exists())

    def test_refuses_existing_or_same_output_with_localized_error(self):
        svc = Service(lambda: FAKE_ENGINE); svc.handle(self.req('setLanguage', {'lang': 'es'})); svc.handle(self.req('open', {'path': str(self.source)}))
        res = svc.handle(self.req('save', {'plan': {'cheats': 'all'}, 'output': str(self.source)}))
        self.assertEqual(res['error']['data']['key'], 'output_exists')

    def test_non_jsav_input_reports_jsav_required(self):
        res = Service(lambda: FAKE_ENGINE).handle(self.req('open', {'path': str(self.sdimg_like)}))
        self.assertEqual(res['error']['data']['key'], 'jsav_required')

    # Methods.

    def test_hello_needs_no_engine(self):
        def no_engine():
            raise AssertionError('hello must not load the engine')
        res = Service(no_engine).handle(self.req('hello'))
        self.assertEqual(res, {'jsonrpc': '2.0', 'id': 1, 'result': {
            'version': service.__version__, 'engine': '1.54.0', 'languages': ['en', 'es']}})

    def test_engine_is_loaded_once(self):
        calls = []

        def factory():
            calls.append(1)
            return FAKE_ENGINE
        svc = Service(factory)
        svc.handle(self.req('open', {'path': str(self.source)}))
        svc.handle(self.req('inspect'))
        svc.handle(self.req('inspect'))
        self.assertEqual(len(calls), 1)

    def test_open_returns_name_sha_and_size(self):
        res = Service(lambda: FAKE_ENGINE).handle(self.req('open', {'path': str(self.source)}))
        self.assertEqual(res['result'], {'name': 'story ñ.jsav', 'sha256': self.sha, 'bytes': len(fixture())})

    def test_inspect_reports_every_section(self):
        svc = self.opened(money_fixture())
        report = svc.handle(self.req('inspect', {'listCheats': True}))['result']
        self.assertEqual(report['sha256'], hashlib.sha256(money_fixture()).hexdigest())
        self.assertEqual(len(report['cheats']['entries']), 62)
        self.assertEqual(report['money']['items'][0]['kind'], 'bank')
        self.assertIn('now', report['completion'])
        self.assertEqual(report['stats'], {'total': 0})

    def test_zero_balance_note_and_other_edits_still_save(self):
        svc = self.opened()
        report = svc.handle(self.req('inspect'))['result']
        self.assertEqual(report['money'], {'items': [], 'note': 'zero_not_stored'})
        out = self.tmp / 'cheats.jsav'
        self.assertIn('result', svc.handle(self.req('save', {'plan': {'cheats': 'all'}, 'output': str(out)})))

    def test_inspect_without_a_save_is_refused(self):
        res = Service(lambda: FAKE_ENGINE).handle(self.req('inspect'))
        self.assertEqual(res['error']['code'], -32000)
        self.assertEqual(res['error']['data']['key'], 'no_save_open')

    def test_failed_open_forgets_the_previous_save(self):
        svc = self.opened()
        svc.handle(self.req('open', {'path': str(self.sdimg_like)}))
        res = svc.handle(self.req('inspect'))
        self.assertEqual(res['error']['data']['key'], 'no_save_open')

    def test_garbage_after_a_jsav_header_is_not_a_story_save(self):
        broken = self.tmp / 'broken.jsav'
        data = bytearray(fixture())
        start = data.index(b'{')
        data[start:start + 8] = b'\xff\xfe!!!!!!'
        broken.write_bytes(bytes(data))
        res = Service(lambda: FAKE_ENGINE).handle(self.req('open', {'path': str(broken)}))
        self.assertEqual(res['error']['data']['key'], 'jsav_required')

    def test_asav_and_random_files_are_refused(self):
        for name, data in (('asav', b'ASAV' + b'\0' * 64), ('random', os.urandom(512)), ('empty', b'')):
            path = self.tmp / name
            path.write_bytes(data)
            res = Service(lambda: FAKE_ENGINE).handle(self.req('open', {'path': str(path)}))
            self.assertEqual(res['error']['data']['key'], 'jsav_required', name)

    def test_missing_input_is_a_local_file_error(self):
        res = Service(lambda: FAKE_ENGINE).handle(self.req('open', {'path': str(self.tmp / 'nope.jsav')}))
        self.assertEqual(res['error']['data']['key'], 'local_file')

    def test_save_returns_sha_and_log_and_never_touches_the_input(self):
        svc = self.opened(money_fixture())
        out = self.tmp / 'money.jsav'
        res = svc.handle(self.req('save', {'plan': {'money': [{'id': '0:970:cash', 'to': 'max'}]},
                                           'output': str(out)}))['result']
        self.assertEqual(res['sha256'], hashlib.sha256(out.read_bytes()).hexdigest())
        self.assertEqual(res['log'][0]['to'], 20000)
        self.assertEqual(self.source.read_bytes(), money_fixture())

    # A file name holding 'C:\\…' stands in for a Windows path on macOS and Linux; Windows can't create such a name,
    # and there the drive letter is simply part of a real absolute path.
    @unittest.skipIf(os.name == 'nt', 'a drive letter inside a file name is only possible outside Windows')
    def test_paths_with_spaces_accents_and_drive_letters_round_trip(self):
        folder = self.tmp / 'Partidas guardadas ñ é'
        folder.mkdir()
        source = folder / 'C:\\Users\\José\\My Saves\\story.jsav'
        source.write_bytes(fixture())
        svc = Service(lambda: FAKE_ENGINE)
        opened = svc.handle(self.req('open', {'path': str(source)}))['result']
        self.assertEqual(opened['sha256'], self.sha)
        output = str(folder / 'D:\\Juegos\\copia editada ñ.jsav')
        res = svc.handle(self.req('save', {'plan': {'cheats': 'all'}, 'output': output}))['result']
        self.assertEqual(res['output'], output)
        self.assertTrue(Path(output).is_file())

    @unittest.skipIf(os.name == 'nt', 'a drive letter inside a file name is only possible outside Windows')
    def test_paths_round_trip_through_the_wire(self):
        source = self.tmp / 'C:\\Saves\\ñ story.jsav'
        source.write_bytes(fixture())
        output = str(self.tmp / 'D:\\Juegos\\edición ñ.jsav')
        svc = Service(lambda: FAKE_ENGINE)
        svc.handle_line(json.dumps(self.req('open', {'path': str(source)}), ensure_ascii=False).encode())
        line = svc.handle_line(json.dumps(self.req('save', {'plan': {'cheats': 'all'}, 'output': output}),
                                          ensure_ascii=False).encode('utf-8'))
        self.assertTrue(line.endswith(b'\n'))
        self.assertEqual(json.loads(line)['result']['output'], output)

    def test_output_equal_to_input_is_refused_and_input_kept(self):
        svc = self.opened()
        before = self.listing()
        res = svc.handle(self.req('save', {'plan': {'cheats': 'all'}, 'output': str(self.source)}))
        self.assertEqual(res['error']['data']['key'], 'output_exists')
        self.assertEqual(self.source.read_bytes(), fixture())
        self.assertEqual(self.listing(), before)

    def test_existing_output_is_refused_and_left_alone(self):
        svc = self.opened()
        taken = self.tmp / 'taken.jsav'
        taken.write_bytes(b'keep me')
        before = self.listing()
        res = svc.handle(self.req('save', {'plan': {'cheats': 'all'}, 'output': str(taken)}))
        self.assertEqual(res['error']['data']['key'], 'output_exists')
        self.assertEqual(taken.read_bytes(), b'keep me')
        self.assertEqual(self.listing(), before)

    @unittest.skipIf(os.name != 'posix' or os.geteuid() == 0, 'needs a non-root POSIX user')
    def test_read_only_folder_is_refused_and_nothing_written(self):
        svc = self.opened()
        locked = self.tmp / 'locked'
        locked.mkdir()
        locked.chmod(0o555)
        self.addCleanup(locked.chmod, 0o755)
        res = svc.handle(self.req('save', {'plan': {'cheats': 'all'}, 'output': str(locked / 'out.jsav')}))
        self.assertEqual(res['error']['data']['key'], 'output_folder')
        self.assertEqual(list(locked.iterdir()), [])

    @unittest.skipIf(os.name != 'posix' or os.geteuid() == 0, 'needs a non-root POSIX user')
    def test_unreadable_folder_is_refused_and_nothing_written(self):
        svc = self.opened()
        locked = self.tmp / 'sealed'
        locked.mkdir()
        locked.chmod(0o000)
        self.addCleanup(locked.chmod, 0o755)
        res = svc.handle(self.req('save', {'plan': {'cheats': 'all'}, 'output': str(locked / 'out.jsav')}))
        self.assertEqual(res['error']['code'], -32000)
        self.assertEqual(res['error']['data']['key'], 'output_folder')
        locked.chmod(0o755)
        self.assertEqual(list(locked.iterdir()), [])

    def test_output_check_that_cannot_stat_is_refused_as_folder(self):
        svc = self.opened()
        before = self.listing()
        denied = mock.patch('pathlib.Path.exists', side_effect=PermissionError(13, 'Permission denied'))
        with denied:
            res = svc.handle(self.req('save', {'plan': {'cheats': 'all'}, 'output': str(self.tmp / 'out.jsav')}))
        self.assertEqual(res['error']['code'], -32000)
        self.assertEqual(res['error']['data']['key'], 'output_folder')
        self.assertEqual(self.listing(), before)

    def test_missing_output_folder_is_refused(self):
        svc = self.opened()
        res = svc.handle(self.req('save', {'plan': {'cheats': 'all'}, 'output': str(self.tmp / 'no' / 'x.jsav')}))
        self.assertEqual(res['error']['data']['key'], 'output_folder')
        self.assertFalse((self.tmp / 'no').exists())

    def test_errors_are_localized_with_key_and_values(self):
        svc = self.opened(money_fixture())
        plan = {'money': [{'id': '0:970:cash', 'value': 20001}]}
        english = svc.handle(self.req('preview', {'plan': plan}))['error']
        self.assertEqual(english['code'], -32000)
        self.assertEqual(english['data'], {'key': 'money_above_max', 'values': {'id': '0:970:cash', 'max': 20000}})
        self.assertEqual(english['message'], 'The amount for 0:970:cash is above its limit (20000).')
        svc.handle(self.req('setLanguage', {'lang': 'es'}))
        spanish = svc.handle(self.req('preview', {'plan': plan}))['error']
        self.assertEqual(spanish['message'], 'El importe para 0:970:cash supera su máximo (20000).')

    def test_cli_worded_errors_get_plan_wording(self):
        svc = self.opened()
        cases = (({'allowBeforeEnding': True, 'money': [{'id': 'x', 'value': 1}]}, 'before_ending_requires_cheats'),
                 ({'cheats': []}, 'cheat_count'),
                 ({'cheats': ['nope']}, 'unknown_cheat'))
        for language in ('en', 'es'):
            svc.handle(self.req('setLanguage', {'lang': language}))
            for plan, key in cases:
                error = svc.handle(self.req('preview', {'plan': plan}))['error']
                self.assertEqual(error['data']['key'], key)
                self.assertNotIn('--', error['message'])
                self.assertNotIn('inspect', error['message'])
                self.assertNotIn(' in cheat', error['message'])

    def test_engine_errors_carry_json_safe_values(self):
        engine = make_engine()

        def broken(*_):
            raise RuntimeError('boom')
        engine.checklist.read = broken
        engine.challenges.read_cheats = broken
        svc = Service(lambda: engine)
        line = svc.handle_line(json.dumps(self.req('open', {'path': str(self.source)})).encode())
        error = json.loads(line)['error']
        self.assertEqual(error['data'], {'key': 'engine_process', 'values': {'error': 'boom'}})

    def test_preview_lists_changes_and_writes_nothing(self):
        svc = self.opened(money_fixture())
        before = self.listing()
        plan = {'cheats': 'all', 'money': [{'id': '0:970:cash', 'to': 'max'}], 'completion': {'parts': ['fencing']}}
        res = svc.handle(self.req('preview', {'plan': plan}))['result']
        self.assertEqual(self.listing(), before)
        self.assertEqual(res['completionAfter'], 42.0)
        self.assertEqual(res['changes'], [
            {'label': 'Cash (Lucía)', 'from': 300, 'to': 20000},
            {'label': '100% completion', 'from': 40.0, 'to': 42.0},
            {'label': 'Cheats unlocked', 'from': 0, 'to': 62},
        ])

    def test_autosave_too_big_is_refused(self):
        """The game can't read an autosave longer than savedit.AUTOSAVE_MAX, so neither save nor preview makes one
        (upstream's app refuses it the same way); a manual slot of the same size is fine. The autosave's story file is
        memory.dat, the file inside the sdimg_sce_sdmemory slot (upstream app.py inner_name); the slot's own name counts
        too, and case is ignored."""
        engine = make_engine()
        engine.savedit.AUTOSAVE_MAX = len(fixture()) // 2
        out = self.tmp / 'edited'
        for number, name in enumerate(('memory.dat', 'MEMORY.DAT', engine.savedit.AUTOSAVE_FILE)):
            folder = self.tmp / f'autosave {number}'
            folder.mkdir()
            self.source = folder / name
            self.source.write_bytes(fixture())
            svc = Service(lambda: engine)
            self.assertIn('result', svc.handle(self.req('open', {'path': str(self.source)})))
            before = self.listing()
            for method, params in (('preview', {'plan': {'cheats': 'all'}}),
                                   ('save', {'plan': {'cheats': 'all'}, 'output': str(out)})):
                with self.subTest(name=name, method=method):
                    res = svc.handle(self.req(method, params))
                    self.assertEqual(res['error']['data']['key'], 'autosave_too_big')
                    self.assertIn('manual', res['error']['message'])
            self.assertEqual(self.listing(), before)
            self.assertFalse(out.exists())
        spanish, english = (i18n.translate(lang, 'autosave_too_big', size=1, max=2) for lang in ('es', 'en'))
        self.assertNotEqual(spanish, english)
        manual = self.tmp / 'manual slot'
        manual.write_bytes(fixture())
        svc = Service(lambda: engine)
        svc.handle(self.req('open', {'path': str(manual)}))
        self.assertIn('result', svc.handle(self.req('save', {'plan': {'cheats': 'all'}, 'output': str(out)})))

    def test_preview_runs_save_validation(self):
        svc = self.opened(stats_fixture())
        res = svc.handle(self.req('preview', {'plan': {'stats': [{'key': '$0x085ee24c:3', 'value': 9}]}}))
        self.assertEqual(res['error']['data']['key'], 'advanced_required')
        bank = svc.handle(self.req('preview', {'plan': {'money': [{'id': 'nope', 'value': 1}]}}))
        self.assertEqual(bank['error']['data']['key'], 'unknown_money')

    def test_preview_stats_change_and_engine_totals(self):
        svc = self.opened(stats_fixture())
        plan = {'advanced': True, 'stats': [{'key': '$0x085ee24c:1', 'value': 9}]}
        res = svc.handle(self.req('preview', {'plan': plan}))['result']
        self.assertEqual(res['changes'], [
            {'label': 'Workouts completed (Lucia)', 'from': 4, 'to': 9},
            {'label': 'Workouts completed', 'from': 10, 'to': 15},
        ])

    def test_preview_leaves_out_stat_rows_sent_with_their_current_value(self):
        svc = self.opened(stats_fixture())
        plan = {'advanced': True, 'stats': [
            {'key': f'{INT_GROUP}:3', 'value': 7}, {'key': f'{FLOAT_GROUP}:0', 'value': 32.670002},
            {'key': f'{INT_GROUP}:0', 'value': 10}, {'key': f'{INT_GROUP}:1', 'value': 9}]}
        res = svc.handle(self.req('preview', {'plan': plan}))['result']
        self.assertEqual(res['changes'], [
            {'label': 'Workouts completed', 'from': 10, 'to': 15},
            {'label': 'Workouts completed (Lucia)', 'from': 4, 'to': 9},
        ])

    def test_tested_preset_alone_on_a_save_with_no_readable_tested_part_is_refused_and_writes_nothing(self):
        engine = make_engine()

        def broken(data):
            raise ValueError('early story')
        for part in ('gyms', 'discovery', 'activities', 'fencing'):
            getattr(engine, part).read = broken
        svc = Service(lambda: engine)
        svc.handle(self.req('open', {'path': str(self.source)}))
        before = self.listing()
        plan = {'completion': {'parts': 'tested'}}
        self.assertEqual(svc.handle(self.req('preview', {'plan': plan}))['error']['data']['key'], 'no_edits')
        out = self.tmp / 'unchanged.jsav'
        self.assertEqual(svc.handle(self.req('save', {'plan': plan, 'output': str(out)}))['error']['data']['key'],
                         'no_edits')
        self.assertEqual(self.listing(), before)

    def test_preview_completion_is_null_when_unreadable(self):
        engine = make_engine()

        def broken(*_):
            raise ValueError('early story')
        engine.checklist.read = broken
        svc = Service(lambda: engine)
        svc.handle(self.req('open', {'path': str(self.source)}))
        report = svc.handle(self.req('inspect'))['result']
        self.assertEqual(report['completion'], {'available': False, 'reason': 'section_unavailable',
                                                'detail': 'engine_process: ValueError: early story'})
        res = svc.handle(self.req('preview', {'plan': {'cheats': 'all'}}))['result']
        self.assertIsNone(res['completionAfter'])

    def test_stats_search_pages(self):
        svc = self.opened(stats_fixture())
        res = svc.handle(self.req('stats', {'query': 'workouts', 'offset': 1, 'limit': 1}))['result']
        self.assertEqual(res['total'], 3)
        self.assertEqual(len(res['rows']), 1)
        bad = svc.handle(self.req('stats', {'query': 'x', 'offset': -1, 'limit': 1}))
        self.assertEqual(bad['error']['data']['key'], 'stats_page')

    def test_stats_unreadable_is_section_unavailable(self):
        engine = make_engine()

        def broken(text):
            raise ValueError('layout_changed')
        engine.savedit.stat_rows = broken
        svc = Service(lambda: engine)
        svc.handle(self.req('open', {'path': str(self.source)}))
        self.assertEqual(svc.handle(self.req('inspect'))['result']['stats'],
                         {'available': False, 'reason': 'section_unavailable',
                          'detail': 'engine_process: ValueError: layout_changed'})
        res = svc.handle(self.req('stats', {}))
        self.assertEqual(res['error']['code'], -32000)
        self.assertEqual(res['error']['data']['key'], 'section_unavailable')

    def test_relative_paths_are_bad_params(self):
        svc = self.opened()
        for method, params in (('open', {'path': 'story.jsav'}), ('open', {'path': os.path.join('saves', 'a.jsav')}),
                               ('save', {'plan': {'cheats': 'all'}, 'output': 'edited.jsav'})):
            with self.subTest(method=method, params=params):
                res = svc.handle(self.req(method, params))
                self.assertEqual(res['error']['code'], -32602)
        self.assertFalse(Path('edited.jsav').exists())

    def test_a_non_finite_value_in_the_log_does_not_hide_a_written_save(self):
        engine = make_engine()
        apply = engine.savedit.apply

        def odd_log(data, edits):
            result, log = apply(data, edits)
            return result, [*log, {'what': 'world', 'label': 'odd', 'from': 1.0, 'to': float('nan')}]
        engine.savedit.apply = odd_log
        svc = Service(lambda: engine)
        svc.handle(self.req('open', {'path': str(self.source)}))
        out = self.tmp / 'odd.jsav'
        line = svc.handle_line(json.dumps(self.req('save', {'plan': {'character': {'health': 100}},
                                                            'output': str(out)})).encode())
        reply = json.loads(line)
        self.assertIn('result', reply, reply)
        self.assertTrue(out.is_file())
        self.assertEqual(reply['result']['log'][-1], {'what': 'world', 'label': 'odd', 'from': 1.0, 'to': 'nan'})

    def test_a_temporary_file_held_open_after_the_link_does_not_hide_a_written_save(self):
        # A virus scanner on Windows can hold the temporary file, so removing it fails after the save was published.
        svc = self.opened()
        out = self.tmp / 'held.jsav'
        real_unlink = Path.unlink

        def held(path, *args, **kwargs):
            if path.name.startswith('.save-lab-'):
                raise PermissionError(13, 'The process cannot access the file', str(path))
            return real_unlink(path, *args, **kwargs)
        with mock.patch.object(Path, 'unlink', held):
            reply = svc.handle(self.req('save', {'plan': {'cheats': 'all'}, 'output': str(out)}))
        self.assertIn('result', reply, reply)
        self.assertEqual(reply['result']['output'], str(out))
        self.assertEqual(reply['result']['sha256'], hashlib.sha256(out.read_bytes()).hexdigest())

    def test_a_temporary_file_that_cannot_be_removed_before_the_link_still_fails_the_save(self):
        svc = self.opened()
        out = self.tmp / 'not linked.jsav'
        real_unlink = Path.unlink

        def held(path, *args, **kwargs):
            if path.name.startswith('.save-lab-'):
                raise PermissionError(13, 'The process cannot access the file', str(path))
            return real_unlink(path, *args, **kwargs)
        with mock.patch.object(Path, 'unlink', held), \
                mock.patch.object(os, 'link', side_effect=OSError(1, 'Operation not permitted')):
            reply = svc.handle(self.req('save', {'plan': {'cheats': 'all'}, 'output': str(out)}))
        self.assertIn('error', reply, reply)
        self.assertFalse(out.exists())

    def test_json_safe_keeps_structure_and_turns_the_rest_into_text(self):
        self.assertEqual(service.json_safe({'a': [1, 2.5, None, True, float('inf')], 3: ('x', b'y')}),
                         {'a': [1, 2.5, None, True, 'inf'], '3': ['x', "b'y'"]})
        self.assertEqual(service.json_safe(ValueError('boom')), 'boom')

    def test_a_failure_while_building_an_error_reply_is_internal_and_the_service_keeps_serving(self):
        svc = Service(lambda: FAKE_ENGINE)
        with mock.patch.object(service, 'translate', side_effect=RuntimeError('broken copy')), \
                contextlib.redirect_stderr(io.StringIO()) as stderr:
            for raw in (json.dumps(self.req('format')).encode(), json.dumps({'id': 9}).encode(), b'{not json',
                        json.dumps(self.req('inspect')).encode(), json.dumps(self.req('open', {})).encode()):
                with self.subTest(raw=raw):
                    reply = json.loads(svc.handle_line(raw))
                    self.assertEqual(reply['error']['code'], -32603)
                    self.assertIn('broken copy', reply['error']['message'])
            self.assertIn('RuntimeError: broken copy', stderr.getvalue())
        self.assertEqual(svc.handle(self.req('hello'))['result']['engine'], '1.54.0')

    def test_open_and_stats_log_the_cause_they_replace(self):
        broken_json = self.tmp / 'broken.jsav'
        broken_json.write_bytes(b'JSAV' + bytes(4) + (1).to_bytes(4, 'little') + bytes(4)
                                + (1).to_bytes(4, 'little') + bytes(8) + (36).to_bytes(4, 'little')
                                + (4).to_bytes(4, 'little') + b'{"a"')
        engine = make_engine()

        def broken(text):
            raise ValueError('layout\nchanged')
        engine.savedit.stat_rows = broken
        svc = Service(lambda: engine)
        with contextlib.redirect_stderr(io.StringIO()) as stderr:
            self.assertEqual(svc.handle(self.req('open', {'path': str(broken_json)}))['error']['data']['key'],
                             'jsav_required')
        self.assertEqual(len(stderr.getvalue().splitlines()), 1)
        self.assertIn('JSONDecodeError', stderr.getvalue())
        svc.handle(self.req('open', {'path': str(self.source)}))
        with contextlib.redirect_stderr(io.StringIO()) as stderr:
            self.assertEqual(svc.handle(self.req('stats', {}))['error']['data']['key'], 'section_unavailable')
        self.assertEqual(len(stderr.getvalue().splitlines()), 1)
        self.assertIn('stats: ValueError: layout changed', stderr.getvalue())

    # Protocol.

    def test_unknown_method(self):
        res = Service(lambda: FAKE_ENGINE).handle(self.req('format'))
        self.assertEqual(res['error']['code'], -32601)

    def test_bad_params(self):
        svc = Service(lambda: FAKE_ENGINE)
        # Absolute paths, so the NUL and unknown-name guards are what refuses them (a relative path fails earlier).
        for method, params in (('open', {}), ('open', {'path': 3}), ('open', {'path': ''}),
                               ('open', {'path': str(self.tmp / 'a\0b.jsav')}), ('open', {'path': 'story.jsav'}),
                               ('setLanguage', {'lang': 'fr'}), ('inspect', {'listCheats': 'yes'}),
                               ('save', {'plan': {}}), ('preview', {}), ('open', ['x']),
                               ('open', {'path': str(self.source), 'extra': 1}), ('stats', {'query': 5})):
            res = svc.handle(self.req(method, params))
            self.assertEqual(res['error']['code'], -32602, (method, params))
            self.assertIsInstance(res['error']['message'], str)

    def test_invalid_json_line(self):
        line = Service(lambda: FAKE_ENGINE).handle_line(b'{"jsonrpc": "2.0", "id": 1, "method"')
        self.assertEqual(json.loads(line), {'jsonrpc': '2.0', 'id': None, 'error': {
            'code': -32700, 'message': 'Each line must be one JSON-RPC request.'}})
        bad_utf8 = Service(lambda: FAKE_ENGINE).handle_line(b'\xff\xfe\n')
        self.assertEqual(json.loads(bad_utf8)['error']['code'], -32700)

    def test_invalid_request_and_notifications(self):
        svc = Service(lambda: FAKE_ENGINE)
        self.assertEqual(svc.handle({'id': 4, 'method': 'hello'})['error']['code'], -32600)
        self.assertEqual(svc.handle([1, 2])['error']['code'], -32600)
        self.assertIsNone(svc.handle({'jsonrpc': '2.0', 'method': 'setLanguage', 'params': {'lang': 'es'}}))
        self.assertIsNone(svc.handle_line(b'   \n'))
        res = svc.handle(self.req('open', {'path': str(self.sdimg_like)}))
        self.assertEqual(res['error']['message'], 'Se requiere un archivo JSAV descifrado del modo historia.')

    def test_unexpected_failure_is_an_internal_error_and_service_survives(self):
        engine = make_engine()
        svc = Service(lambda: engine)
        svc.handle(self.req('open', {'path': str(self.source)}))
        engine.challenges.read_cheats = lambda data: {'nope': 1}
        with contextlib.redirect_stderr(io.StringIO()) as stderr:
            res = svc.handle(self.req('inspect'))
        self.assertIn("KeyError: 'problem'", stderr.getvalue())
        self.assertEqual(res['error']['code'], -32603)
        self.assertEqual(svc.handle(self.req('hello'))['result']['engine'], '1.54.0')


class ServiceProcessTest(unittest.TestCase):
    """The real service, started the way the desktop shell starts it, with the vendored engine."""

    def run_service(self, lines):
        env = {key: value for key, value in os.environ.items() if key != 'SAVE_LAB_ENGINE'}
        env['LC_ALL'] = 'C'
        command = [sys.executable, '-I', '-c', service.BOOTSTRAP, str(ROOT)]
        payload = b''.join(json.dumps(line).encode() + b'\n' for line in lines)
        return subprocess.run(command, input=payload, capture_output=True, timeout=60, env=env, cwd=tempfile.gettempdir())

    def test_bootstrap_hello_and_non_jsav_open(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / 'carpeta ñ' / 'sdimg_ save ñ'
            path.parent.mkdir()
            path.write_bytes(b'sdimg_' + b'\0' * 100)
            done = self.run_service([
                {'jsonrpc': '2.0', 'id': 1, 'method': 'hello'},
                {'jsonrpc': '2.0', 'id': 2, 'method': 'open', 'params': {'path': str(path)}},
            ])
        self.assertEqual(done.returncode, 0, done.stderr)
        lines = done.stdout.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(json.loads(lines[0])['result']['engine'], '1.54.0')
        self.assertEqual(json.loads(lines[1])['error']['data']['key'], 'jsav_required')


if __name__ == '__main__':
    unittest.main()
