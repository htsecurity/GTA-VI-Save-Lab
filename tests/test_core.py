"""The savelab core API, and CLI outputs recorded before the savelab refactor replayed against today's code."""

import hashlib
import json
import sys
import unittest
from functools import partial
from pathlib import Path

TESTS = Path(__file__).resolve().parent
for directory in (TESTS.parent, TESTS):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

import engine_loader  # noqa: E402
import lab_messages  # noqa: E402
import fake_engine as fake  # noqa: E402
from savelab import core, errors, i18n  # noqa: E402


GOLDEN = Path(__file__).with_name('cli_golden.json')
EXAMPLES = Path(__file__).resolve().parents[1] / 'examples'


class CliGoldenTest(fake.FakeEngineTest):
    """The fake engine, extended with vests and armour."""

    def setUp(self):
        super().setUp()
        self.source.write_bytes(fake.armour_fixture())
        self.engine.savedit.apply = partial(fake.savedit_apply, world_apply=fake.armour_apply)
        self.engine.world.read = fake.world_read

    def run_scenario(self, name, scenario):
        config = self.path / f'{name}.json'
        if scenario.get('config') is not None:
            config.write_text(scenario['config'], encoding='utf-8')
        output = self.path / f'{name}.jsav'
        args = [arg.format(source=self.source, output=output, config=config, examples=EXAMPLES)
                for arg in scenario['args']]
        status, stdout, stderr = self.run_cli(*args)
        digest = hashlib.sha256(output.read_bytes()).hexdigest() if output.exists() else None
        return {'status': status, 'stdout': stdout, 'stderr': stderr, 'output_sha256': digest}

    def test_cli_matches_outputs_recorded_before_refactor(self):
        golden = json.loads(GOLDEN.read_text(encoding='utf-8'))
        self.assertGreater(len(golden), 0)
        for name, scenario in golden.items():
            with self.subTest(scenario=name):
                expected = {key: scenario[key] for key in ('status', 'stdout', 'stderr', 'output_sha256')}
                self.assertEqual(self.run_scenario(name, scenario), expected)


class CoreTest(fake.FakeEngineTest):
    def assert_lab_error(self, message_id, call, **values):
        with self.assertRaises(lab_messages.LabError) as caught:
            call()
        self.assertEqual(caught.exception.message_id, message_id)
        for key, value in values.items():
            self.assertEqual(caught.exception.values[key], value)

    def test_open_story_holds_bytes_hash_and_original_unlocks(self):
        story = core.open_story(self.source, self.engine)
        self.assertEqual(story.path, self.source)
        self.assertEqual(story.data, fake.fixture())
        self.assertEqual(story.sha256, hashlib.sha256(fake.fixture()).hexdigest())
        self.assertEqual(story.unlocks, core.parse_story(fake.fixture(), self.engine))

    def test_open_story_rejects_files_that_are_not_story_saves(self):
        wrong = self.path / 'wrong.jsav'
        wrong.write_bytes(b'NOPE' + bytes(64))
        self.assert_lab_error('jsav_required', lambda: core.open_story(wrong, self.engine))
        self.assert_lab_error('local_file', lambda: core.open_story(self.path / 'missing.jsav', self.engine))

    def test_inspect_matches_cli_report(self):
        report = core.inspect(core.open_story(self.source, self.engine), self.engine, list_cheats=True)
        status, stdout, err = self.run_cli('inspect', self.source, '--list-cheats')
        self.assertEqual(status, 0, err)
        self.assertEqual(report, json.loads(stdout))

    def test_every_schema_key_is_implemented(self):
        self.assertEqual(core.RESERVED_PLAN_KEYS, ())
        plan = {'cheats': 'all', 'stats': [], 'advanced': False}
        self.assertEqual(core.validate_plan(plan, self.engine), plan)

    def test_unknown_plan_keys_are_rejected(self):
        for plan, key in (({'cheat': ['1']}, 'cheat'), ({'character': {'armour': True}}, 'character.armour'),
                          ({'character': {'profiles': {'michael': 0}}}, 'character.profiles.michael')):
            with self.subTest(key=key):
                self.assert_lab_error('plan_unknown_key', lambda: core.validate_plan(plan, self.engine), key=key)

    def test_plan_sections_must_be_objects(self):
        for plan, key in (([], 'plan'), ({'character': []}, 'character'),
                          ({'character': {'profiles': 1}}, 'character.profiles')):
            with self.subTest(key=key):
                self.assert_lab_error('plan_object', lambda: core.validate_plan(plan, self.engine), key=key)

    def test_plan_errors_name_plan_keys(self):
        for plan, message_id, name in (
            ({'character': {'health': 0}}, 'range_option', 'character.health'),
            ({'character': {'profiles': {'jason': 5}}}, 'range_option', 'character.profiles.jason'),
            ({'cheats': 'all', 'allowBeforeEnding': 'yes'}, 'boolean_option', 'allowBeforeEnding'),
            ({'character': {'fullArmour': 1}}, 'boolean_option', 'character.fullArmour'),
        ):
            with self.subTest(name=name):
                self.assert_lab_error(message_id, lambda: core.validate_plan(plan, self.engine), name=name)
        self.assert_lab_error('cheat_count', lambda: core.validate_plan({'cheats': 'some'}, self.engine))
        self.assert_lab_error('no_edits', lambda: core.validate_plan({}, self.engine))
        self.assert_lab_error('before_ending_requires_cheats',
                              lambda: core.validate_plan({'allowBeforeEnding': True}, self.engine))

    def test_validate_plan_returns_a_new_plan_and_leaves_the_input_alone(self):
        plan = {'cheats': ['00000001'], 'character': {'profiles': {'lucia': 0}, 'maxAttributes': False}}
        snapshot = json.loads(json.dumps(plan))
        valid = core.validate_plan(plan, self.engine)
        self.assertEqual(valid, plan)
        self.assertIsNot(valid, plan)
        self.assertIsNot(valid['character'], plan['character'])
        self.assertIsNot(valid['character']['profiles'], plan['character']['profiles'])
        self.assertIsNot(valid['cheats'], plan['cheats'])
        self.assertEqual(plan, snapshot)

    def test_apply_selected_cheats_matches_cli(self):
        plan = {'cheats': ['00000007'], 'allowBeforeEnding': True}
        via_core, _ = core.apply(core.open_story(self.source, self.engine), plan, self.engine)
        status, _, err = self.run_cli('edit', self.source, '--output', self.output, '--cheat', '00000007',
                                      '--allow-before-ending')
        self.assertEqual(status, 0, err)
        self.assertEqual(via_core, self.output.read_bytes())

    def test_lab_error_is_one_class_everywhere(self):
        self.assertIs(lab_messages.LabError, errors.LabError)
        self.assertIs(engine_loader.LabError, errors.LabError)
        self.assertIs(lab_messages.translate, i18n.translate)

    def test_version_is_1_1_0(self):
        import savelab
        self.assertEqual(savelab.__version__, '1.1.0')

    def test_plan_messages_exist_in_both_languages(self):
        for message_id in ('plan_unknown_key', 'plan_not_available', 'plan_object'):
            with self.subTest(message_id=message_id):
                spanish = i18n.translate('es', message_id, key='money')
                english = i18n.translate('en', message_id, key='money')
                self.assertIn('money', spanish)
                self.assertIn('money', english)
                self.assertNotEqual(spanish, english)


class EngineV154Test(fake.FakeEngineTest):
    """What changed with Save Garage v1.54.0: a cheat table the engine can't read, Jason's top strength, the stored
    vest, the engine's own refusal codes and the autosave size limit."""

    def assert_lab_error(self, message_id, call):
        with self.assertRaises(lab_messages.LabError) as caught:
            call()
        self.assertEqual(caught.exception.message_id, message_id)
        return caught.exception

    def test_cheats_layout_problem_keeps_save_editable(self):
        self.source.write_bytes(fake.money_fixture())
        self.engine.challenges.read_cheats = lambda data: {'problem': 'cheats_layout', 'cheats': []}
        story = core.open_story(self.source, self.engine)
        report = core.inspect(story, self.engine, list_cheats=True)
        self.assertEqual(report['cheats'], {'available': False, 'reason': 'cheats_unavailable'})
        self.assertEqual(len(report['money']['items']), 4)
        result, _ = core.apply(story, {'money': [{'id': '0:912:bank', 'value': 5000}]}, self.engine)
        self.assertEqual(fake.money_scan(result)['items'][0]['value'], 5000)
        result, _ = core.apply(story, {'character': {'maxAttributes': True}, 'completion': {'parts': ['gyms']}},
                               self.engine)
        self.assertNotEqual(result, story.data)
        for plan in ({'cheats': 'all'}, {'cheats': ['00000001'], 'money': [{'id': '0:912:bank', 'value': 5000}]}):
            with self.subTest(plan=plan):
                self.assert_lab_error('cheats_unavailable', lambda: core.apply(story, plan, self.engine))

    def test_cheats_that_become_unreadable_after_an_edit_fail_verification(self):
        self.source.write_bytes(fake.money_fixture())
        story = core.open_story(self.source, self.engine)
        readable = self.engine.challenges.read_cheats
        self.engine.challenges.read_cheats = (
            lambda data: readable(data) if data == story.data else {'problem': 'cheats_layout', 'cheats': []})
        self.assert_lab_error('money_changed_unlocks', lambda: core.apply(
            story, {'money': [{'id': '0:912:bank', 'value': 5000}]}, self.engine))

    def test_max_attributes_uses_char_max(self):
        sent = []

        def keep(data, edits):
            sent.append(edits)
            return fake.savedit_apply(data, edits)
        self.engine.savedit.apply = keep
        core.apply(core.open_story(self.source, self.engine), {'character': {'maxAttributes': True}}, self.engine)
        self.assertEqual(sent[0]['world']['levels'], {'lucia': {'muscle': 4, 'cardio': 3, 'focus': 3},
                                                      'jason': {'muscle': 3, 'cardio': 3, 'focus': 3}})

    def test_inspect_reports_engine_limits(self):
        report = core.inspect(core.open_story(self.source, self.engine), self.engine)
        self.assertEqual(report['limits'], {'profileMin': self.engine.player.PROFILE_MIN,
                                            'profileMax': self.engine.player.PROFILE_MAX,
                                            'healthMax': self.engine.world.HEALTH_MAX})

    def test_stuck_jason_is_reported_and_repaired(self):
        # A save Save Lab 1.0 maxed out: Jason's strength at 4, above his top level (3). The fake engine refuses to
        # write that, so the save is built directly.
        sections = fake.unpack_save(fake.fixture())
        sections[fake.STATS]['levels'] = {'lucia': dict(fake.LEVEL_MAX), 'jason': dict(fake.LEVEL_MAX)}
        self.source.write_bytes(fake.pack_save(sections))
        story = core.open_story(self.source, self.engine)
        report = core.inspect(story, self.engine)
        jason = next(c for c in report['levels']['characters'] if c['key'] == 'jason')
        self.assertEqual(jason['levels']['muscle'], {'value': 4, 'stat': 4, 'max': 3, 'stuck': True})
        self.assertIn('above_top', jason['body']['problems'])
        self.assertIsNotNone(report['levels']['repair'])

        result, _ = core.apply(story, {'character': {'maxAttributes': True}}, self.engine)
        after = fake.levels_read(result)
        levels = {c['key']: {a: x['value'] for a, x in c['levels'].items()} for c in after['characters']}
        self.assertEqual(levels, fake.CHAR_MAX)
        self.assertTrue(all(not x['stuck'] for c in after['characters'] for x in c['levels'].values()))
        self.assertEqual([c['body']['problems'] for c in after['characters']], [[], []])
        self.assertIsNone(after['repair'])

    def armour_engine(self):
        self.source.write_bytes(fake.armour_fixture())
        self.engine.savedit.apply = partial(fake.savedit_apply, world_apply=fake.armour_apply)
        self.engine.world.read = fake.world_read
        return core.open_story(self.source, self.engine)

    def test_full_armour_accepts_stored_vest(self):
        story = self.armour_engine()
        result, _ = core.apply(story, {'character': {'fullArmour': True}}, self.engine)
        vests = {who: values.get('vest') for who, values in fake.unpack_save(result)[fake.PLAYER].items()}
        self.assertEqual(vests['lucia'], {'state': 'stored'})
        self.assertEqual(fake.world_read(result)['armour'], fake.ARMOUR_MAX)

    def test_full_armour_still_fails_when_the_vest_is_not_added(self):
        story = self.armour_engine()
        self.engine.savedit.apply = partial(fake.savedit_apply, world_apply=lambda data, edits: (
            fake.armour_apply(data, {'world': {**edits['world'], 'lucia': {}}})))
        self.assert_lab_error('missing_vest', lambda: core.apply(story, {'character': {'fullArmour': True}},
                                                                 self.engine))

    def test_engine_refusal_codes_are_localized(self):
        story = core.open_story(self.source, self.engine)
        self.assertEqual(errors.ENGINE_REFUSALS['cheats_layout'], 'cheats_unavailable')
        self.assertEqual(errors.ENGINE_REFUSALS['weight_withdrawn'], 'engine_bad_request')
        for code, message_id in errors.ENGINE_REFUSALS.items():
            with self.subTest(code=code):
                def refuse(data, edits):
                    raise fake.SaveError(code, detail='made-up detail')
                self.engine.savedit.apply = refuse
                error = self.assert_lab_error(message_id, lambda: core.apply(
                    story, {'character': {'health': 100}}, self.engine))
                self.assertEqual(error.values['detail'], 'made-up detail')
                self.assertIsInstance(error.__cause__, fake.SaveError)
                spanish, english = (i18n.translate(language, message_id, **error.values) for language in ('es', 'en'))
                self.assertTrue(spanish and english)
                self.assertNotEqual(spanish, english)

    def test_other_engine_failures_stay_engine_process(self):
        story = core.open_story(self.source, self.engine)
        for failure in (ValueError('out_of_range'), fake.SaveError('stale_item'), KeyError('weapons_lost')):
            with self.subTest(failure=failure):
                def refuse(data, edits):
                    raise failure
                self.engine.savedit.apply = refuse
                self.assert_lab_error('engine_process', lambda: core.apply(
                    story, {'character': {'health': 100}}, self.engine))


if __name__ == '__main__':
    unittest.main()
