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
        # Numbered 1-10 as the game lists them: the hidden sixth slot is skipped, the unknown fifth one counted.
        self.assertEqual([s['number'] for s in lucia['slots']], [1, 2, 3, 4, 6, 7, 8, 9, 10])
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

        def dropping_the_clear(data, edits):
            """An engine that adds but leaves the slot the plan clears as it was."""
            lucia = edits['outfits']['lucia']
            return real_apply(data, {**edits, 'outfits': {'lucia': {**lucia, 'clear': []}}})

        def changing_the_other_character(data, edits):
            """An engine that also empties a slot of Jason, whom the plan doesn't touch."""
            return real_apply(data, {**edits, 'outfits': {**edits['outfits'], 'jason': {'clear': ['ca6379ea']}}})

        adds = {'outfits': {'lucia': {'add': ['l-b', 'l-c']}}}
        add_and_clear = {'outfits': {'lucia': {'add': ['l-b'], 'clear': ['fd375f91']}}}
        for engine_apply, plan in ((skipping, adds), (clearing_another, adds), (dropping_the_clear, add_and_clear),
                                   (changing_the_other_character, adds)):
            with self.subTest(engine_apply=engine_apply.__name__), \
                    mock.patch.object(self.engine.savedit, 'apply', engine_apply):
                self.assert_lab_error('outfits_verification', lambda: self.apply(plan))

    def test_outfit_add_that_changes_unlocks_is_refused(self):
        """The backstop after the write: an engine whose combined write changes the unlock lists, though each add's own
        dry run doesn't, is refused, and the message says nothing was written."""
        real_apply = self.engine.savedit.apply

        def raising_an_unlock(data, edits):
            result, log = real_apply(data, edits)
            if len(edits.get('outfits', {}).get('lucia', {}).get('add', [])) < 2:
                return result, log
            sections = fake.unpack_save(result)
            sections[fake.UNLOCKS][fake.STATES]['$data'][-1] = 15
            return fake.pack_save(sections), log

        with mock.patch.object(self.engine.savedit, 'apply', raising_an_unlock):
            error = self.assert_lab_error('outfits_changed_unlocks', lambda: self.apply(
                {'outfits': {'lucia': {'add': ['l-b', 'l-c']}}}))
        self.assertIn('nothing was written', i18n.translate('en', error.message_id, **error.values))
        self.assertIn('no se ha escrito nada', i18n.translate('es', error.message_id, **error.values))

    # Adds whose engine write also raises unlock-list entries (engine v1.54.0 items.apply -> weaponunlocks.after_edit)

    def blocking_story(self, **lucia):
        """Lucía's Beach Day garment and Jason's Swamp Run garment are listed at 0 in the unlock lists, so adding either
        outfit raises them; Dock Worker's garment isn't listed."""
        character = fake.outfit_character(fake.LUCIA_SLOTS, worn=WORN, **lucia)
        return self.story_of(fake.outfits_fixture(lucia=character, garment_states={
            fake.GARMENT_BEACH: 0, fake.GARMENT_SWAMP: 0, fake.GARMENT_DOCK: 15}))

    def states(self, story):
        report = core.inspect(story, self.engine)['outfits']
        return {c['key']: {o['id']: o['state'] for o in c['outfits']} for c in report['characters']}

    def test_add_that_changes_unlocks_is_reported_apart(self):
        self.assertEqual(self.states(self.blocking_story()), {
            'lucia': {'l-a': 'has', 'l-b': 'add', 'l-c': 'add', 'l-d': 'changes_unlocks', 'l-e': 'add'},
            # Jason has no room: Swamp Run is still reported, as a replace would change the unlock lists too.
            'jason': {'j-a': 'has', 'j-b': 'no_room', 'j-c': 'changes_unlocks'}})
        # The plain reader (preview rows, apply's own checks) makes no dry run.
        lucia = outfits.read_outfits(self.blocking_story().data, self.engine)['characters'][0]
        self.assertEqual(next(o for o in lucia['outfits'] if o['id'] == 'l-d')['state'], 'add')

    def test_owned_garment_already_at_zero_blocks_every_add_with_garments(self):
        """As on one real save: an owned garment the unlock lists hold at 0 before any edit is raised by every add that
        puts garments into the inventory, whoever's outfit it is."""
        lucia = fake.outfit_character(fake.LUCIA_SLOTS, worn=WORN, owned=[fake.GARMENT_OLD])
        story = self.story_of(fake.outfits_fixture(lucia=lucia, garment_states={fake.GARMENT_OLD: 0}))
        self.assertEqual(self.states(story), {
            'lucia': {'l-a': 'has', 'l-b': 'changes_unlocks', 'l-c': 'changes_unlocks', 'l-d': 'changes_unlocks',
                      'l-e': 'add'},
            'jason': {'j-a': 'has', 'j-b': 'no_room', 'j-c': 'changes_unlocks'}})

    def test_inspect_and_save_agree_on_every_offered_add(self):
        lucia = fake.outfit_character(fake.LUCIA_SLOTS, worn=WORN, owned=[fake.GARMENT_OLD])
        stories = (self.story, self.blocking_story(),
                   self.story_of(fake.outfits_fixture(lucia=lucia, garment_states={fake.GARMENT_OLD: 0})))
        for story in stories:
            for who, states in self.states(story).items():
                for outfit_id, state in states.items():
                    if state == 'has':
                        continue
                    clear = [] if state == 'add' else [next(s['slot'] for s in self.character(who, story)['slots']
                                                            if s['removable'])]
                    plan = {'outfits': {who: {'add': [outfit_id], 'clear': clear}}}
                    with self.subTest(who=who, outfit_id=outfit_id, state=state):
                        if state == 'changes_unlocks':
                            self.assert_lab_error('outfit_changes_unlocks', lambda: self.apply(plan, story))
                        else:
                            data, _ = self.apply(plan, story)
                            self.assertEqual(self.outfit_of(data, who, outfit_id)['state'], 'has')

    def test_add_that_changes_unlocks_is_refused_before_anything_is_written(self):
        story = self.blocking_story()
        writes = []
        real_apply = self.engine.savedit.apply

        def recording(data, edits):
            writes.append(sorted(edits))
            return real_apply(data, edits)

        with mock.patch.object(self.engine.savedit, 'apply', recording):
            error = self.assert_lab_error('outfit_changes_unlocks', lambda: self.apply(
                {'character': {'health': 50}, 'outfits': {'lucia': {'add': ['l-b', 'l-d']}}}, story),
                who='Lucía', names='Beach Day')
        # Only the outfits dry runs ran: no character write, no full outfits write.
        self.assertTrue(writes)
        self.assertTrue(all(keys == ['outfits'] for keys in writes))
        for language, words in (('en', 'nothing was written'), ('es', 'no se ha escrito nada')):
            with self.subTest(language=language):
                text = i18n.translate(language, error.message_id, **error.values)
                self.assertIn(words, text)
                self.assertIn('Beach Day', text)

    def test_dry_run_carries_the_plans_clears_when_the_add_needs_their_room(self):
        """Jason with the hidden slot held, 10 in use and one listed slot vacant (room 0): a plan that clears one slot
        and adds an outfit places the add into the vacant slot, and only the clear makes room for it. The dry run must
        carry that clear, or the engine skips the add there and the unlock change shows only after the real write."""
        slots = list(fake.JASON_SLOTS)
        slots[2], slots[5] = None, fake.SAVED     # 880274e1 vacant, the hidden a1205245 held
        jason = fake.outfit_character(slots)
        story = self.story_of(fake.outfits_fixture(jason=jason, garment_states={fake.GARMENT_SWAMP: 0}))
        room = self.character('jason', story)['room']
        self.assertEqual((room['free'], room['empty'], room['inUse']), (0, 1, 10))
        for outfit_id, blocked in (('j-c', True), ('j-b', False)):
            plan = {'outfits': {'jason': {'add': [outfit_id], 'clear': ['ca6379ea']}}}
            choice = outfits.check_plan(self.section(story), plan['outfits'])
            self.assertEqual(choice['jason']['place'], {outfit_id: '880274e1'})
            writes = []
            real_apply = self.engine.savedit.apply

            def recording(data, edits):
                writes.append(sorted(edits))
                return real_apply(data, edits)

            with self.subTest(outfit_id=outfit_id), mock.patch.object(self.engine.savedit, 'apply', recording):
                if blocked:
                    self.assert_lab_error('outfit_changes_unlocks', lambda: self.apply(
                        {'character': {'health': 50}, **plan}, story), who='Jason', names='Swamp Run')
                    self.assertTrue(all(keys == ['outfits'] for keys in writes))
                else:
                    data, _ = self.apply(plan, story)
                    self.assertEqual(self.outfit_of(data, 'jason', outfit_id)['slot'], '880274e1')
                    self.assertEqual(self.slots_of(data, 'jason')['ca6379ea']['empty'], True)

    # Read-backs

    def test_add_into_leftover_without_clear_is_experimental(self):
        """Lucía with one truly empty slot and two leftovers (room 2): the second add lands in a leftover."""
        slots = list(fake.LUCIA_SLOTS)
        slots[8] = {'label': 'Officer', 'leftover': True}
        story = self.story_of(fake.outfits_fixture(lucia=fake.outfit_character(slots, worn=WORN)))
        section = self.section(story)
        choice = outfits.check_plan(section, {'lucia': {'add': ['l-b', 'l-c']}})
        self.assertEqual(choice['lucia']['place'], {'l-b': TRULY_EMPTY[0], 'l-c': LEFTOVER})
        self.assertEqual(outfits.risk(choice, section), 'experimental')
        self.assertEqual(outfits.risk(outfits.check_plan(section, {'lucia': {'add': ['l-b']}}), section), 'tested')

    def test_add_without_a_place_is_never_held(self):
        """An add the choice lists with no place entry fails the read-back unless it is held at its slot."""
        data = self.story.data
        self.assert_lab_error('outfits_verification', lambda: outfits.verify(
            data, data, {'lucia': {'add': ['l-b'], 'clear': [], 'place': {}}}, self.engine), who='Lucía')

    def test_later_step_that_moves_an_outfit_fails_verification(self):
        """Every step after the outfits reads the outfit slots back again."""
        real_apply = self.engine.savedit.apply

        def completion_clearing_a_slot(data, edits):
            result, log = real_apply(data, edits)
            if 'completion' not in edits:
                return result, log
            sections = fake.unpack_save(result)
            sections[fake.OUTFITS]['lucia']['slots']['6d89bedc'] = None
            return fake.pack_save(sections), log

        with mock.patch.object(self.engine.savedit, 'apply', completion_clearing_a_slot):
            self.assert_lab_error('outfits_verification', lambda: self.apply(
                {'outfits': {'lucia': {'add': ['l-b']}}, 'completion': {'parts': ['fencing']}}))

    def test_outfits_step_that_moves_a_balance_fails_money_read_back(self):
        story = self.story_of(fake.outfits_fixture(base=fake.money_fixture()))
        real_apply = self.engine.savedit.apply

        def outfits_spending(data, edits):
            result, log = real_apply(data, edits)
            if 'outfits' not in edits:
                return result, log
            sections = fake.unpack_save(result)
            sections[fake.MONEY]['items'][2]['value'] -= 1
            return fake.pack_save(sections), log

        with mock.patch.object(self.engine.savedit, 'apply', outfits_spending):
            self.assert_lab_error('money_verification', lambda: self.apply(
                {'outfits': {'lucia': {'add': ['l-b']}}}, story))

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
            {'label': 'Saved outfit slot 9 (Lucía)', 'from': 'Outfit', 'to': 'Empty'},
        ])
        call('setLanguage', lang='es')
        spanish = call('preview', plan=plan)['result']['changes']
        self.assertEqual(spanish, [
            {'label': 'Hueco de conjunto 3 (Lucía)', 'from': 'Vacío', 'to': 'Dock Worker (hood up)'},
            {'label': 'Hueco de conjunto 9 (Lucía)', 'from': 'Conjunto', 'to': 'Vacío'}])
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

    def test_leftover_slot_reads_emptied_by_the_game_in_the_preview(self):
        """A leftover keeps a name but no garments: the preview says the game emptied it, not that it held the outfit
        its name reads."""
        plan = {'outfits': {'lucia': {'add': ['l-b', 'l-c', 'l-d'], 'clear': ['fd375f91']}}}
        svc = Service(lambda: self.engine)
        call = lambda method, **params: svc.handle({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})
        self.assertIn('result', call('open', path=str(self.source)))
        for language, label, emptied in (('en', 'Saved outfit slot 4 (Lucía)', 'Emptied by the game'),
                                         ('es', 'Hueco de conjunto 4 (Lucía)', 'Vaciado por el juego')):
            with self.subTest(language=language):
                call('setLanguage', lang=language)
                changes = call('preview', plan=plan)['result']['changes']
                self.assertIn({'label': label, 'from': emptied, 'to': 'Beach Day'}, changes)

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

    def test_no_room_message_reads_for_any_room(self):
        lucia = self.character('lucia')
        for room in (0, 1, 2):
            with self.subTest(room=room):
                error = self.assert_lab_error('outfit_no_room', lambda: outfits.check_character(
                    {**lucia, 'room': {**lucia['room'], 'empty': room}}, {'add': ['l-b', 'l-c', 'l-d']}), room=room)
                self.assertIn(f"Lucía’s free saved-outfit slots: {room}. The plan adds 3.",
                              i18n.translate('en', error.message_id, **error.values))
                self.assertIn(f'Huecos libres de Lucía para conjuntos guardados: {room}. El plan añade 3.',
                              i18n.translate('es', error.message_id, **error.values))

    def test_outfit_messages_exist_in_both_languages(self):
        values = {'who': 'Lucía', 'id': 'l-b', 'name': 'Dock Worker', 'slot': 'fd375f91', 'room': 2, 'count': 3,
                  'number': 3, 'owner': 'Lucía', 'names': 'Beach Day'}
        for message_id in ('outfits_list', 'unknown_outfit', 'outfit_slot_not_removable', 'outfit_already_saved',
                           'outfit_no_room', 'outfits_verification', 'outfits_changed_unlocks',
                           'outfit_changes_unlocks', 'change_outfit_slot', 'change_outfit_empty',
                           'change_outfit_saved', 'change_outfit_default', 'change_outfit_leftover'):
            with self.subTest(message_id=message_id):
                spanish, english = (i18n.translate(lang, message_id, **values) for lang in ('es', 'en'))
                self.assertNotEqual(spanish, english)


if __name__ == '__main__':
    unittest.main()
