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
            ({'character': {'profiles': {'jason': 1}}}, 'range_option', 'character.profiles.jason'),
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

    def test_version_is_1_0_0(self):
        import savelab
        self.assertEqual(savelab.__version__, '1.0.0')

    def test_plan_messages_exist_in_both_languages(self):
        for message_id in ('plan_unknown_key', 'plan_not_available', 'plan_object'):
            with self.subTest(message_id=message_id):
                spanish = i18n.translate('es', message_id, key='money')
                english = i18n.translate('en', message_id, key='money')
                self.assertIn('money', spanish)
                self.assertIn('money', english)
                self.assertNotEqual(spanish, english)


if __name__ == '__main__':
    unittest.main()
