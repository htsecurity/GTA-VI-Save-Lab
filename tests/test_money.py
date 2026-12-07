"""Money: bank, savings and cash, up to what the game lets you spend."""

import json
import sys
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
for directory in (TESTS.parent, TESTS):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

import fake_engine as fake  # noqa: E402
from savelab import core, i18n, money  # noqa: E402
from savelab.errors import LabError  # noqa: E402


class MoneyTest(fake.FakeEngineTest):
    def setUp(self):
        super().setUp()
        self.source.write_bytes(fake.money_fixture())
        self.story = core.open_story(self.source, self.engine)
        self.items = money.read_money(self.story.data, self.engine)['items']
        self.bank = next(item for item in self.items if item['kind'] == 'bank')
        self.savings = next(item for item in self.items if item['kind'] == 'savings')
        self.empty_inventory_save = fake.fixture()

    def value_of(self, data, item_id):
        return next(item['value'] for item in money.read_money(data, self.engine)['items'] if item['id'] == item_id)

    def assert_lab_error(self, message_id, call, **values):
        with self.assertRaises(LabError) as caught:
            call()
        self.assertEqual(caught.exception.message_id, message_id)
        for key, value in values.items():
            self.assertEqual(caught.exception.values[key], value)
        return caught.exception

    # The brief's tests

    def test_to_max_sets_each_item_to_its_spendable_max(self):
        data, _ = core.apply(self.story, {'money': [{'id': i['id'], 'to': 'max'} for i in self.items]}, self.engine)
        self.assertEqual([i['value'] for i in money.read_money(data, self.engine)['items']],
                         [i['max'] for i in self.items])

    def test_value_above_max_is_refused_without_stacks(self):
        with self.assertRaises(LabError) as caught:
            core.apply(self.story, {'money': [{'id': self.bank['id'], 'value': self.bank['max'] + 1}]}, self.engine)
        self.assertEqual(caught.exception.message_id, 'money_above_max')

    def test_stacks_switch_raises_the_ceiling_to_max_stacks(self):
        data, _ = core.apply(self.story, {'money': [{'id': self.bank['id'], 'to': 'max'}], 'moneyStacks': True},
                             self.engine)
        self.assertEqual(self.value_of(data, self.bank['id']), self.bank['maxStacks'])

    def test_save_without_stored_balances_reports_note(self):
        self.assertEqual(money.read_money(self.empty_inventory_save, self.engine)['note'], 'zero_not_stored')

    # read_money

    def test_read_money_lists_bank_savings_and_cash_with_owners_and_limits(self):
        self.assertEqual(money.read_money(self.story.data, self.engine), {'items': [
            {'id': '0:912:bank', 'kind': 'bank', 'owner': 'family', 'value': 1200, 'min': 1000, 'max': 223844,
             'maxStacks': 8723844, 'tier': 'gold', 'aboveLimit': False},
            {'id': '0:921:savings', 'kind': 'savings', 'owner': 'family', 'value': 500, 'min': 0, 'max': 2000000,
             'maxStacks': None, 'tier': None, 'aboveLimit': False},
            {'id': '0:970:cash', 'kind': 'cash', 'owner': 'lucia', 'value': 300, 'min': 0, 'max': 20000,
             'maxStacks': None, 'tier': None, 'aboveLimit': False},
            {'id': '1:288:cash', 'kind': 'cash', 'owner': 'jason', 'value': 150, 'min': 0, 'max': 20000,
             'maxStacks': None, 'tier': None, 'aboveLimit': False},
        ], 'note': None})

    def bank_fixture(self, **bank):
        """The money fixture with its bank row changed as given (made-up values)."""
        return self.money_story(bank=bank)

    def money_story(self, **changes):
        """The money fixture with the rows of each named kind changed as given (made-up values)."""
        items = [dict(item, **changes.get(item['kind'], {})) for item in fake.MONEY_ITEMS]
        self.source.write_bytes(fake.money_fixture(items))
        return core.open_story(self.source, self.engine)

    def test_empty_bank_row_is_not_listed(self):
        story = self.bank_fixture(value=0, empty=True, experimental=True)
        listed = money.read_money(story.data, self.engine)['items']
        self.assertNotIn('bank', [item['kind'] for item in listed])
        self.assertEqual(len(listed), len(self.items) - 1)
        self.assert_lab_error('unknown_money', lambda: core.apply(
            story, {'money': [{'id': self.bank['id'], 'to': 'max'}]}, self.engine), id=self.bank['id'])

    def test_bank_tier_is_reported(self):
        # A tier on a savings or cash row (made-up) is not the bank's BuckMe tier, so it reads back None.
        story = self.money_story(bank={'max': 500000, 'maxStacks': 9000000, 'tier': 'gold'},
                                 savings={'tier': 'silver'}, cash={'tier': 'black'})
        bank, *others = money.read_money(story.data, self.engine)['items']
        self.assertEqual((bank['kind'], bank['tier'], bank['max']), ('bank', 'gold', 500000))
        self.assertEqual([item['tier'] for item in others], [None, None, None])

    def test_bank_above_tier_limit_is_reported_unclamped(self):
        story = self.bank_fixture(value=600000, max=500000, maxStacks=9000000, tier='gold', extraRows=3)
        bank = money.read_money(story.data, self.engine)['items'][0]
        self.assertEqual((bank['value'], bank['max'], bank['aboveLimit']), (600000, 500000, True))
        others = money.read_money(story.data, self.engine)['items'][1:]
        self.assertEqual([item['aboveLimit'] for item in others], [False] * len(others))
        self.assert_lab_error('money_above_max', lambda: core.apply(
            story, {'money': [{'id': bank['id'], 'value': 500001}]}, self.engine), max=500000)
        data, _ = core.apply(story, {'money': [{'id': bank['id'], 'to': 'max'}]}, self.engine)
        after = money.read_money(data, self.engine)['items'][0]
        self.assertEqual((after['value'], after['aboveLimit']), (500000, False))

    def test_above_limit_is_a_boolean_on_every_kind(self):
        """aboveLimit is value > max on every balance, not only the bank's (made-up values above each max)."""
        for kind in money.KINDS:
            with self.subTest(kind=kind):
                limit = next(item['max'] for item in fake.MONEY_ITEMS if item['kind'] == kind)
                story = self.money_story(**{kind: {'value': limit + 1}})
                for item in money.read_money(story.data, self.engine)['items']:
                    self.assertIs(item['aboveLimit'], item['kind'] == kind, item['id'])

    def test_inspect_reports_money(self):
        report = core.inspect(self.story, self.engine)
        self.assertEqual(report['money'], money.read_money(self.story.data, self.engine))
        status, stdout, err = self.run_cli('inspect', self.source)
        self.assertEqual(status, 0, err)
        self.assertEqual(json.loads(stdout)['money'], report['money'])

    # apply

    def test_value_writes_exactly_that_amount_and_leaves_other_balances(self):
        data, log = core.apply(self.story, {'money': [{'id': self.savings['id'], 'value': 123456}]}, self.engine)
        after = {item['id']: item['value'] for item in money.read_money(data, self.engine)['items']}
        before = {item['id']: item['value'] for item in self.items}
        self.assertEqual(after, {**before, self.savings['id']: 123456})
        self.assertEqual(len(log), 1)
        self.assertEqual(self.story.data, fake.money_fixture())

    def test_value_up_to_max_is_accepted_and_lowering_is_allowed(self):
        plan = {'money': [{'id': self.bank['id'], 'value': self.bank['max']}, {'id': '0:970:cash', 'value': 0}]}
        data, _ = core.apply(self.story, plan, self.engine)
        self.assertEqual(self.value_of(data, self.bank['id']), self.bank['max'])
        self.assertEqual(self.value_of(data, '0:970:cash'), 0)

    def test_above_max_names_the_balance_and_its_limit(self):
        error = self.assert_lab_error('money_above_max', lambda: core.apply(
            self.story, {'money': [{'id': '1:288:cash', 'value': 20001}], 'moneyStacks': True}, self.engine),
            id='1:288:cash', max=20000)
        self.assertIn('20000', error.localized('en'))

    def test_stacks_switch_still_caps_at_max_stacks(self):
        self.assert_lab_error('money_above_max', lambda: core.apply(
            self.story, {'money': [{'id': self.bank['id'], 'value': self.bank['maxStacks'] + 1}], 'moneyStacks': True},
            self.engine), max=self.bank['maxStacks'])

    def test_stacks_are_asked_for_only_on_the_bank_and_only_with_the_switch(self):
        sent = []

        def record(data, edits):
            sent.append(edits)
            return fake.savedit_apply(data, edits)

        self.engine.savedit.apply = record
        everything = [{'id': item['id'], 'to': 'max'} for item in self.items]
        core.apply(self.story, {'money': everything}, self.engine)
        core.apply(self.story, {'money': everything, 'moneyStacks': True}, self.engine)
        self.assertEqual([[change.get('stacks', False) for change in edits['money']] for edits in sent],
                         [[False, False, False, False], [True, False, False, False]])
        self.assertEqual(sent[0]['money'][0], {'inv': 0, 'idx': 912, 'value': 1200, 'newValue': 223844,
                                               'label': 'Bank account'})

    def test_unknown_balance_is_refused(self):
        self.assert_lab_error('unknown_money', lambda: core.apply(
            self.story, {'money': [{'id': '1:310:other', 'to': 'max'}]}, self.engine), id='1:310:other')

    def test_moved_account_row_is_still_verified(self):
        items = [dict(item, movesTo=2000) if item['kind'] == 'bank' else item for item in fake.MONEY_ITEMS]
        self.source.write_bytes(fake.money_fixture(items))
        story = core.open_story(self.source, self.engine)
        data, _ = core.apply(story, {'money': [{'id': self.bank['id'], 'to': 'max'}]}, self.engine)
        bank = next(item for item in money.read_money(data, self.engine)['items'] if item['kind'] == 'bank')
        self.assertEqual((bank['id'], bank['value']), ('0:2000:bank', self.bank['max']))

    def test_engine_that_writes_a_different_amount_is_caught(self):
        def short(data, edits):
            return fake.savedit_apply(data, {**edits, 'money': [dict(c, newValue=c['newValue'] - 1)
                                                                 for c in edits['money']]})

        self.engine.savedit.apply = short
        self.assert_lab_error('money_verification', lambda: core.apply(
            self.story, {'money': [{'id': self.savings['id'], 'value': 9000}]}, self.engine), id=self.savings['id'])

    def test_engine_that_changes_another_balance_is_caught(self):
        def extra(data, edits):
            cash = {'inv': 1, 'idx': 288, 'value': 150, 'newValue': 1}
            return fake.savedit_apply(data, {**edits, 'money': [*edits['money'], cash]})

        self.engine.savedit.apply = extra
        self.assert_lab_error('money_verification', lambda: core.apply(
            self.story, {'money': [{'id': self.savings['id'], 'value': 9000}]}, self.engine), id='1:288:cash')

    def test_bank_below_its_minimum_is_refused_before_the_engine_runs(self):
        sent = []

        def record(data, edits):
            sent.append(edits)
            return fake.savedit_apply(data, edits)

        self.engine.savedit.apply = record
        error = self.assert_lab_error('money_below_min', lambda: core.apply(
            self.story, {'money': [{'id': self.bank['id'], 'value': self.bank['min'] - 1}]}, self.engine),
            id=self.bank['id'], min=1000)
        self.assertIn('1000', error.localized('en'))
        self.assertIn('1000', error.localized('es'))
        self.assert_lab_error('money_below_min', lambda: core.apply(
            self.story, {'money': [{'id': self.bank['id'], 'value': 0}]}, self.engine))
        self.assertEqual(sent, [])
        self.assertFalse(self.output.exists())

    def test_bank_lowered_to_exactly_its_minimum_verifies(self):
        data, _ = core.apply(self.story, {'money': [{'id': self.bank['id'], 'value': self.bank['min']}]}, self.engine)
        self.assertEqual(self.value_of(data, self.bank['id']), 1000)

    def test_engine_that_changes_a_balance_during_cheats_is_caught(self):
        def cheats_and_cash(data, choice):
            edited, log = fake.cheats_apply(data, choice)
            return fake.money_patch(edited, [{'inv': 1, 'idx': 288, 'value': 20000, 'newValue': 5}])[0], log

        self.engine.challenges.apply_cheats = cheats_and_cash
        self.assert_lab_error('money_verification', lambda: core.apply(
            self.story, {'money': [{'id': '1:288:cash', 'to': 'max'}], 'cheats': 'all'}, self.engine),
            id='1:288:cash')

    def test_engine_that_changes_a_character_during_money_is_caught(self):
        def money_and_profile(data, edits):
            edited, log = fake.savedit_apply(data, edits)
            if 'money' not in edits:
                return edited, log
            sections = fake.unpack_save(edited)
            sections[fake.PLAYER]['lucia']['profile'] = -99.0
            return fake.pack_save(sections), log

        self.engine.savedit.apply = money_and_profile
        self.assert_lab_error('profile_mismatch', lambda: core.apply(
            self.story, {'money': [{'id': '1:288:cash', 'to': 'max'}], 'character': {'profiles': {'lucia': 0}}},
            self.engine), who='lucia')

    def test_engine_that_drops_a_balance_is_caught(self):
        def dropping(data, edits):
            edited, log = fake.savedit_apply(data, edits)
            sections = fake.unpack_save(edited)
            sections[fake.MONEY]['items'] = [x for x in sections[fake.MONEY]['items'] if x['idx'] != 288]
            return fake.pack_save(sections), log

        self.engine.savedit.apply = dropping
        self.assert_lab_error('money_verification', lambda: core.apply(
            self.story, {'money': [{'id': self.savings['id'], 'value': 9000}]}, self.engine), id='1:288:cash')

    def test_engine_that_adds_a_balance_is_caught(self):
        def adding(data, edits):
            edited, log = fake.savedit_apply(data, edits)
            sections = fake.unpack_save(edited)
            sections[fake.MONEY]['items'].append({'inv': 1, 'idx': 999, 'kind': 'cash', 'value': 5, 'max': 20000})
            return fake.pack_save(sections), log

        self.engine.savedit.apply = adding
        self.assert_lab_error('money_verification', lambda: core.apply(
            self.story, {'money': [{'id': self.savings['id'], 'value': 9000}]}, self.engine), id='1:999:cash')

    def test_engine_that_changes_unlocks_during_money_is_caught(self):
        def unlocking(data, edits):
            edited, log = fake.savedit_apply(data, edits)
            sections = fake.unpack_save(edited)
            sections[fake.UNLOCKS][fake.STATES]['$data'][-1] = 0
            return fake.pack_save(sections), log

        self.engine.savedit.apply = unlocking
        self.assert_lab_error('money_changed_unlocks', lambda: core.apply(
            self.story, {'money': [{'id': self.savings['id'], 'value': 9000}]}, self.engine))

    def test_money_with_cheats_and_character_in_one_plan(self):
        plan = {'money': [{'id': '1:288:cash', 'to': 'max'}], 'cheats': ['00000007'],
                'character': {'profiles': {'lucia': 0}}}
        data, _ = core.apply(self.story, plan, self.engine)
        self.assertEqual(self.value_of(data, '1:288:cash'), 20000)
        self.assertEqual(fake.unpack_save(data)[fake.PLAYER]['lucia']['profile'], 0)
        self.assertEqual([row['id'] for row in fake.cheats_read(data)['cheats'] if row['unlocked']], ['00000007'])

    def test_money_result_writes_a_new_file_and_leaves_the_source(self):
        data, _ = core.apply(self.story, {'money': [{'id': '1:288:cash', 'to': 'max'}]}, self.engine)
        core.write_new_file(self.output, data)
        self.assertEqual(self.value_of(self.output.read_bytes(), '1:288:cash'), 20000)
        self.assertEqual(self.source.read_bytes(), fake.money_fixture())
        self.assert_lab_error('output_exists', lambda: core.write_new_file(self.output, data))

    # A save with no stored balances

    def test_save_without_balances_still_takes_other_edits(self):
        self.source.write_bytes(self.empty_inventory_save)
        story = core.open_story(self.source, self.engine)
        self.assertEqual(core.inspect(story, self.engine)['money'], {'items': [], 'note': 'zero_not_stored'})
        for plan in ({'cheats': 'all'}, {'cheats': 'all', 'money': [], 'moneyStacks': False}):
            with self.subTest(plan=plan):
                data, _ = core.apply(story, plan, self.engine)
                self.assertEqual(fake.cheats_read(data)['unlocked'], len(fake.CHEAT_IDS))
        self.assert_lab_error('unknown_money', lambda: core.apply(
            story, {'money': [{'id': self.bank['id'], 'to': 'max'}]}, self.engine))

    def test_saves_with_balances_have_no_note(self):
        self.assertIsNone(money.read_money(self.story.data, self.engine)['note'])

    # Plan validation

    def test_money_plan_shapes_are_checked(self):
        for plan, message_id in (
            ({'money': {'id': '0:912:bank'}}, 'money_list'),
            ({'money': ['0:912:bank']}, 'plan_object'),
            ({'money': [{'id': '0:912:bank'}]}, 'money_entry'),
            ({'money': [{'value': 5}]}, 'money_entry'),
            ({'money': [{'id': '', 'value': 5}]}, 'money_entry'),
            ({'money': [{'id': 7, 'value': 5}]}, 'money_entry'),
            ({'money': [{'id': '0:912:bank', 'value': 5, 'to': 'max'}]}, 'money_entry'),
            ({'money': [{'id': '0:912:bank', 'value': -1}]}, 'money_entry'),
            ({'money': [{'id': '0:912:bank', 'value': True}]}, 'money_entry'),
            ({'money': [{'id': '0:912:bank', 'value': 5.5}]}, 'money_entry'),
            ({'money': [{'id': '0:912:bank', 'to': 'min'}]}, 'money_entry'),
            ({'money': [{'id': '0:912:bank', 'value': 5, 'stacks': True}]}, 'plan_unknown_key'),
            ({'money': [{'id': '0:912:bank', 'value': 5}, {'id': '0:912:bank', 'to': 'max'}]}, 'duplicate_money'),
            ({'money': [{'id': '0:912:bank', 'to': 'max'}], 'moneyStacks': 'yes'}, 'boolean_option'),
        ):
            with self.subTest(plan=plan):
                self.assert_lab_error(message_id, lambda: core.validate_plan(plan, self.engine))

    def test_entry_errors_name_the_entry(self):
        self.assert_lab_error('money_entry', lambda: core.validate_plan(
            {'money': [{'id': '1:288:cash', 'to': 'max'}, {'id': '0:912:bank'}]}, self.engine), index=1)
        self.assert_lab_error('plan_unknown_key', lambda: core.validate_plan(
            {'money': [{'id': '1:288:cash', 'x': 1}]}, self.engine), key='money[0].x')

    def test_empty_money_or_stacks_alone_is_not_an_edit(self):
        for plan in ({'money': []}, {'moneyStacks': False}, {'moneyStacks': True}, {'money': [], 'moneyStacks': True}):
            with self.subTest(plan=plan):
                self.assert_lab_error('no_edits', lambda: core.validate_plan(plan, self.engine))

    def test_validate_plan_copies_money_entries(self):
        plan = {'money': [{'id': '1:288:cash', 'value': 5}], 'moneyStacks': False}
        valid = core.validate_plan(plan, self.engine)
        self.assertEqual(valid, plan)
        self.assertIsNot(valid['money'], plan['money'])
        self.assertIsNot(valid['money'][0], plan['money'][0])


class MoneyMessagesTest(unittest.TestCase):
    def test_money_messages_exist_in_both_languages(self):
        values = {'id': '0:912:bank', 'max': 223844, 'min': 1000, 'index': 0}
        for message_id in ('money_above_max', 'money_below_min', 'zero_not_stored', 'money_list', 'money_entry',
                           'duplicate_money', 'unknown_money', 'money_verification', 'money_changed_unlocks'):
            with self.subTest(message_id=message_id):
                spanish = i18n.translate('es', message_id, **values)
                english = i18n.translate('en', message_id, **values)
                self.assertTrue(spanish and english)
                self.assertNotEqual(spanish, english)


if __name__ == '__main__':
    unittest.main()
