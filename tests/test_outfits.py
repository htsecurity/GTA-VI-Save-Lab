"""Saved outfits: the tested, non-story outfits each character can be given, the room for them, and the slots a plan
may empty. Made-up outfits and slots only (fake_engine)."""

import sys
import unittest
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
for directory in (TESTS.parent, TESTS):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

import fake_engine as fake  # noqa: E402
from savelab import core, i18n, outfits  # noqa: E402
from savelab.errors import LabError  # noqa: E402
from savelab.service import Service  # noqa: E402


LUCIA_LISTED = ('563e915a', '6d89bedc', '880274e1', '9c0b9d3b', 'b8a05664', 'ca6379ea', 'e251a9c6', 'fd375f91',
                'fefd631d')
LUCIA_REMOVABLE = {'563e915a', '6d89bedc', 'ca6379ea', 'fd375f91', 'fefd631d'}
TRULY_EMPTY = ('880274e1', 'e251a9c6')    # Lucía's slots 3 and 9
LEFTOVER = '9c0b9d3b'                     # Lucía's slot 4
WORN = 'b8a05664'                         # Lucía's slot 7
UNKNOWN = '9dc7a0b3'                      # Lucía's slot 5


class OutfitsTest(fake.FakeEngineTest):
    def setUp(self):
        super().setUp()
        self.story = self.story_of(fake.outfits_fixture())

    def story_of(self, data):
        self.source.write_bytes(data)
        return core.open_story(self.source, self.engine)

    def section(self, story=None):
        return outfits.read_outfits((story or self.story).data, self.engine)

    def character(self, who, story=None):
        return next(c for c in self.section(story)['characters'] if c['key'] == who)

    def assert_lab_error(self, message_id, call, **values):
        with self.assertRaises(LabError) as caught:
            call()
        self.assertEqual(caught.exception.message_id, message_id)
        for key, value in values.items():
            self.assertEqual(caught.exception.values[key], value)
        return caught.exception

    def apply(self, plan, story=None):
        return core.apply(story or self.story, plan, self.engine)

    def slots_of(self, data, who):
        return {s['slot']: s for s in outfits.read_outfits(data, self.engine)['characters'][
            ('lucia', 'jason').index(who)]['slots']}

    def outfit_of(self, data, who, outfit_id):
        character = outfits.read_outfits(data, self.engine)['characters'][('lucia', 'jason').index(who)]
        return next(o for o in character['outfits'] if o['id'] == outfit_id)

    # The brief's tests

    def test_read_lists_only_tested_non_story_outfits(self):
        lucia, jason = self.section()['characters']
        self.assertEqual((lucia['key'], lucia['name'], lucia['problem']), ('lucia', 'Lucia', None))
        self.assertEqual(lucia['outfits'], [
            {'id': 'l-a', 'name': 'Night Shift', 'variant': None, 'state': 'has', 'slot': '563e915a'},
            {'id': 'l-b', 'name': 'Dock Worker', 'variant': 'hood_up', 'state': 'add', 'slot': None},
            {'id': 'l-c', 'name': 'Dock Worker', 'variant': 'hood_down', 'state': 'add', 'slot': None},
            {'id': 'l-d', 'name': 'Beach Day', 'variant': None, 'state': 'add', 'slot': None},
            {'id': 'l-e', 'name': 'Road Trip', 'variant': None, 'state': 'add', 'slot': None},
        ])
        self.assertEqual([(o['id'], o['state']) for o in jason['outfits']],
                         [('j-a', 'has'), ('j-b', 'no_room'), ('j-c', 'no_room')])

    def test_room_counts_free_and_leftovers_apart(self):
        lucia, jason = self.section()['characters']
        self.assertEqual(lucia['room'], {'free': 2, 'empty': 3, 'leftovers': 1, 'inUse': 8, 'over': False,
                                         'limit': 10})
        self.assertEqual(jason['room'], {'free': 0, 'empty': 0, 'leftovers': 0, 'inUse': 10, 'over': False,
                                         'limit': 10})

    def test_hidden_worn_and_unknown_slots_are_never_removable(self):
        lucia = self.character('lucia')
        self.assertEqual([s['slot'] for s in lucia['slots']], list(LUCIA_LISTED))
        self.assertEqual({s['slot'] for s in lucia['slots'] if s['removable']}, LUCIA_REMOVABLE)
        by_slot = {s['slot']: s for s in lucia['slots']}
        self.assertEqual(by_slot['563e915a'], {'slot': '563e915a', 'number': 1, 'outfit': 'l-a', 'name': 'Night Shift',
                                               'empty': False, 'worn': False, 'leftover': False, 'removable': True})
        self.assertEqual((by_slot[WORN]['worn'], by_slot[WORN]['removable']), (True, False))
        self.assertEqual((by_slot[LEFTOVER]['leftover'], by_slot[LEFTOVER]['removable']), (True, False))
        for slot in (fake.HIDDEN_SLOT, UNKNOWN, WORN, LEFTOVER, TRULY_EMPTY[0]):
            with self.subTest(slot=slot):
                self.assert_lab_error('outfit_slot_not_removable',
                                      lambda: self.apply({'outfits': {'lucia': {'clear': [slot]}}}), slot=slot)

    def test_add_goes_to_truly_empty_slots_first_then_leftovers(self):
        section = self.section()
        self.assertEqual(outfits.check_plan(section, {'lucia': {'add': ['l-c', 'l-b']}}), {
            'lucia': {'add': ['l-b', 'l-c'], 'clear': [], 'place': {'l-b': TRULY_EMPTY[0], 'l-c': TRULY_EMPTY[1]}}})
        plan = {'lucia': {'add': ['l-b', 'l-c', 'l-d'], 'clear': ['fd375f91']}}
        self.assertEqual(outfits.check_plan(section, plan), {'lucia': {
            'add': ['l-b', 'l-c', 'l-d'], 'clear': ['fd375f91'],
            'place': {'l-b': TRULY_EMPTY[0], 'l-c': TRULY_EMPTY[1], 'l-d': LEFTOVER}}})
        data, _ = self.apply({'outfits': plan})
        for outfit_id, slot in (('l-b', TRULY_EMPTY[0]), ('l-c', TRULY_EMPTY[1]), ('l-d', LEFTOVER)):
            self.assertEqual(self.outfit_of(data, 'lucia', outfit_id)['slot'], slot)
        self.assertEqual(self.slots_of(data, 'lucia')['fd375f91']['empty'], True)

    def test_add_into_cleared_slot_is_a_replace(self):
        section = self.section()
        self.assertEqual(outfits.check_plan(section, {'jason': {'add': ['j-b'], 'clear': ['ca6379ea']}}), {
            'jason': {'add': ['j-b'], 'clear': ['ca6379ea'], 'place': {'j-b': 'ca6379ea'}}})
        # Cleared slots fill in the save's order, after the empty slots and the leftover.
        choice = outfits.check_plan(section, {'lucia': {'add': ['l-b', 'l-c', 'l-d', 'l-e'],
                                                        'clear': ['fd375f91', 'ca6379ea']}})
        self.assertEqual(choice['lucia']['clear'], ['ca6379ea', 'fd375f91'])
        self.assertEqual(choice['lucia']['place']['l-e'], 'ca6379ea')
        data, _ = self.apply({'outfits': {'jason': {'add': ['j-b'], 'clear': ['ca6379ea']}}})
        self.assertEqual(self.outfit_of(data, 'jason', 'j-b'), {
            'id': 'j-b', 'name': 'Work Boots', 'variant': None, 'state': 'has', 'slot': 'ca6379ea'})

    def test_too_many_adds_is_refused(self):
        for plan, room in (({'lucia': {'add': ['l-b', 'l-c', 'l-d']}}, 2),
                           ({'lucia': {'add': ['l-b', 'l-c', 'l-d', 'l-e'], 'clear': ['fd375f91']}}, 3),
                           ({'jason': {'add': ['j-b']}}, 0),
                           ({'jason': {'add': ['j-b', 'j-c'], 'clear': ['ca6379ea']}}, 1)):
            with self.subTest(plan=plan), mock.patch.object(self.engine.savedit, 'apply',
                                                            wraps=self.engine.savedit.apply) as engine_apply:
                self.assert_lab_error('outfit_no_room', lambda: self.apply(
                    {'character': {'health': 50}, 'outfits': plan}), room=room)
                engine_apply.assert_not_called()

    def test_items_problem_makes_character_unavailable(self):
        lucia = fake.outfit_character(fake.LUCIA_SLOTS, worn=WORN, items_problem='items_layout')
        story = self.story_of(fake.outfits_fixture(lucia=lucia))
        self.assertEqual(self.character('lucia', story), {'key': 'lucia', 'name': 'Lucia', 'problem': 'items',
                                                          'room': None, 'outfits': [], 'slots': []})
        self.assert_lab_error('unknown_outfit', lambda: self.apply({'outfits': {'lucia': {'add': ['l-b']}}}, story))
        self.assert_lab_error('outfit_slot_not_removable', lambda: self.apply(
            {'outfits': {'lucia': {'clear': ['563e915a']}}}, story))
        data, _ = self.apply({'outfits': {'jason': {'add': ['j-b'], 'clear': ['ca6379ea']}}}, story)
        self.assertEqual(self.outfit_of(data, 'jason', 'j-b')['state'], 'has')

    def test_unknown_id_or_slot_is_refused(self):
        for outfit_id in ('l-u', 'l-s', 'j-b', 'nope'):     # untested, story, Jason's, not an outfit
            with self.subTest(outfit_id=outfit_id):
                self.assert_lab_error('unknown_outfit', lambda: self.apply(
                    {'outfits': {'lucia': {'add': [outfit_id]}}}), id=outfit_id)
        for slot in ('ffffffff', 'not a slot'):
            with self.subTest(slot=slot):
                self.assert_lab_error('outfit_slot_not_removable', lambda: self.apply(
                    {'outfits': {'lucia': {'clear': [slot]}}}))
        # A slot key as the engine takes it: '0x' optional, any case.
        self.assertEqual(outfits.check_plan(self.section(), {'lucia': {'clear': ['0xFD375F91']}}),
                         {'lucia': {'add': [], 'clear': ['fd375f91'], 'place': {}}})

    def test_outfit_already_held_is_refused(self):
        self.assert_lab_error('outfit_already_saved', lambda: self.apply({'outfits': {'lucia': {'add': ['l-a']}}}),
                              id='l-a')
        self.assert_lab_error('outfit_already_saved', lambda: self.apply(
            {'outfits': {'jason': {'add': ['j-a'], 'clear': ['ca6379ea']}}}), id='j-a')

    def test_risk_is_tested_only_for_adds_into_empty_slots(self):
        section = self.section()
        for plan, expected in (
                ({'lucia': {'add': ['l-b', 'l-c']}}, 'tested'),
                ({'lucia': {'add': ['l-b']}}, 'tested'),
                ({'lucia': {'clear': ['fd375f91']}}, 'experimental'),
                ({'lucia': {'add': ['l-b'], 'clear': ['fd375f91']}}, 'experimental'),
                ({'lucia': {'add': ['l-b', 'l-c', 'l-d'], 'clear': ['fd375f91']}}, 'experimental'),
                ({'jason': {'add': ['j-b'], 'clear': ['ca6379ea']}}, 'experimental'),
                ({'lucia': {'add': ['l-b']}, 'jason': {'add': ['j-b'], 'clear': ['ca6379ea']}}, 'experimental')):
            with self.subTest(plan=plan):
                self.assertEqual(outfits.risk(outfits.check_plan(section, plan), section), expected)

    def test_outfit_skipped_by_engine_fails_verification(self):
        real_apply = self.engine.savedit.apply

        def skipping(data, edits):
            """Like the engine with an add it can't fit: the last add is dropped without an error."""
            lucia = edits['outfits']['lucia']
            dropped = lucia['add'][-1]
            kept = {**lucia, 'add': lucia['add'][:-1],
                    'place': {i: slot for i, slot in lucia['place'].items() if i != dropped}}
            return real_apply(data, {**edits, 'outfits': {**edits['outfits'], 'lucia': kept}})

        def clearing_another(data, edits):
            """An engine that also empties a slot the plan didn't name."""
            lucia = edits['outfits']['lucia']
            return real_apply(data, {**edits, 'outfits': {'lucia': {**lucia, 'clear': ['6d89bedc']}}})

        for engine_apply in (skipping, clearing_another):
            with self.subTest(engine_apply=engine_apply.__name__), \
                    mock.patch.object(self.engine.savedit, 'apply', engine_apply):
                self.assert_lab_error('outfits_verification', lambda: self.apply(
                    {'outfits': {'lucia': {'add': ['l-b', 'l-c']}}}))

    def test_outfit_add_that_changes_unlocks_is_refused(self):
        """Engine v1.54.0 raises owned garments listed at 0 in the unlock lists to 15 after an add (items.apply,
        weaponunlocks.after_edit), not only the outfit's own. Save Lab keeps every step's rule: the unlock lists must
        read back as they were, so such an add is refused and nothing is written (an owner call, docs/decisions.md)."""
        real_apply = self.engine.savedit.apply

        def raising_an_unlock(data, edits):
            result, log = real_apply(data, edits)
            sections = fake.unpack_save(result)
            sections[fake.UNLOCKS][fake.STATES]['$data'][-1] = 15
            return fake.pack_save(sections), log

        with mock.patch.object(self.engine.savedit, 'apply', raising_an_unlock):
            self.assert_lab_error('outfits_changed_unlocks', lambda: self.apply(
                {'outfits': {'lucia': {'add': ['l-b']}}}))

    def test_problem_character_is_unavailable_only(self):
        jason = fake.outfit_character(fake.JASON_SLOTS, problem='outfits_layout')
        story = self.story_of(fake.outfits_fixture(jason=jason))
        report = core.inspect(story, self.engine)
        lucia_report, jason_report = report['outfits']['characters']
        self.assertEqual(jason_report, {'key': 'jason', 'name': 'Jason', 'problem': 'outfits_layout', 'room': None,
                                        'outfits': [], 'slots': []})
        self.assertEqual(lucia_report['room']['free'], 2)
        for key in ('players', 'levels', 'world', 'completion', 'stats'):
            self.assertNotEqual(report[key].get('available') if isinstance(report[key], dict) else None, False, key)
        self.assertEqual(report['cheats']['known'], core.CHEAT_COUNT)
        self.assert_lab_error('unknown_outfit', lambda: self.apply({'outfits': {'jason': {'add': ['j-b']}}}, story))
        data, _ = self.apply({'outfits': {'lucia': {'add': ['l-b']}}}, story)
        self.assertEqual(self.outfit_of(data, 'lucia', 'l-b')['slot'], TRULY_EMPTY[0])

    def test_outfits_preview_and_save_round_trip(self):
        plan = {'outfits': {'lucia': {'add': ['l-b'], 'clear': ['fd375f91']}}}
        svc = Service(lambda: self.engine)
        call = lambda method, **params: svc.handle({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})
        self.assertIn('result', call('open', path=str(self.source)))
        preview = call('preview', plan=plan)['result']
        self.assertEqual(preview['changes'], [
            {'label': 'Saved outfit slot 3 (Lucía)', 'from': 'Empty', 'to': 'Dock Worker (hood up)'},
            {'label': 'Saved outfit slot 10 (Lucía)', 'from': 'Outfit', 'to': 'Empty'},
        ])
        call('setLanguage', lang='es')
        spanish = call('preview', plan=plan)['result']['changes']
        self.assertEqual([(row['label'], row['to']) for row in spanish], [
            ('Hueco de conjunto 3 (Lucía)', 'Dock Worker (hood up)'), ('Hueco de conjunto 10 (Lucía)', 'Vacío')])
        output = self.path / 'outfits.jsav'
        self.assertIn('result', call('save', plan=plan, output=str(output)))
        reopened = Service(lambda: self.engine)
        reopened.handle({'jsonrpc': '2.0', 'id': 1, 'method': 'open', 'params': {'path': str(output)}})
        report = reopened.handle({'jsonrpc': '2.0', 'id': 2, 'method': 'inspect'})['result']
        lucia = report['outfits']['characters'][0]
        self.assertEqual(next(o for o in lucia['outfits'] if o['id'] == 'l-b')['slot'], TRULY_EMPTY[0])
        cleared = next(s for s in lucia['slots'] if s['slot'] == 'fd375f91')
        self.assertEqual((cleared['empty'], cleared['outfit'], cleared['removable']), (True, None, False))
        self.assertEqual(lucia['room'], {'free': 2, 'empty': 3, 'leftovers': 1, 'inUse': 8, 'over': False,
                                         'limit': 10})

    # Plan shape, the other edits, and the copy

    def test_outfits_plan_shape_is_checked(self):
        for value in ([], 'all', {'mia': {}}, {'lucia': []}, {'lucia': {'add': 'l-b'}}, {'lucia': {'add': [1]}},
                      {'lucia': {'add': ['l-b', 'l-b']}}, {'lucia': {'clear': 'fd375f91'}},
                      {'lucia': {'clear': ['fd375f91', 'fd375f91']}}, {'lucia': {'place': {'l-b': '880274e1'}}}):
            with self.subTest(value=value):
                self.assert_lab_error('outfits_list', lambda: core.validate_plan({'outfits': value}, self.engine))
        for value in ({}, {'lucia': {}}, {'lucia': {'add': [], 'clear': []}}):
            with self.subTest(value=value):
                self.assert_lab_error('no_edits', lambda: core.validate_plan({'outfits': value}, self.engine))

    def test_outfits_join_the_other_edits(self):
        story = self.story_of(fake.outfits_fixture(base=fake.money_fixture()))
        cash = '0:970:cash'
        plan = {'character': {'maxAttributes': True}, 'money': [{'id': cash, 'value': 777}],
                'outfits': {'lucia': {'add': ['l-b']}, 'jason': {'add': ['j-b'], 'clear': ['ca6379ea']}},
                'completion': {'parts': ['fencing']}, 'cheats': 'all'}
        data, log = self.apply(plan, story)
        self.assertEqual(self.outfit_of(data, 'lucia', 'l-b')['slot'], TRULY_EMPTY[0])
        self.assertEqual(self.outfit_of(data, 'jason', 'j-b')['slot'], 'ca6379ea')
        report = core.inspect(core.Story(story.path, data, '', story.unlocks), self.engine)
        self.assertEqual(next(i['value'] for i in report['money']['items'] if i['id'] == cash), 777)
        self.assertEqual(report['cheats']['unlocked'], core.CHEAT_COUNT)
        self.assertIn({'what': 'completion', 'step': 'fencing'}, log)

    def test_inspect_reports_outfits(self):
        self.assertEqual(core.inspect(self.story, self.engine)['outfits'], self.section())
        base = core.inspect(self.story_of(fake.fixture()), self.engine)['outfits']
        self.assertEqual([c['problem'] for c in base['characters']], ['outfits_layout', 'outfits_layout'])

    def test_outfit_messages_exist_in_both_languages(self):
        values = {'who': 'Lucía', 'id': 'l-b', 'name': 'Dock Worker', 'slot': 'fd375f91', 'room': 2, 'count': 3,
                  'number': 3, 'owner': 'Lucía'}
        for message_id in ('outfits_list', 'unknown_outfit', 'outfit_slot_not_removable', 'outfit_already_saved',
                           'outfit_no_room', 'outfits_verification', 'outfits_changed_unlocks', 'change_outfit_slot',
                           'change_outfit_empty', 'change_outfit_saved'):
            with self.subTest(message_id=message_id):
                spanish, english = (i18n.translate(lang, message_id, **values) for lang in ('es', 'en'))
                self.assertNotEqual(spanish, english)


if __name__ == '__main__':
    unittest.main()
