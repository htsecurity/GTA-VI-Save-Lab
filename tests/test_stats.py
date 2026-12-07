"""Stats: the searchable list of every stat row and the advanced stat edits, verified by reading them back."""

import math
import sys
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
for directory in (TESTS.parent, TESTS):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

import fake_engine as fake  # noqa: E402
from savelab import core, i18n, stats  # noqa: E402
from savelab.errors import LabError  # noqa: E402


ENGINE = fake.make_engine()
MESSAGE_VALUES = {'key': 'K', 'index': 0, 'limit': stats.MAX_LIMIT, 'type': 'int', 'low': 0, 'high': 9}


def values(data):
    return {f'{group}:{row}': value for group, columns in fake.unpack_save(data)[fake.STATS].items()
            if group in fake.GROUP_TYPES for row, value in enumerate(columns[fake.K_VAL])}


class StatsTest(fake.FakeEngineTest):
    def setUp(self):
        super().setUp()
        self.source.write_bytes(fake.stats_fixture())
        self.story = core.open_story(self.source, self.engine)
        self.data = self.story.data
        self.int_key = f'{fake.INT_GROUP}:3'
        self.float_key = f'{fake.FLOAT_GROUP}:0'
        self.bool_key = f'{fake.BOOL_GROUP}:0'
        self.lucia_workouts, self.total_workouts = f'{fake.INT_GROUP}:1', f'{fake.INT_GROUP}:0'

    def assert_lab_error(self, message_id, call, **values_wanted):
        with self.assertRaises(LabError) as caught:
            call()
        self.assertEqual(caught.exception.message_id, message_id)
        for key, value in values_wanted.items():
            self.assertEqual(caught.exception.values[key], value)
        return caught.exception

    def plan(self, *entries):
        return {'advanced': True, 'stats': [{'key': key, 'value': value} for key, value in entries]}

    # The brief's tests

    def test_protection_uses_bases_by_name(self):
        """Like savedit._apply_stats, the money rows are the ones this save's base table names (money_bases), not the
        default indexes: here the save names 'kills' as its money base, so its money-group row is protected and the
        default one ('checking') is not."""
        rows = (*fake.STAT_ROWS, (fake.MONEY_GROUP, 'kills', '', 1, 5))
        story = core.open_story(self.write(fake.stats_fixture(rows)), self.engine)
        kills = list(fake.BASE_HASHES).index('kills')
        self.assertNotIn(kills, fake.PROTECTED_BASES)
        asked = []

        def by_name(names=None):
            asked.append(names)
            return (kills,)
        self.engine.savedit.money_bases = by_name
        checking, by_name_row = f'{fake.MONEY_GROUP}:0', f'{fake.MONEY_GROUP}:1'
        listed = {row['key'] for row in stats.list_stats(story.data, self.engine, '', 0, stats.MAX_LIMIT)['rows']}
        self.assertIn(checking, listed)
        self.assertNotIn(by_name_row, listed)
        self.assertEqual(stats.read_summary(story.data, self.engine)['total'], len(listed))
        self.assert_lab_error('stat_protected', lambda: core.apply(
            story, self.plan((by_name_row, 9)), self.engine), key=by_name_row)
        self.assertTrue(asked)
        self.assertTrue(all(names == list(fake.BASE_HASHES.values()) for names in asked))

    def write(self, data):
        path = self.path / 'by-name.jsav'
        path.write_bytes(data)
        return path

    def test_search_matches_label_case_insensitively(self):
        rows = stats.list_stats(self.data, ENGINE, 'WORKOUT')['rows']
        self.assertTrue(rows)
        self.assertTrue(all('workout' in r['label'].lower() for r in rows))

    def test_stat_edits_need_the_advanced_switch(self):
        with self.assertRaises(LabError) as caught:
            core.validate_plan({'stats': [{'key': self.int_key, 'value': 5}]}, ENGINE)
        self.assertEqual(caught.exception.message_id, 'advanced_required')

    def test_type_mismatch_is_refused(self):
        with self.assertRaises(LabError):
            core.validate_plan({'advanced': True, 'stats': [{'key': self.int_key, 'value': True}]}, ENGINE)

    # Listing

    def test_lists_every_row_but_the_money_rows_with_labels_owners_and_types(self):
        listing = stats.list_stats(self.data, ENGINE)
        rows = {row['key']: row for row in listing['rows']}
        self.assertEqual(listing['total'], len(fake.STAT_ROWS) - 1)
        self.assertNotIn(f'{fake.MONEY_GROUP}:0', rows)
        self.assertEqual(rows[self.total_workouts],
                         {'key': self.total_workouts, 'label': 'Workouts completed', 'owner': 'story', 'type': 'int',
                          'value': 10})
        self.assertEqual(rows[self.lucia_workouts]['label'], 'Workouts completed (Lucia)')
        self.assertEqual(rows[self.lucia_workouts]['owner'], 'lucia')
        self.assertEqual(rows[f'{fake.INT_GROUP}:2']['owner'], 'jason')
        self.assertEqual(rows[self.int_key]['label'], 'kills.pistol')
        self.assertEqual(rows[f'{fake.INT_GROUP}:4']['label'], '#5')
        self.assertEqual(rows[f'{fake.INT_GROUP}:4']['owner'], fake.MISSION)
        self.assertEqual(rows[self.float_key]['type'], 'float')
        self.assertEqual(rows[self.float_key]['value'], 32.670002)
        self.assertIs(rows[self.bool_key]['value'], False)
        self.assertEqual(rows[self.bool_key]['type'], 'bool')

    def test_game_labelled_rows_come_first(self):
        labels = [row['label'] for row in stats.list_stats(self.data, ENGINE)['rows']]
        self.assertEqual(labels[:3], ['Workouts completed', 'Workouts completed (Jason)', 'Workouts completed (Lucia)'])

    def test_search_matches_the_key_and_total_counts_every_match(self):
        listing = stats.list_stats(self.data, ENGINE, fake.FLOAT_GROUP.upper())
        self.assertEqual([row['key'] for row in listing['rows']], [self.float_key])
        self.assertEqual(listing['total'], 1)
        self.assertEqual(stats.list_stats(self.data, ENGINE, 'nothing like this'), {'total': 0, 'rows': []})

    def test_pages_with_offset_and_limit(self):
        every = stats.list_stats(self.data, ENGINE)['rows']
        page = stats.list_stats(self.data, ENGINE, '', offset=2, limit=3)
        self.assertEqual(page['rows'], every[2:5])
        self.assertEqual(page['total'], len(every))

    def test_bad_page_arguments_are_refused(self):
        for query, offset, limit in ((1, 0, 10), ('', -1, 10), ('', 0, 0), ('', 0, stats.MAX_LIMIT + 1),
                                     ('', True, 10), ('', 0, 2.5)):
            with self.subTest(query=query, offset=offset, limit=limit):
                self.assert_lab_error('stats_page', lambda: stats.list_stats(self.data, ENGINE, query, offset, limit))

    def test_a_save_without_stat_rows_lists_none(self):
        self.assertEqual(stats.list_stats(fake.fixture(), ENGINE), {'total': 0, 'rows': []})

    # Inspect

    def test_inspect_reports_the_number_of_stats(self):
        self.assertEqual(core.inspect(self.story, self.engine)['stats'], {'total': len(fake.STAT_ROWS) - 1})

    def test_a_failing_stats_reader_only_makes_stats_unavailable(self):
        def broken(_):
            raise ValueError('layout_changed')

        self.engine.savedit.stat_rows = broken
        report = core.inspect(self.story, self.engine)
        self.assertEqual(report['stats'], {'available': False, 'reason': core.SECTION_UNAVAILABLE,
                                           'detail': 'engine_process: ValueError: layout_changed'})
        self.assertEqual(report['cheats']['known'], core.CHEAT_COUNT)
        self.assertNotIn('available', report['completion'])

    # Validation

    def test_advanced_must_be_true_and_a_boolean(self):
        entry = {'key': self.int_key, 'value': 5}
        self.assert_lab_error('advanced_required', lambda: core.validate_plan({'advanced': False, 'stats': [entry]},
                                                                              ENGINE))
        self.assert_lab_error('boolean_option', lambda: core.validate_plan({'advanced': 1, 'stats': [entry]}, ENGINE),
                              name='advanced')

    def test_the_switch_or_an_empty_list_alone_is_no_edit(self):
        for plan in ({'advanced': True}, {'advanced': True, 'stats': []}):
            with self.subTest(plan=plan):
                self.assert_lab_error('no_edits', lambda: core.validate_plan(plan, ENGINE))

    def test_validate_returns_a_new_copy(self):
        plan = self.plan((self.int_key, 5))
        valid = core.validate_plan(plan, ENGINE)
        self.assertEqual(valid, plan)
        self.assertIsNot(valid['stats'], plan['stats'])
        self.assertIsNot(valid['stats'][0], plan['stats'][0])

    def test_values_must_match_the_row_type(self):
        for key, value in ((self.int_key, 2.5), (self.int_key, '5'), (self.int_key, None), (self.bool_key, 1),
                           (self.bool_key, 'true'), (self.float_key, True), (self.float_key, '1.5')):
            with self.subTest(key=key, value=value):
                self.assert_lab_error('stat_type', lambda: core.validate_plan(self.plan((key, value)), ENGINE),
                                      key=key)

    def test_float_rows_take_whole_numbers_and_bool_rows_take_booleans(self):
        plan = core.validate_plan(self.plan((self.float_key, 40), (self.bool_key, True)), ENGINE)
        self.assertEqual([entry['value'] for entry in plan['stats']], [40, True])

    def test_numbers_must_be_finite_and_in_the_type_range(self):
        for key, value in ((self.float_key, math.inf), (self.float_key, math.nan), (self.float_key, -1.0),
                           (self.int_key, -1), (self.int_key, 2**31), ('$0x456ae73c:0', 128)):
            with self.subTest(key=key, value=value):
                self.assert_lab_error('stat_range', lambda: core.validate_plan(self.plan((key, value)), ENGINE),
                                      key=key)

    def test_whole_numbers_too_big_for_a_float_are_out_of_range(self):
        for key in (self.int_key, self.float_key):
            with self.subTest(key=key):
                self.assert_lab_error('stat_range', lambda: core.validate_plan(self.plan((key, 10**400)), ENGINE),
                                      key=key)

    def test_range_message_shows_whole_number_limits_as_written(self):
        for key, value, high in ((self.int_key, 2**31, 2**31 - 1), (f'{fake.MONEY_GROUP}:0', 2**63, 2**63 - 1)):
            with self.subTest(key=key):
                error = self.assert_lab_error('stat_range',
                                              lambda: core.validate_plan(self.plan((key, value)), ENGINE),
                                              low=0, high=high)
                self.assertIs(type(error.values['high']), int)
                for language in ('en', 'es'):
                    message = error.localized(language)
                    self.assertIn(' 0 ', message)
                    self.assertIn(str(high), message)
                    self.assertNotIn('e+', message)

    def test_malformed_entries_are_refused(self):
        for stats_value, message_id in (
            ({}, 'stats_list'),
            ([[self.int_key, 5]], 'plan_object'),
            ([{'key': self.int_key}], 'stat_entry'),
            ([{'key': self.int_key, 'value': 5, 'to': 'max'}], 'plan_unknown_key'),
            ([{'key': 5, 'value': 5}], 'stat_entry'),
            ([{'key': '$0x085ee24c', 'value': 5}], 'unknown_stat'),
            ([{'key': '$0x085ee24c:-1', 'value': 5}], 'unknown_stat'),
            ([{'key': '$0x085ee24c:01', 'value': 5}], 'unknown_stat'),
            ([{'key': '$0x12345678:0', 'value': 5}], 'unknown_stat'),
            ([{'key': self.int_key, 'value': 5}, {'key': self.int_key, 'value': 6}], 'duplicate_stat'),
        ):
            with self.subTest(stats=stats_value):
                plan = {'advanced': True, 'stats': stats_value}
                self.assert_lab_error(message_id, lambda: core.validate_plan(plan, ENGINE))

    def test_rows_missing_from_the_save_and_money_rows_are_refused_before_the_engine_runs(self):
        for key, message_id in ((f'{fake.INT_GROUP}:99', 'unknown_stat'), ('$0x456ae73c:0', 'unknown_stat'),
                                (f'{fake.MONEY_GROUP}:0', 'stat_protected')):
            with self.subTest(key=key):
                self.assert_lab_error(message_id, lambda: core.apply(self.story, self.plan((key, 5)), self.engine),
                                      key=key)

    # Applying

    def test_int_float_and_bool_edits_are_written_and_read_back(self):
        result, log = core.apply(self.story, self.plan((self.int_key, 70), (self.float_key, 1.25),
                                                       (self.bool_key, True)), self.engine)
        after = values(result)
        self.assertEqual((after[self.int_key], after[self.float_key], after[self.bool_key]), (70, 1.25, True))
        self.assertEqual(len(log), 3)
        listed = {row['key']: row['value'] for row in stats.list_stats(result, ENGINE)['rows']}
        self.assertEqual(listed[self.int_key], 70)
        self.assertEqual(self.source.read_bytes(), self.data)

    def test_the_engine_keeps_the_story_total_in_step(self):
        result, log = core.apply(self.story, self.plan((self.lucia_workouts, 9)), self.engine)
        self.assertEqual(values(result)[self.total_workouts], 15)
        self.assertIn('stat_total', [entry['what'] for entry in log])

    def test_a_total_resent_with_its_current_value_follows_the_engine(self):
        # The engine skips a row sent with its current value, so it still moves the total for Lucia's new value.
        plan = self.plan((self.total_workouts, 10), (self.lucia_workouts, 9))
        result, log = core.apply(self.story, plan, self.engine)
        self.assertEqual((values(result)[self.lucia_workouts], values(result)[self.total_workouts]), (9, 15))
        self.assertIn('stat_total', [entry['what'] for entry in log])

    def test_rows_resent_unchanged_are_not_edits(self):
        result, log = core.apply(self.story, self.plan((self.int_key, 7), (self.float_key, 32.670002)), self.engine)
        self.assertEqual(result, self.data)
        self.assertEqual(log, [])

    def test_inspect_counts_rows_without_labelling_them(self):
        def unlabelled(_):
            raise AssertionError('read_summary must not label rows')

        self.engine.savedit.table_names = unlabelled
        self.assertEqual(stats.read_summary(self.data, self.engine), {'total': len(fake.STAT_ROWS) - 1})

    def test_other_rows_and_the_rest_of_the_save_are_unchanged(self):
        result, _ = core.apply(self.story, self.plan((self.int_key, 70)), self.engine)
        before, after = fake.unpack_save(self.data), fake.unpack_save(result)
        before[fake.STATS][fake.INT_GROUP][fake.K_VAL][3] = 70
        self.assertEqual(after, before)

    def test_stats_go_after_money_and_cheats_and_keep_them(self):
        self.source.write_bytes(fake.pack_save({**fake.unpack_save(fake.stats_fixture()),
                                                fake.MONEY: {'items': [dict(i) for i in fake.MONEY_ITEMS]}}))
        story = core.open_story(self.source, self.engine)
        plan = {**self.plan((self.int_key, 70)), 'cheats': 'all', 'money': [{'id': '0:970:cash', 'to': 'max'}]}
        result, _ = core.apply(story, plan, self.engine)
        self.assertEqual(values(result)[self.int_key], 70)
        self.assertEqual(core.read_cheats(result, self.engine)['unlocked'], core.CHEAT_COUNT)
        cash = next(i for i in core.money.read_money(result, self.engine)['items'] if i['id'] == '0:970:cash')
        self.assertEqual(cash['value'], cash['max'])

    def test_an_edit_the_engine_did_not_write_is_refused(self):
        real = self.engine.savedit.apply

        def ignores_stats(data, edits):
            return real(data, {key: value for key, value in edits.items() if key != 'stats'}) if any(
                key != 'stats' for key in edits) else (data, [])

        self.engine.savedit.apply = ignores_stats
        self.assert_lab_error('stats_verification', lambda: core.apply(self.story, self.plan((self.int_key, 70)),
                                                                       self.engine), key=self.int_key)

    def test_an_unlogged_change_to_another_row_is_refused(self):
        real = self.engine.savedit.apply

        def also_changes_kills_total(data, edits):
            result, log = real(data, edits)
            sections = fake.unpack_save(result)
            sections[fake.STATS][fake.INT_GROUP][fake.K_VAL][4] += 1
            return fake.pack_save(sections), log

        self.engine.savedit.apply = also_changes_kills_total
        self.assert_lab_error('stats_verification', lambda: core.apply(self.story, self.plan((self.int_key, 70)),
                                                                       self.engine), key=f'{fake.INT_GROUP}:4')

    def test_a_logged_total_must_read_back_as_logged(self):
        real = self.engine.savedit.apply

        def wrong_total(data, edits):
            result, log = real(data, edits)
            sections = fake.unpack_save(result)
            sections[fake.STATS][fake.INT_GROUP][fake.K_VAL][0] += 1
            return fake.pack_save(sections), log

        self.engine.savedit.apply = wrong_total
        self.assert_lab_error('stats_verification',
                              lambda: core.apply(self.story, self.plan((self.lucia_workouts, 9)), self.engine),
                              key=self.total_workouts)

    def test_a_row_that_appears_after_the_edit_is_refused(self):
        real = self.engine.savedit.apply
        added = f'{fake.INT_GROUP}:{len(fake.unpack_save(self.data)[fake.STATS][fake.INT_GROUP][fake.K_VAL])}'

        def adds_a_row(data, edits):
            result, log = real(data, edits)
            sections = fake.unpack_save(result)
            for column, item in ((fake.K_BASE, 0), (fake.K_QUAL, 0), (fake.K_OWNER, 1), (fake.K_VAL, 1)):
                sections[fake.STATS][fake.INT_GROUP][column].append(item)
            return fake.pack_save(sections), log

        self.engine.savedit.apply = adds_a_row
        self.assert_lab_error('stats_verification', lambda: core.apply(self.story, self.plan((self.int_key, 70)),
                                                                       self.engine), key=added)

    def test_a_row_whose_name_or_owner_moves_is_refused(self):
        real = self.engine.savedit.apply
        untouched = f'{fake.INT_GROUP}:4'
        for column, item in ((fake.K_BASE, 0), (fake.K_QUAL, 1), (fake.K_OWNER, 2)):
            with self.subTest(column=column):
                def moves_a_column(data, edits, column=column, item=item):
                    result, log = real(data, edits)
                    sections = fake.unpack_save(result)
                    sections[fake.STATS][fake.INT_GROUP][column][4] = item
                    return fake.pack_save(sections), log

                self.engine.savedit.apply = moves_a_column
                self.assert_lab_error('stats_verification',
                                      lambda: core.apply(self.story, self.plan((self.int_key, 70)), self.engine),
                                      key=untouched)

    def test_a_stats_edit_that_changes_a_balance_is_refused(self):
        self.source.write_bytes(fake.pack_save({**fake.unpack_save(fake.stats_fixture()),
                                                fake.MONEY: {'items': [dict(i) for i in fake.MONEY_ITEMS]}}))
        story = core.open_story(self.source, self.engine)
        real = self.engine.savedit.apply

        def also_spends_cash(data, edits):
            result, log = real(data, edits)
            if not edits.get('stats'):
                return result, log
            sections = fake.unpack_save(result)
            cash = next(i for i in sections[fake.MONEY]['items'] if (i['inv'], i['idx']) == (0, 970))
            cash['value'] -= 1
            return fake.pack_save(sections), log

        self.engine.savedit.apply = also_spends_cash
        plan = {**self.plan((self.int_key, 70)), 'money': [{'id': '0:970:cash', 'to': 'max'}]}
        self.assert_lab_error('money_verification', lambda: core.apply(story, plan, self.engine), id='0:970:cash')

    def test_a_stats_edit_that_changes_health_is_refused(self):
        real = self.engine.savedit.apply

        def also_hurts(data, edits):
            result, log = real(data, edits)
            if not edits.get('stats'):
                return result, log
            sections = fake.unpack_save(result)
            sections[fake.STATS]['health'] = 12
            return fake.pack_save(sections), log

        self.engine.savedit.apply = also_hurts
        plan = {**self.plan((self.int_key, 70)), 'character': {'health': 100}}
        self.assert_lab_error('health_mismatch', lambda: core.apply(self.story, plan, self.engine))

    def test_a_stats_edit_that_changes_unlocks_is_refused(self):
        real = self.engine.savedit.apply

        def unlocks_a_cheat(data, edits):
            result, log = real(data, edits)
            return self.engine.challenges.apply_cheats(result, {'cheats': ['00000001'], 'story_flag': False})[0], log

        self.engine.savedit.apply = unlocks_a_cheat
        self.assert_lab_error('stats_changed_unlocks',
                              lambda: core.apply(self.story, self.plan((self.int_key, 70)), self.engine))

    def test_stats_messages_exist_in_both_languages(self):
        for message_id in ('advanced_required', 'stats_list', 'stat_entry', 'unknown_stat', 'stat_type', 'stat_range',
                           'duplicate_stat', 'stat_protected', 'stats_verification', 'stats_changed_unlocks',
                           'stats_page'):
            with self.subTest(message_id=message_id):
                spanish = i18n.translate('es', message_id, **MESSAGE_VALUES)
                english = i18n.translate('en', message_id, **MESSAGE_VALUES)
                self.assertNotEqual(spanish, english)


if __name__ == '__main__':
    unittest.main()
