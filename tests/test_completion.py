"""100% completion: the engine's Completion parts, labelled tested or experimental, and the isolated inspect report."""

import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

TESTS = Path(__file__).resolve().parent
for directory in (TESTS.parent, TESTS):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

import fake_engine as fake  # noqa: E402
from savelab import completion, core, i18n, money  # noqa: E402
from savelab.errors import LabError, call_engine  # noqa: E402


ENGINE = fake.make_engine()


def broken(*_):
    raise ValueError('layout_changed')


def engine_with(**modules):
    """The fake engine with some modules replaced (each value is a dict of attributes to override)."""
    engine = fake.make_engine()
    for name, attributes in modules.items():
        setattr(engine, name, SimpleNamespace(**{**vars(getattr(engine, name)), **attributes}))
    return engine


# Decision 1: 'robberies' is an experimental part in savedit.COMPLETION_PARTS ('gangs' is a v1.54.0 engine part
# Save Lab does not offer).
ENGINE_WITH_BROKEN_ROBBERIES = engine_with(robberies={'read': broken})
# An early-story save where the engine can't read two of the tested parts yet.
ENGINE_WITH_BROKEN_GYMS_AND_FENCING = engine_with(gyms={'read': broken}, fencing={'read': broken})
ENGINE_WITH_NO_TESTED_PART = engine_with(**{part: {'read': broken} for part in completion.TESTED_PARTS})


class CompletionTest(fake.FakeEngineTest):
    def setUp(self):
        super().setUp()
        self.story = core.open_story(self.source, self.engine)
        self.early_save = fake.fixture()

    def assert_lab_error(self, message_id, call, **values):
        with self.assertRaises(LabError) as caught:
            call()
        self.assertEqual(caught.exception.message_id, message_id)
        for key, value in values.items():
            self.assertEqual(caught.exception.values[key], value)
        return caught.exception

    def choices(self, data):
        return fake.unpack_save(data)[fake.STATS].get('choices', {})

    # The brief's tests

    def test_tested_default_excludes_experimental_parts(self):
        plan = core.validate_plan({'completion': {'parts': 'tested'}}, ENGINE)
        parts, skipped = completion.resolve_parts(self.story.data, plan['completion']['parts'], ENGINE)
        self.assertEqual(set(parts), set(completion.TESTED_PARTS) & set(ENGINE.savedit.COMPLETION_PARTS))
        self.assertEqual(skipped, [])

    def test_failing_part_reader_is_unavailable_not_fatal(self):
        report = completion.read_completion(self.early_save, ENGINE_WITH_BROKEN_ROBBERIES)
        self.assertFalse(next(p for p in report['parts'] if p['key'] == 'robberies')['available'])
        self.assertIn('now', report)

    def test_preview_writes_nothing_and_raises_the_figure(self):
        # The brief's test used gyms; gyms completes no 100% line in the real engine, so activities (tested) is used.
        before = self.source.read_bytes()
        files = sorted(self.path.iterdir())
        after = completion.preview_completion(self.story.data, {'completion': {'parts': ['activities']}}, ENGINE)['after']
        self.assertGreater(after, completion.read_completion(self.story.data, ENGINE)['now'])
        self.assertEqual(self.source.read_bytes(), before)
        self.assertEqual(sorted(self.path.iterdir()), files)

    # read_completion

    def test_read_completion_lists_lines_and_every_part_with_its_risk(self):
        report = completion.read_completion(self.story.data, ENGINE)
        self.assertEqual(report['now'], fake.START_OVERALL)
        self.assertEqual([p['key'] for p in report['parts']], list(fake.OFFERED_PARTS))
        self.assertTrue(all(p['available'] for p in report['parts']))
        risks = {p['key']: p['risk'] for p in report['parts']}
        self.assertEqual({k for k, v in risks.items() if v == 'tested'}, {'gyms', 'discovery', 'activities', 'fencing'})
        self.assertEqual(set(risks.values()), {'tested', 'experimental'})
        self.assertEqual(report['lines'][0], {'key': 'weapons', 'label': 'WEAPONS', 'value': 0, 'of': 1, 'percent': 0.0})

    def test_tested_parts_are_the_ones_confirmed_at_1_36_2(self):
        self.assertEqual(completion.TESTED_PARTS, frozenset({'gyms', 'discovery', 'activities', 'fencing'}))

    def test_every_offered_part_has_an_everything_choice(self):
        self.assertEqual(set(completion.EVERYTHING), set(fake.OFFERED_PARTS))

    def test_new_engine_parts_are_not_offered(self):
        self.assertEqual(set(fake.NEW_PARTS) & set(completion.EVERYTHING), set())
        for part in fake.NEW_PARTS:
            self.assertIn(part, self.engine.savedit.COMPLETION_PARTS)
            self.assertFalse(hasattr(self.engine, part))
        report = core.inspect(self.story, self.engine)
        self.assertEqual([p['key'] for p in report['completion']['parts']], list(fake.OFFERED_PARTS))
        self.assertEqual({p['key'] for p in report['completion']['parts']}, set(completion.EVERYTHING))
        self.assertEqual(len(report['completion']['parts']), 11)
        self.assert_lab_error('unknown_completion_part',
                              lambda: core.validate_plan({'completion': {'parts': ['sidemissions']}}, ENGINE))

    def test_a_part_module_missing_from_the_engine_is_unavailable_not_fatal(self):
        engine = fake.make_engine()
        del engine.robberies
        report = core.inspect(self.story, engine)
        parts = {p['key']: p for p in report['completion']['parts']}
        self.assertFalse(parts['robberies']['available'])
        self.assertIn('AttributeError', parts['robberies']['detail'])
        self.assertTrue(parts['gyms']['available'])

    def test_checklist_is_read_without_its_item_check(self):
        calls = []

        def read(*args):
            calls.append(args[1:])
            return fake.checklist_read(*args)
        engine = engine_with(checklist={'read': read})
        completion.read_completion(self.story.data, engine)
        core.apply(self.story, {'completion': {'parts': ['activities']}}, engine)
        self.assertTrue(calls)
        self.assertEqual(set(calls), {(None, False)})

    # validate_plan

    def test_parts_list_is_validated_and_kept_in_engine_order(self):
        plan = core.validate_plan({'completion': {'parts': ['fencing', 'gyms', 'fencing']}}, ENGINE)
        self.assertEqual(plan['completion'], {'parts': ['gyms', 'fencing']})
        # The preset stays a preset until apply, which knows which parts this save can read.
        tested = core.validate_plan({'completion': {'parts': 'tested'}}, ENGINE)['completion']['parts']
        self.assertEqual(tested, 'tested')
        self.assertEqual(completion.resolve_parts(self.story.data, tested, ENGINE)[0],
                         ['discovery', 'gyms', 'activities', 'fencing'])

    def test_bad_completion_plans_are_refused(self):
        for value, message_id in (
            ([], 'plan_object'),
            ({'parts': 'all'}, 'completion_parts'),
            ({'parts': ['gyms', 3]}, 'completion_parts'),
            ({'parts': ['gangs']}, 'unknown_completion_part'),
            ({'parts': ['gyms'], 'level': 'full'}, 'plan_unknown_key'),
        ):
            with self.subTest(value=value):
                self.assert_lab_error(message_id, lambda: core.validate_plan({'completion': value}, ENGINE))
        self.assert_lab_error('unknown_completion_part',
                              lambda: core.validate_plan({'completion': {'parts': ['gangs']}}, ENGINE), part='gangs')
        self.assert_lab_error('plan_unknown_key',
                              lambda: core.validate_plan({'completion': {'level': 1}}, ENGINE), key='completion.level')

    def test_empty_parts_list_is_not_an_edit(self):
        self.assert_lab_error('no_edits', lambda: core.validate_plan({'completion': {'parts': []}}, ENGINE))
        self.assert_lab_error('no_edits', lambda: core.validate_plan({'completion': {}}, ENGINE))

    def test_validate_plan_leaves_the_input_alone(self):
        plan = {'completion': {'parts': ['gyms']}}
        valid = core.validate_plan(plan, ENGINE)
        self.assertIsNot(valid['completion'], plan['completion'])
        self.assertIsNot(valid['completion']['parts'], plan['completion']['parts'])
        self.assertEqual(plan, {'completion': {'parts': ['gyms']}})

    # apply

    def test_apply_sends_each_part_the_everything_choice(self):
        parts = list(fake.OFFERED_PARTS)
        data, log = core.apply(self.story, {'completion': {'parts': parts}}, self.engine)
        self.assertEqual(self.choices(data), {part: completion.EVERYTHING[part] for part in parts})
        self.assertEqual(len(log), len(parts))
        self.assertGreater(completion.read_completion(data, self.engine)['now'], fake.START_OVERALL)

    def test_everything_choices_match_save_garage_ui(self):
        self.assertEqual(completion.EVERYTHING['gyms'], {'gyms': 'all'})
        self.assertEqual(completion.EVERYTHING['discovery'], {'categories': 'all'})
        self.assertEqual(completion.EVERYTHING['activities'], {'spots': 'all', 'character': 'lucia'})
        self.assertEqual(completion.EVERYTHING['fencing'],
                         {'lines': ['narcotics', 'jewelry', 'markedbills', 'vehicles'], 'character': 'lucia'})
        self.assertNotIn('bret', completion.EVERYTHING['activities2']['lines'])
        self.assertFalse(completion.EVERYTHING['activities2']['unverified_ok'])
        # v1.54.0 pickAct: 'full' where the engine marks the line verified, 'counter' for the inferred ones.
        self.assertEqual(completion.EVERYTHING['activities2']['level'], {
            'videogames': 'full', 'races': 'full', 'racechallenges': 'counter', 'shootingranges': 'full',
            'pool': 'counter', 'minigolf': 'counter', 'drones': 'full'})
        self.assertNotIn('experimental', completion.EVERYTHING['collectibles'])

    def test_apply_does_not_share_choice_objects_with_the_engine(self):
        def keep(data, edits):
            edits['completion']['gyms']['gyms'] = 'changed'
            return fake.savedit_apply(data, edits)
        engine = engine_with(savedit={'apply': keep})
        core.apply(self.story, {'completion': {'parts': ['gyms']}}, engine)
        self.assertEqual(completion.EVERYTHING['gyms'], {'gyms': 'all'})

    def test_completion_combines_with_money_character_and_cheats(self):
        self.source.write_bytes(fake.money_fixture())
        story = core.open_story(self.source, self.engine)
        bank = money.read_money(story.data, self.engine)['items'][0]
        plan = {'completion': {'parts': 'tested'}, 'money': [{'id': bank['id'], 'to': 'max'}], 'cheats': 'all',
                'character': {'maxAttributes': True}}
        data, _ = core.apply(story, plan, self.engine)
        self.assertEqual(set(self.choices(data)), {'discovery', 'gyms', 'activities', 'fencing'})
        self.assertEqual(money.read_money(data, self.engine)['items'][0]['value'], bank['max'])
        self.assertEqual(core.read_cheats(data, self.engine)['unlocked'], core.CHEAT_COUNT)

    def test_tested_preset_skips_parts_this_save_cannot_read_and_logs_them(self):
        plan = {'completion': {'parts': 'tested'}, 'cheats': 'all'}
        data, log = core.apply(self.story, plan, ENGINE_WITH_BROKEN_GYMS_AND_FENCING)
        self.assertEqual(set(self.choices(data)), {'discovery', 'activities'})
        self.assertEqual(core.read_cheats(data, ENGINE)['unlocked'], core.CHEAT_COUNT)
        skipped = [entry for entry in log if entry.get('what') == 'completion_skipped']
        self.assertEqual(skipped, [{'what': 'completion_skipped', 'part': 'gyms', 'reason': 'section_unavailable'},
                                   {'what': 'completion_skipped', 'part': 'fencing', 'reason': 'section_unavailable'}])

    def test_tested_preset_alone_with_no_readable_part_is_refused_as_no_edits(self):
        self.assert_lab_error('no_edits', lambda: core.apply(self.story, {'completion': {'parts': 'tested'}},
                                                             ENGINE_WITH_NO_TESTED_PART))

    def test_tested_preset_with_no_readable_part_changes_nothing_but_the_rest_of_the_plan(self):
        for plan, check in (
            ({'cheats': 'all'}, lambda data: core.read_cheats(data, ENGINE)['unlocked'] == core.CHEAT_COUNT),
            ({'character': {'health': 100}}, lambda data: fake.unpack_save(data) != fake.unpack_save(self.story.data)),
        ):
            with self.subTest(plan=plan):
                data, log = core.apply(self.story, {'completion': {'parts': 'tested'}, **plan},
                                       ENGINE_WITH_NO_TESTED_PART)
                self.assertEqual(self.choices(data), {})
                self.assertTrue(check(data))
                self.assertEqual({entry['part'] for entry in log if entry.get('what') == 'completion_skipped'},
                                 set(completion.TESTED_PARTS))

    def test_an_explicit_unavailable_tested_part_is_still_refused(self):
        self.assert_lab_error('completion_part_unavailable',
                              lambda: core.apply(self.story, {'completion': {'parts': ['gyms', 'discovery']}},
                                                 ENGINE_WITH_BROKEN_GYMS_AND_FENCING), part='gyms')

    def test_unavailable_part_is_refused_before_the_engine_writes(self):
        self.assert_lab_error('completion_part_unavailable',
                              lambda: core.apply(self.story, {'completion': {'parts': ['robberies']}},
                                                 ENGINE_WITH_BROKEN_ROBBERIES), part='robberies')

    def test_figure_that_drops_or_does_not_add_up_is_refused(self):
        def lower(data, edits):
            result, log = fake.savedit_apply(data, edits)
            sections = fake.unpack_save(result)
            sections[fake.STATS]['overall'] = fake.START_OVERALL - 1
            sections[fake.STATS]['completed'] = []
            return fake.pack_save(sections), log

        def unsynced(data, edits):
            result, log = fake.savedit_apply(data, edits)
            sections = fake.unpack_save(result)
            sections[fake.STATS]['overall'] = 99.0
            return fake.pack_save(sections), log

        for apply in (lower, unsynced):
            with self.subTest(apply=apply.__name__):
                engine = engine_with(savedit={'apply': apply})
                self.assert_lab_error('completion_verification',
                                      lambda: core.apply(self.story, {'completion': {'parts': ['gyms']}}, engine))

    def test_figure_that_goes_down_but_adds_up_is_refused(self):
        # Stored equals computed and re-applying is stable, so only the "must not go down" check can catch it.
        done, _ = core.apply(self.story, {'completion': {'parts': ['activities']}}, self.engine)
        self.source.write_bytes(done)
        story = core.open_story(self.source, self.engine)
        self.assertEqual(completion.read_completion(story.data, self.engine)['now'],
                         fake.checklist_overall(['activities']))

        def undo(data, edits):
            result, log = fake.savedit_apply(data, edits)
            if not edits.get('completion'):
                return result, log
            sections = fake.unpack_save(result)
            sections[fake.STATS]['completed'] = []
            sections[fake.STATS]['overall'] = fake.checklist_overall([])
            return fake.pack_save(sections), log

        engine = engine_with(savedit={'apply': undo})
        self.assert_lab_error('completion_verification',
                              lambda: core.apply(story, {'completion': {'parts': ['gyms']}}, engine))

    def test_completion_that_lowers_a_character_meter_is_refused(self):
        def drain(data, edits):
            result, log = fake.savedit_apply(data, edits)
            if not edits.get('completion'):
                return result, log
            sections = fake.unpack_save(result)
            sections[fake.PLAYER]['lucia']['meter'] = 50
            return fake.pack_save(sections), log

        engine = engine_with(savedit={'apply': drain})
        plan = {'character': {'maxAttributes': True}, 'completion': {'parts': ['gyms']}}
        self.assert_lab_error('incomplete_meter', lambda: core.apply(self.story, plan, engine), who='lucia')

    def test_part_that_does_not_read_back_as_complete_is_refused(self):
        def forgetful(data, edits):
            result, log = fake.savedit_apply(data, edits)
            sections = fake.unpack_save(result)
            sections[fake.STATS]['forgotten'] = sections[fake.STATS].get('forgotten', 0) + 1
            return fake.pack_save(sections), log

        engine = engine_with(savedit={'apply': forgetful})
        self.assert_lab_error('completion_verification',
                              lambda: core.apply(self.story, {'completion': {'parts': ['gyms']}}, engine))

    def test_completion_that_touches_unlocks_or_money_is_refused(self):
        self.source.write_bytes(fake.money_fixture())
        story = core.open_story(self.source, self.engine)

        def unlocks(data, edits):
            result, log = fake.savedit_apply(data, edits)
            sections = fake.unpack_save(result)
            sections[fake.UNLOCKS][fake.STATES]['$data'][fake.FLAG + 1] = 0
            return fake.pack_save(sections), log

        def balances(data, edits):
            result, log = fake.savedit_apply(data, edits)
            if not edits.get('completion'):
                return result, log
            sections = fake.unpack_save(result)
            sections[fake.MONEY]['items'][1]['value'] = 7
            return fake.pack_save(sections), log

        for apply, message_id in ((unlocks, 'completion_changed_unlocks'), (balances, 'money_verification')):
            with self.subTest(apply=apply.__name__):
                engine = engine_with(savedit={'apply': apply})
                self.assert_lab_error(message_id,
                                      lambda: core.apply(story, {'completion': {'parts': ['gyms']}}, engine))

    # Engine v1.54.0: activities2 'full' lines raise their own entries in the unlock lists

    def activity_states(self, data):
        lists = fake.unpack_save(data)[fake.UNLOCKS]
        return {key & 0xffffffff: state for key, state in zip(lists[fake.IDS]['$data'], lists[fake.STATES]['$data'])}

    def activity_story(self):
        self.source.write_bytes(fake.activities_fixture())
        return core.open_story(self.source, self.engine)

    def test_activities_raises_only_the_unlocks_of_its_full_lines(self):
        story = self.activity_story()
        before = self.activity_states(story.data)
        data, _ = core.apply(story, {'completion': {'parts': ['activities2']}}, self.engine)
        after = self.activity_states(data)
        ids = fake.ACTIVITY_UNLOCK_IDS
        raised = {ids['unlock_arcade_game'], ids['unlock_racing_series'], ids['unlock_drone_fee_paid']}
        self.assertEqual(completion.raisable_unlocks(['activities2'], self.engine), raised)
        self.assertEqual({key for key in after if after[key] != before[key]}, raised)
        self.assertEqual({key: after[key] for key in raised}, {key: before[key] | 2 for key in raised})
        self.assertEqual(after[ids['unlock_race_challenge_trial']], 0)

    def test_activities_combines_with_cheats_and_every_other_part(self):
        story = self.activity_story()
        plan = {'completion': {'parts': list(completion.offered_parts(self.engine))}, 'cheats': 'all',
                'character': {'maxAttributes': True}}
        data, _ = core.apply(story, plan, self.engine)
        self.assertEqual(core.read_cheats(data, self.engine)['unlocked'], core.CHEAT_COUNT)
        self.assertEqual(self.activity_states(data)[fake.ACTIVITY_UNLOCK_IDS['unlock_arcade_game']], 2)

    def test_other_unlock_changes_during_completion_are_still_refused(self):
        story = self.activity_story()
        ids = fake.ACTIVITY_UNLOCK_IDS

        def changing(change):
            def apply(data, edits):
                result, log = fake.savedit_apply(data, edits)
                if not edits.get('completion'):
                    return result, log
                sections = fake.unpack_save(result)
                lists = sections[fake.UNLOCKS]
                change(lists[fake.IDS]['$data'], lists[fake.STATES]['$data'])
                return fake.pack_save(sections), log
            return engine_with(savedit={'apply': apply})

        def set_state(name, state):
            def change(keys, states):
                states[[key & 0xffffffff for key in keys].index(ids[name])] = state
            return change

        def drop_last(keys, states):
            keys.pop()
            states.pop()

        cases = {
            'a counter line raised': (['activities2'], set_state('unlock_race_challenge_trial', 2)),
            'another bit set': (['activities2'], set_state('unlock_arcade_game', 6)),
            'a full line lowered': (['activities2'], set_state('unlock_racing_series', 0)),
            'an entry outside the activity lines': (['activities2'],
                                                    lambda keys, states: states.__setitem__(fake.FLAG + 1, 0)),
            'an entry removed': (['activities2'], drop_last),
            'an activity entry raised by another part': (['gyms'], set_state('unlock_arcade_game', 2)),
        }
        for case, (parts, change) in cases.items():
            with self.subTest(case=case):
                self.assert_lab_error('completion_changed_unlocks',
                                      lambda: core.apply(story, {'completion': {'parts': parts}}, changing(change)))

    # preview_completion

    def test_preview_of_a_part_without_a_line_leaves_the_figure(self):
        report = completion.read_completion(self.story.data, ENGINE)
        after = completion.preview_completion(self.story.data, {'completion': {'parts': ['gyms']}}, ENGINE)['after']
        self.assertEqual(after, report['now'])

    def test_preview_validates_the_plan(self):
        self.assert_lab_error('unknown_completion_part',
                              lambda: completion.preview_completion(self.story.data, {'completion': {'parts': ['x']}},
                                                                    ENGINE))

    def test_preview_takes_only_a_whole_plan(self):
        self.assert_lab_error('plan_unknown_key',
                              lambda: completion.preview_completion(self.story.data, {'parts': ['activities']}, ENGINE),
                              key='parts')
        self.assert_lab_error('plan_object',
                              lambda: completion.preview_completion(self.story.data, [], ENGINE), key='plan')

    def test_preview_of_the_tested_preset_skips_unreadable_parts(self):
        after = completion.preview_completion(self.story.data, {'completion': {'parts': 'tested'}},
                                              ENGINE_WITH_BROKEN_GYMS_AND_FENCING)['after']
        self.assertEqual(after, fake.checklist_overall(['activities']))

    def test_verification_message_is_generic(self):
        self.assertEqual(i18n.translate('en', 'completion_verification'),
                         'The completion change could not be verified.')
        self.assertEqual(i18n.translate('es', 'completion_verification'),
                         'No se pudo verificar el cambio de completado.')

    # inspect isolation (decision 2)

    def test_inspect_reports_completion(self):
        report = core.inspect(self.story, self.engine)
        self.assertEqual(report['completion'], completion.read_completion(self.story.data, self.engine))
        status, stdout, err = self.run_cli('inspect', self.source)
        self.assertEqual(status, 0, err)
        self.assertEqual(json.loads(stdout)['completion'], report['completion'])

    def test_broken_part_reader_leaves_inspect_working(self):
        report = core.inspect(self.story, ENGINE_WITH_BROKEN_ROBBERIES)
        parts = {p['key']: p['available'] for p in report['completion']['parts']}
        self.assertFalse(parts['robberies'])
        self.assertTrue(parts['gyms'])
        self.assertIn('players', report)

    def test_broken_checklist_makes_only_completion_unavailable(self):
        engine = engine_with(checklist={'read': broken})
        report = core.inspect(self.story, engine)
        self.assertEqual(report['completion'], {'available': False, 'reason': 'section_unavailable',
                                                'detail': 'engine_process: ValueError: layout_changed'})
        self.assertEqual(report['money'], {'items': [], 'note': 'zero_not_stored'})
        self.assertEqual(report['cheats']['known'], core.CHEAT_COUNT)

    def test_broken_money_scan_leaves_cheats_and_characters_working(self):
        self.source.write_bytes(fake.money_fixture())
        engine = engine_with(money={'scan': broken})
        story = core.open_story(self.source, engine)
        report = core.inspect(story, engine)
        self.assertEqual(report['money'], {'available': False, 'reason': 'section_unavailable',
                                           'detail': 'engine_process: ValueError: layout_changed'})
        self.assertEqual(report['cheats']['unlocked'], 0)
        self.assertEqual(set(report['players']), {'lucia', 'jason'})
        self.assertIn('now', report['completion'])
        data, _ = core.apply(story, {'cheats': 'all', 'character': {'profiles': {'lucia': 0}}}, engine)
        core.write_new_file(self.output, data)
        self.assertEqual(core.read_cheats(self.output.read_bytes(), engine)['unlocked'], core.CHEAT_COUNT)

    def test_broken_character_readers_leave_the_rest_working(self):
        engine = engine_with(growth={'read': broken}, levels={'read': broken}, world={'read': broken})
        report = core.inspect(self.story, engine)
        for key in ('capacities', 'levels', 'world'):
            self.assertEqual(report[key], {'available': False, 'reason': 'section_unavailable',
                                           'detail': 'engine_process: ValueError: layout_changed'})
        self.assertIn('now', report['completion'])

    def test_unavailable_section_carries_a_short_cause(self):
        def lookup(*_):
            raise KeyError('problem')

        def wordy(*_):
            raise ValueError('x' * 500 + '\nsecond line')

        def two_lines(*_):
            raise ValueError('two\n  lines')

        self.assertEqual(core.isolated(lookup), {'available': False, 'reason': 'section_unavailable',
                                                 'detail': "KeyError: 'problem'"})
        long = core.isolated(wordy)['detail']
        self.assertEqual(len(long), 200)
        self.assertTrue(long.startswith('ValueError: xxx'))
        self.assertEqual(core.isolated(lambda: (_ for _ in ()).throw(LabError('cheat_structure')))['detail'],
                         'cheat_structure')
        engine_long = core.isolated(call_engine, wordy)['detail']
        self.assertEqual(len(engine_long), 200)
        self.assertTrue(engine_long.startswith('engine_process: ValueError: xxx'))
        self.assertEqual(core.isolated(call_engine, two_lines)['detail'], 'engine_process: ValueError: two lines')

    def test_unavailable_part_carries_a_short_cause_and_available_parts_do_not(self):
        parts = {p['key']: p for p in completion.read_completion(self.early_save, ENGINE_WITH_BROKEN_ROBBERIES)['parts']}
        self.assertEqual(parts['robberies'], {'key': 'robberies', 'risk': 'experimental', 'available': False,
                                              'detail': 'engine_process: ValueError: layout_changed'})
        self.assertEqual(parts['gyms'], {'key': 'gyms', 'risk': 'tested', 'available': True})

    def test_new_messages_exist_in_both_languages(self):
        for message_id, values in (
            ('section_unavailable', {}),
            ('completion_parts', {}),
            ('unknown_completion_part', {'part': 'gangs'}),
            ('completion_part_unavailable', {'part': 'robberies'}),
            ('completion_verification', {}),
            ('completion_changed_unlocks', {}),
        ):
            with self.subTest(message_id=message_id):
                spanish = i18n.translate('es', message_id, **values)
                english = i18n.translate('en', message_id, **values)
                self.assertNotEqual(spanish, english)
                for value in values.values():
                    self.assertIn(value, spanish)
                    self.assertIn(value, english)
        self.assertEqual(i18n.translate('en', 'section_unavailable'), 'Not available for this save.')


if __name__ == '__main__':
    unittest.main()
