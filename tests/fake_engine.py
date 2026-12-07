"""A fake Save Garage engine over small JSAV files, and the base class the CLI and core tests share."""

import contextlib
import io
import json
import struct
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
# The inventory section, where the real engine finds money. The base fixture has none, like a save with no balances.
MONEY = 0xD3F59A5E
CHEAT_IDS = list(range(62))
# Where the story flag's state sits in the unlock states, right after the cheats'.
FLAG = len(CHEAT_IDS)
MARKER, OTHER = 99, 100
CAP_MAX = {'healthmax': 100, 'staminamax': 100, 'meleestaminamax': 100, 'specialabilitymax': 100}
LEVEL_MAX = {'muscle': 4, 'cardio': 3, 'focus': 3}
# Like engine levels.CHAR_MAX: Jason's top strength is one lower than Lucia's.
CHAR_MAX = {'lucia': dict(LEVEL_MAX), 'jason': dict(LEVEL_MAX, muscle=3)}
ARMOUR_MAX = 100
START_ARMOUR = 10
CLI = Path(save_lab.__file__)

# Money in the shape the real engine's money.scan lists it. Savings' 2,000,000 and cash's 20,000 are the engine's fixed
# limits; the rows, the bank's limits and every balance are made up. 'floor' is the money the bank holds in boxes of
# unknown capacity, which the engine refuses to go below (money.py _set_account).
MONEY_ITEMS = (
    {'inv': 0, 'idx': 912, 'type': 0x006854CF, 'kind': 'bank', 'value': 1200, 'max': 223844, 'maxStacks': 8723844,
     'tier': 'gold', 'floor': 1000},
    {'inv': 0, 'idx': 921, 'type': 0x22D9B5E7, 'kind': 'savings', 'value': 500, 'max': 2000000},
    {'inv': 0, 'idx': 970, 'type': 0xF8237BC6, 'kind': 'cash', 'value': 300, 'max': 20000},
    {'inv': 1, 'idx': 288, 'type': 0xF8237BC6, 'kind': 'cash', 'value': 150, 'max': 20000},
    {'inv': 1, 'idx': 310, 'type': 0x12345678, 'kind': 'other', 'value': 42},
)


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
        CHALLENGES: {'done': [False] * len(CHEAT_IDS)},
        0x038B7DFC: {IDS: {'$content': 'int_array'}, STATES: {'$content': 'char_array'}},
        UNLOCKS: {
            IDS: {'$content': 'int_array', '$data': CHEAT_IDS + [MARKER, OTHER]},
            STATES: {'$content': 'char_array', '$data': [0] * (FLAG + 1) + [11]},
        },
    })


def money_fixture(items=MONEY_ITEMS):
    sections = unpack_save(fixture())
    return pack_save({**sections, MONEY: {'items': [dict(item) for item in items]}})


def armour_fixture():
    sections = unpack_save(fixture())
    sections[PLAYER]['lucia']['vest'] = {'state': 'can_add'}
    sections[PLAYER]['jason']['vest'] = {'state': 'none'}
    return pack_save(sections)


class SaveError(Exception):
    """Like the engine's money.SaveError (and featurelib.FeatureError under it): str() is the refusal's code."""

    def __init__(self, code, detail=None):
        super().__init__(code)
        self.detail = detail


def cheats_read(data):
    sections = unpack_save(data)
    values = sections[UNLOCKS][STATES]['$data']
    done = sections[CHALLENGES]['done']
    cheats = [
        {'id': f'{i:08x}', 'unlocked': bool(values[i] & 2), 'trackerDone': done[i]}
        for i in CHEAT_IDS
    ]
    return {'problem': None, 'cheats': cheats, 'unlocked': sum(c['unlocked'] for c in cheats),
            'storyFlag': {'id': f'{MARKER:08x}', 'state': values[FLAG], 'set': bool(values[FLAG] & 2)}}


def cheats_apply(data, choice):
    sections = unpack_save(data)
    selected = CHEAT_IDS if choice['cheats'] == 'all' else [int(key, 16) for key in choice['cheats']]
    for i in selected:
        sections[UNLOCKS][STATES]['$data'][i] |= 2
        sections[CHALLENGES]['done'][i] = True
    if choice['story_flag']:
        sections[UNLOCKS][STATES]['$data'][FLAG] |= 2
    return pack_save(sections), []


def attributes_apply(data, edits):
    sections = unpack_save(data)
    world = edits['world']
    for who, levels in world.get('levels', {}).items():
        if any(value > CHAR_MAX[who][attr] for attr, value in levels.items()):
            raise SaveError('out_of_range')  # like levels._checked: above the character's top level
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


def armour_apply(data, edits):
    edited, log = attributes_apply(data, edits)
    sections = unpack_save(edited)
    world = edits['world']
    for who, saved in sections[PLAYER].items():
        if world.get(who, {}).get('vest'):
            saved['vest'] = {'state': 'stored'}  # v1.54.0: the vest goes into the inventory, not onto the character
    if world.get('armour') == 'full':
        sections[STATS]['armour'] = ARMOUR_MAX
    return pack_save(sections), log


def attributes_read(data):
    return {'characters': [dict(values, key=who) for who, values in unpack_save(data)[PLAYER].items()]}


def stats_read(data, key, columns, convert):
    stored = unpack_save(data)[STATS].get(key, {})
    return {'problem': None, 'characters': [{
        'key': who, columns: {attr: convert(value) for attr, value in stored.get(who, {}).items()},
    } for who in ('lucia', 'jason')]}


def levels_read(data):
    """Like levels.read: each level with its top (max, from CHAR_MAX) and whether it is above it (stuck), and each
    character's body value check (problems), with the repair the engine would make (None when nothing is stuck)."""
    stored = unpack_save(data)[STATS].get('levels', {})
    characters = []
    for who in ('lucia', 'jason'):
        levels = {attr: {'value': value, 'stat': value, 'max': CHAR_MAX[who][attr], 'stuck': value > CHAR_MAX[who][attr]}
                  for attr, value in stored.get(who, {}).items()}
        stuck = any(level['stuck'] for level in levels.values())
        body = {'problems': ['above_top'] if stuck else [], 'needsRepair': stuck} if levels else None
        characters.append({'key': who, 'levels': levels, 'body': body})
    repair = {c['key']: {a: CHAR_MAX[c['key']][a] for a, x in c['levels'].items() if x['stuck']}
              for c in characters if c['body'] and c['body']['needsRepair']}
    return {'problem': None, 'characters': characters, 'charMax': CHAR_MAX, 'repair': repair or None}


def world_read(data):
    stats = unpack_save(data)[STATS]
    return {'health': stats.get('health', 45), 'armour': stats.get('armour', START_ARMOUR), 'armourMax': ARMOUR_MAX}


FAKE_ONLY = ('movesTo', 'floor')
STUCK = 777


def money_load(data):
    """Like money._load: (section entries, section texts, ...); the fake keeps the whole file as its one section."""
    return [[MONEY]], [data], None, None, None


def money_section(entries, key):
    return next(index for index, entry in enumerate(entries) if entry[0] == key)


def money_inventory(text, nth):
    return {'items': [item for item in unpack_save(text).get(MONEY, {}).get('items', []) if item['inv'] == nth]}


def money_account(inventory, kind):
    """Like money._account: the account's boxes. Its floor sits in a box of unknown capacity (cap None); a Family
    Savings box left under the bank by old versions (foreign, also cap None) holds STUCK, which the engine moves."""
    item = next((x for x in inventory['items'] if x['kind'] == kind), None)
    if item is None:
        return None
    return [{'cap': 15000, 'qty': 0, 'foreign': False}, {'cap': None, 'qty': item.get('floor', 0), 'foreign': False},
            {'cap': None, 'qty': STUCK, 'foreign': True}]


def money_scan(data):
    """Like money.scan: every money row, sorted by inventory and row."""
    items = unpack_save(data).get(MONEY, {}).get('items', [])
    rows = [{key: value for key, value in item.items() if key not in FAKE_ONLY} for item in items]
    return {'items': sorted(rows, key=lambda item: (item['inv'], item['idx']))}


def money_patch(data, changes):
    """Like money.patch: refuses a stale value and quietly writes an amount above the limit as the limit."""
    sections = unpack_save(data)
    items = sections[MONEY]['items']
    log = []
    for change in changes:
        item = next((x for x in items if x['inv'] == change['inv'] and x['idx'] == change['idx']), None)
        if item is None or item['value'] != change['value']:
            raise ValueError('stale_item')
        if change['newValue'] < item.get('floor', 0):
            raise ValueError('out_of_range')
        limit = item.get('max', change['newValue'])
        if change.get('stacks'):
            limit = item.get('maxStacks', limit)
        new_value = min(int(round(change['newValue'])), limit)
        if 'movesTo' in item and new_value != item['value']:
            # A bank or savings account whose first box gets a new money row: its first row, and so its id, moves.
            item['idx'] = item.pop('movesTo')
        log.append({'what': 'money', 'kind': item['kind'], 'from': item['value'], 'to': new_value})
        item['value'] = new_value
    return pack_save(sections), log


# The engine's Completion parts (savedit.COMPLETION_PARTS) and the checklist lines each one completes in the fake.
# Like the real engine, gyms and discovery complete no 100% line: they don't move the figure.
COMPLETION_PARTS = ('compendium', 'discovery', 'challenges', 'gyms', 'activities', 'robberies', 'fencing',
                    'activities2', 'hoops', 'vehicles', 'collectibles', 'tasks', 'gangs', 'sidemissions')
# Parts the v1.54.0 engine offers that Save Lab has no choice for; like the real namespace, no module reads them.
NEW_PARTS = ('tasks', 'gangs', 'sidemissions')
# The parts Save Lab offers: every engine part it has an "everything" choice for.
OFFERED_PARTS = tuple(part for part in COMPLETION_PARTS if part not in NEW_PARTS)
PART_LINES = {'compendium': 'weapons', 'challenges': 'challenges', 'activities': 'meditation', 'robberies': 'bankjobs',
              'fencing': 'narcotics', 'activities2': 'races', 'hoops': 'hoops', 'vehicles': 'vehicles',
              'collectibles': 'magazines'}
LINE_WEIGHT = 2.0
START_OVERALL = 40.0
PART_MODULES = {'vehicles': 'vehicles_compendium', 'collectibles': 'collectibles2'}


def checklist_overall(done):
    return START_OVERALL + LINE_WEIGHT * len(done)


def checklist_read(data, parts=None, items=True):
    """Like checklist.read: the 100% lines and the overall figure, stored and computed."""
    stats = unpack_save(data)[STATS]
    done = [part for part in stats.get('completed', []) if part in PART_LINES]
    lines = [{'key': line, 'label': line.upper(), 'value': int(part in done), 'of': 1,
              'percent': 100.0 if part in done else 0.0} for part, line in PART_LINES.items()]
    computed = checklist_overall(done)
    return {'lines': lines, 'overall': {'stored': stats.get('overall', computed), 'computed': computed}}


def part_read(part):
    return lambda data: {'part': part, 'done': part in unpack_save(data)[STATS].get('completed', [])}


# Like engine activities2.UNLOCKS and UNLOCK_NAME: (entry name, line), and the 32-bit id of each entry. One id is above
# 2**31, so a save holds it as a negative int32. The base fixture holds none of them; activities_fixture() holds all.
ACTIVITY_UNLOCKS = (('unlock_arcade_game', 'videogames'), ('unlock_racing_series', 'races'),
                    ('unlock_race_challenge_trial', 'racechallenges'), ('unlock_drone_fee_paid', 'drones'))
ACTIVITY_UNLOCK_IDS = {'unlock_arcade_game': 0x200, 'unlock_racing_series': 0x80000201,
                       'unlock_race_challenge_trial': 0x202, 'unlock_drone_fee_paid': 0x203}
ACTIVITY_UNLOCK_NAME = {ACTIVITY_UNLOCK_IDS[name]: name for name, _ in ACTIVITY_UNLOCKS}


def signed32(value):
    return value - (1 << 32) if value >= 1 << 31 else value


def activities_fixture():
    """fixture() whose unlock lists also hold every activity entry, locked (one with another bit already set)."""
    sections = unpack_save(fixture())
    lists = sections[UNLOCKS]
    lists[IDS]['$data'] += [signed32(ACTIVITY_UNLOCK_IDS[name]) for name, _ in ACTIVITY_UNLOCKS]
    lists[STATES]['$data'] += [0, 1, 0, 0]
    return pack_save(sections)


def raise_activity_unlocks(sections, choice):
    """Like activities2.apply: 'full' on a line sets the unlocked bit (2) on that line's entries the lists hold."""
    levels = choice.get('level', 'full')
    full = {line for _, line in ACTIVITY_UNLOCKS
            if (levels.get(line, 'full') if isinstance(levels, dict) else levels) == 'full'}
    raise_ids = {ACTIVITY_UNLOCK_IDS[name] for name, line in ACTIVITY_UNLOCKS if line in full}
    lists = sections[UNLOCKS]
    for index, key in enumerate(lists[IDS]['$data']):
        if key & 0xffffffff in raise_ids:
            lists[STATES]['$data'][index] |= 2


def completion_apply(data, choices):
    """Like savedit.apply's Completion step: each part records its choice, then the overall figure is worked out."""
    sections = unpack_save(data)
    if 'activities2' in choices:
        raise_activity_unlocks(sections, choices['activities2'])
    stats = sections[STATS]
    stats['completed'] = list(dict.fromkeys([*stats.get('completed', []), *choices]))
    stats['choices'] = {**stats.get('choices', {}), **choices}
    stats['overall'] = checklist_overall([part for part in stats['completed'] if part in PART_LINES])
    return pack_save(sections), [{'what': 'completion', 'step': part} for part in choices]


# Saved outfits, in the shape engine v1.54.0's outfits.read gives them. The slot keys and their order are the engine's
# (outfitdata.OUTFIT_SLOTS in the save's order, a1205245 the hidden sixth); the outfits, names and records are made up.
OUTFITS = 0x9653B39D
OUTFIT_SLOTS = ('563e915a', '6d89bedc', '880274e1', '9c0b9d3b', '9dc7a0b3', 'a1205245', 'b8a05664', 'ca6379ea',
                'e251a9c6', 'fd375f91', 'fefd631d')
HIDDEN_SLOT = 'a1205245'
OUTFIT_LIMIT = 10
# Catalogue garments (hex, as the engine's garment ids and the unlock lists' ids); made up.
GARMENT_DOCK, GARMENT_BEACH, GARMENT_SWAMP, GARMENT_OLD = '7a000001', '7a000002', '7a000003', '7a000009'
# The catalogue: per outfit its character, name, variant, source slot, whether it is tested on a PS5 or a story one, and
# its catalogue garments (an add puts the ones the character lacks into the inventory, as items.apply does).
OUTFIT_CATALOGUE = (
    {'id': 'l-a', 'who': 'lucia', 'name': 'Night Shift', 'variant': None, 'slot': '563e915a', 'tested': True},
    {'id': 'l-b', 'who': 'lucia', 'name': 'Dock Worker', 'variant': 'hood_up', 'slot': '6d89bedc', 'tested': True,
     'garments': (GARMENT_DOCK,)},
    {'id': 'l-c', 'who': 'lucia', 'name': 'Dock Worker', 'variant': 'hood_down', 'slot': '880274e1', 'tested': True,
     'garments': (GARMENT_DOCK,)},
    {'id': 'l-d', 'who': 'lucia', 'name': 'Beach Day', 'variant': None, 'slot': '9c0b9d3b', 'tested': True,
     'garments': (GARMENT_BEACH,)},
    {'id': 'l-e', 'who': 'lucia', 'name': 'Road Trip', 'variant': None, 'slot': '9dc7a0b3', 'tested': True},
    {'id': 'l-u', 'who': 'lucia', 'name': 'Untested Look', 'variant': None, 'slot': 'b8a05664', 'tested': False},
    # A story outfit marked tested here (no real one is), so the story filter is what leaves it out.
    {'id': 'l-s', 'who': 'lucia', 'name': 'Story Look', 'variant': None, 'slot': 'ca6379ea', 'tested': True,
     'story': True},
    {'id': 'j-a', 'who': 'jason', 'name': 'Fishing Trip', 'variant': None, 'slot': '563e915a', 'tested': True},
    {'id': 'j-b', 'who': 'jason', 'name': 'Work Boots', 'variant': None, 'slot': '6d89bedc', 'tested': True},
    {'id': 'j-c', 'who': 'jason', 'name': 'Swamp Run', 'variant': None, 'slot': '880274e1', 'tested': True,
     'garments': (GARMENT_SWAMP,)},
    {'id': 'j-u', 'who': 'jason', 'name': 'Untested Coat', 'variant': None, 'slot': 'b8a05664', 'tested': False},
)
OUTFIT_BY_ID = {outfit['id']: outfit for outfit in OUTFIT_CATALOGUE}
# A slot's record: None (the empty record), {'outfit': id} (a catalogue outfit), {'label': name} (an outfit the player
# saved, 'Outfit'), {'label': name, 'leftover': True} (a name the game left with no garments) or {'unknown': True}.
SAVED = {'label': 'Outfit'}
# Lucía: free 2, empty 3 (one a leftover), 8 in use (the hidden slot among them); slot 5 unknown, slot 7 worn.
LUCIA_SLOTS = ({'outfit': 'l-a'}, SAVED, None, {'label': 'Nudist', 'leftover': True}, {'unknown': True}, SAVED,
               SAVED, SAVED, None, SAVED, SAVED)
# Jason: every listed slot in use (10), the hidden one empty: free 0, not over.
JASON_SLOTS = ({'outfit': 'j-a'}, SAVED, SAVED, SAVED, SAVED, None, SAVED, SAVED, SAVED, SAVED, SAVED)


def outfit_character(slots, worn=None, problem=None, items_problem=None, owned=()):
    """One character's saved outfits; owned: the catalogue garments its inventory holds."""
    return {'slots': dict(zip(OUTFIT_SLOTS, slots)), 'worn': worn, 'problem': problem, 'itemsProblem': items_problem,
            'owned': list(owned)}


def outfits_fixture(lucia=None, jason=None, base=None, garment_states=None):
    """fixture() (or base) with a saved-outfits section: by default Lucía's and Jason's slots above, Lucía wearing
    slot 7 (b8a05664). garment_states ({garment hex: state}) lists those garments in the unlock lists; by default none
    is listed, so no add changes them."""
    sections = unpack_save(base or fixture())
    sections[OUTFITS] = {
        'lucia': lucia or outfit_character(LUCIA_SLOTS, worn='b8a05664'),
        'jason': jason or outfit_character(JASON_SLOTS),
    }
    lists = sections[UNLOCKS]
    for garment, state in (garment_states or {}).items():
        lists[IDS]['$data'].append(signed32(int(garment, 16)))
        lists[STATES]['$data'].append(state)
    return pack_save(sections)


def outfit_vacant(record):
    return record is None or bool(record.get('leftover'))


def outfit_slot_entry(number, slot, record, worn):
    record = record or {}
    return {'slot': slot, 'number': number, 'empty': outfit_vacant(record or None), 'has': record.get('outfit'),
            'listed': slot != HIDDEN_SLOT, 'leftover': bool(record.get('leftover')), 'worn': slot == worn,
            'unknown': bool(record.get('unknown')), 'pieces': 0 if outfit_vacant(record or None) else 3,
            'label': None, 'labelName': None if record.get('unknown') else (
                OUTFIT_BY_ID[record['outfit']]['name'] if 'outfit' in record else record.get('label')),
            'flag': 0, 'kits': [], 'trunkPieces': []}


def outfit_room(slots):
    vacant = [slot for slot, record in slots.items() if outfit_vacant(record)]
    empty = len([slot for slot in vacant if slot != HIDDEN_SLOT])
    in_use = len(OUTFIT_SLOTS) - len(vacant)
    return {'free': max(0, min(empty, OUTFIT_LIMIT - in_use)), 'empty': empty, 'inUse': in_use,
            'over': in_use > OUTFIT_LIMIT,
            'leftovers': sum(1 for record in slots.values() if record and record.get('leftover'))}


def outfit_garments(outfit, owned):
    return [{'id': garment, 'state': '00000000', 'catalog': True, 'owned': garment in owned, 'n': None}
            for garment in outfit.get('garments', ())]


def outfit_entries(who, slots, room, owned=()):
    held = {record['outfit']: slot for slot, record in slots.items() if record and 'outfit' in record} \
        if slots is not None else {}
    entries = []
    for number, outfit in enumerate([o for o in OUTFIT_CATALOGUE if o['who'] == who], 1):
        at = held.get(outfit['id'])
        state = None if room is None else 'has' if at else 'add' if room['free'] else 'slot_in_use'
        entry = {'id': outfit['id'], 'name': outfit['name'], 'variant': outfit['variant'], 'number': number,
                 'slot': outfit['slot'], 'src': 'leonida' if outfit['tested'] else 'mega', 'tested': outfit['tested'],
                 'state': state, 'at': at, 'garments': outfit_garments(outfit, owned)}
        if outfit.get('story'):
            entry['story'] = True
        entries.append(entry)
    return entries


def outfits_read(data):
    """Like outfits.read: per character its room, its outfits with their state and slot, and its 11 outfit slots. A save
    with no saved-outfits section reads as outfits_layout for both characters, as the engine's does."""
    section = unpack_save(data).get(OUTFITS)
    characters = []
    for who, name in (('lucia', 'Lucia'), ('jason', 'Jason')):
        saved = (section or {}).get(who) or {'problem': 'outfits_layout'}
        problem = saved.get('problem')
        slots = None if problem else saved['slots']
        room = None if problem else outfit_room(slots)
        character = {'key': who, 'name': name, 'problem': problem, 'problemDetail': None,
                     'itemsProblem': saved.get('itemsProblem'), 'items': 10, 'itemsFree': 5000,
                     **(room or dict.fromkeys(('free', 'empty', 'inUse', 'over', 'leftovers'))),
                     'unknownSlots': None if problem else [
                         {'slot': slot, 'number': n, 'pieces': 3}
                         for n, (slot, record) in enumerate(slots.items(), 1) if record and record.get('unknown')],
                     'outfitSlots': None if problem else [
                         outfit_slot_entry(n, slot, record, saved.get('worn'))
                         for n, (slot, record) in enumerate(slots.items(), 1)],
                     'outfits': outfit_entries(who, slots, room, saved.get('owned', ()))}
        characters.append(character)
    return {'feature': 'outfits', 'characters': characters, 'slots': len(OUTFIT_SLOTS), 'limit': OUTFIT_LIMIT,
            'itemLimit': 4095, 'itemMax': 5328, 'risk': 'experimental'}


def outfit_choice(choice):
    """Like outfits._choice: per character {'add', 'clear', 'place'}; a place into the hidden slot is not offered, and a
    place for an outfit not added is a bad request."""
    parsed = {}
    for who, spec in choice.items():
        add, clear, place = spec.get('add', []), spec.get('clear', []), spec.get('place', {})
        if any(OUTFIT_BY_ID.get(i, {}).get('who') != who for i in add):
            raise SaveError('not_offered')
        if any(slot not in OUTFIT_SLOTS for slot in [*clear, *place.values()]) or HIDDEN_SLOT in place.values():
            raise SaveError('not_offered')
        if set(place) - set(add) or len(set(place.values())) != len(place):
            raise SaveError('bad_request')
        order = [o['id'] for o in OUTFIT_CATALOGUE if o['id'] in add]
        parsed[who] = (order, list(clear), dict(place))
    return parsed


def outfit_plan(slots, adds, clears, places):
    """Like outfits._plan: the places first, then the other adds into the first free listed slot while fewer than the
    limit are filled. An outfit held already, or one with no room, is skipped without an error."""
    target = {slot: None for slot in clears}
    vacant = [slot for slot in OUTFIT_SLOTS if slot in clears or outfit_vacant(slots[slot])]
    free = [slot for slot in vacant if slot != HIDDEN_SLOT and not (slots[slot] or {}).get('unknown')]
    held = {record['outfit'] for slot, record in slots.items() if slot not in clears and record and 'outfit' in record}
    filled = len(OUTFIT_SLOTS) - len(vacant)
    for outfit in adds:
        slot = places.get(outfit)
        if slot is None:
            options = [s for s in free if s not in places.values()]
            slot = options[0] if options and filled < OUTFIT_LIMIT else None
        else:
            replace = not outfit_vacant(slots[slot])  # it held an outfit and is being cleared: always allowed
            slot = slot if slot in free and (replace or filled < OUTFIT_LIMIT) else None
        if outfit in held or slot is None:
            continue
        free.remove(slot)
        filled += 1
        held.add(outfit)
        target[slot] = {'outfit': outfit}
    return target


GARMENT_OWNED = 15


def sweep_garment_unlocks(sections):
    """Like weaponunlocks.after_edit, which items.apply runs: every garment any character owns that the unlock lists
    hold at 0 goes to 15, the outfit's own and any other."""
    owned = {int(garment, 16) for saved in sections[OUTFITS].values() for garment in saved.get('owned', ())}
    lists = sections[UNLOCKS]
    for index, key in enumerate(lists[IDS]['$data']):
        if key & 0xffffffff in owned and lists[STATES]['$data'][index] == 0:
            lists[STATES]['$data'][index] = GARMENT_OWNED


def add_outfit_garments(sections, who, added):
    """Like outfits.apply's first step: the written outfits' garments the character lacks go into its inventory
    (items.apply), and then the unlock sweep runs. True when any garment was added."""
    saved = sections[OUTFITS][who]
    lacking = [garment for outfit in added for garment in OUTFIT_BY_ID[outfit].get('garments', ())
               if garment not in saved.get('owned', ())]
    if not lacking:
        return False
    saved['owned'] = [*saved.get('owned', ()), *dict.fromkeys(lacking)]
    sweep_garment_unlocks(sections)
    return True


def outfits_apply(data, choice):
    """Like outfits.apply: clears and adds, the worn slot never cleared, adds that don't fit silently skipped, and the
    added outfits' lacking garments put into the inventory first."""
    sections = unpack_save(data)
    log = []
    for who, (adds, clears, places) in outfit_choice(choice).items():
        saved = sections[OUTFITS][who]
        if saved.get('problem'):
            raise SaveError('outfits_layout')
        clears = [slot for slot in clears if slot != saved.get('worn')]
        target = outfit_plan(saved['slots'], adds, clears, places)
        saved['slots'].update(target)
        added = [(record['outfit'], slot) for slot, record in target.items() if record]
        add_outfit_garments(sections, who, [outfit for outfit, _ in added])
        log.append({'what': 'outfits', 'label': f'Saved outfits added ({who})', 'character': who,
                    'outfits': [i for i, _ in added], 'slots': [slot for _, slot in added],
                    'cleared': [slot for slot, record in target.items() if record is None]})
    return pack_save(sections), log


def savedit_apply(data, edits, world_apply=attributes_apply):
    """Like savedit.apply: money first, then stats, then the saved outfits, then Completion, then the world edits."""
    log = []
    if edits.get('money'):
        data, money_log = money_patch(data, edits['money'])
        log = [*log, *money_log]
    if edits.get('stats'):
        data, stats_log = stats_apply(data, edits['stats'])
        log = [*log, *stats_log]
    if edits.get('outfits'):
        data, outfits_log = outfits_apply(data, edits['outfits'])
        log = [*log, *outfits_log]
    if edits.get('completion'):
        data, completion_log = completion_apply(data, edits['completion'])
        log = [*log, *completion_log]
    if edits.get('world'):
        data, world_log = world_apply(data, edits)
        log = [*log, *world_log]
    return data, log


# The stats section in the engine's layout (savedit.py): typed groups of four parallel columns (base-name index,
# qualifier index, owner index, value) and the three name tables of joaat hashes. The hashes and names are made up.
K_BASE, K_QUAL, K_OWNER, K_VAL = '$0x92f37a48', '$0x4d20ff5b', '$0x46be9d78', '$0x450ce2f0'
T_BASE, T_QUAL, T_OWNER = '$0x50983a95', '$0x592f1d24', '$0xe93457ea'
INT_GROUP, FLOAT_GROUP, BOOL_GROUP, MONEY_GROUP = '$0x085ee24c', '$0x0d49085d', '$0x77096582', '$0x97232209'
GROUP_TYPES = {INT_GROUP: 'int32', FLOAT_GROUP: 'float', BOOL_GROUP: 'bool', '$0x456ae73c': 'u8',
               MONEY_GROUP: 'int64'}
TYPE_RANGE = {'int32': (0, 2**31 - 1), 'int64': (0, 2**63 - 1), 'u8': (0, 127), 'float': (0.0, 1e12)}
BASE_HASHES = {'workouts': 0x1001, 'kills': 0x1002, 'distance_run': 0x1003, 'gadget_flag': 0x1004, 'checking': 0x1005,
               'unknown': 0x1006}
QUAL_HASHES = {'': 0x2000, 'pistol': 0x2001}
OWNER_HASHES = (0x3000, 0x3001, 0x3002, 0x3003)
OWNER_NAMES = {0x3000: 'total', 0x3001: 'lucia', 0x3002: 'jason'}
MISSION = 'Gone Fishing'
GAME_LABELS = {
    (0x1001, 0x2000, 0x3000): 'WORKOUTS COMPLETED',
    (0x1001, 0x2000, 0x3001): 'WORKOUTS COMPLETED (Lucia)',
    (0x1001, 0x2000, 0x3002): 'WORKOUTS COMPLETED (Jason)',
}
# (group, base, qualifier, owner, value). Workouts' total is Lucia's plus Jason's, so the engine keeps it in step.
STAT_ROWS = (
    (INT_GROUP, 'workouts', '', 0, 10), (INT_GROUP, 'workouts', '', 1, 4), (INT_GROUP, 'workouts', '', 2, 6),
    (INT_GROUP, 'kills', 'pistol', 1, 7), (INT_GROUP, 'unknown', '', 3, 3),
    (FLOAT_GROUP, 'distance_run', '', 1, 32.670002),
    (BOOL_GROUP, 'gadget_flag', '', 2, False),
    (MONEY_GROUP, 'checking', '', 1, 1200),
)
PROTECTED_BASES = (list(BASE_HASHES).index('checking'),)


def stats_payload(rows=STAT_ROWS):
    bases, quals = list(BASE_HASHES), list(QUAL_HASHES)
    payload = {T_BASE: {'$content': 'u32_array', '$data': list(BASE_HASHES.values())},
               T_QUAL: {'$content': 'u32_array', '$data': list(QUAL_HASHES.values())},
               T_OWNER: {'$content': 'u32_array', '$data': list(OWNER_HASHES)}}
    for group, base, qual, owner, value in rows:
        columns = payload.setdefault(group, {K_BASE: [], K_QUAL: [], K_OWNER: [], K_VAL: []})
        for column, item in ((K_BASE, bases.index(base)), (K_QUAL, quals.index(qual)), (K_OWNER, owner),
                             (K_VAL, value)):
            columns[column].append(item)
    return payload


def stats_fixture(rows=STAT_ROWS):
    sections = unpack_save(fixture())
    sections[STATS].update(stats_payload(rows))
    return pack_save(sections)


def table(value):
    return value.get('$data') or [] if isinstance(value, dict) else value or []


def savedit_section(data, key):
    """Like savedit.section: one section's JSON text, as the file stores it."""
    return json.dumps({CODE: {f'$0x{key:08x}': unpack_save(data)[key]}}, separators=(',', ':')).encode()


def stat_rows(sec_txt):
    """Like savedit.stat_rows: -> (groups, tables), from the section TEXT."""
    root = json.loads(sec_txt)[CODE][f'$0x{STATS:08x}']
    groups = {}
    for group, kind in GROUP_TYPES.items():
        columns = root.get(group)
        if not isinstance(columns, dict):
            continue
        base, qual, owner, value = (table(columns.get(key)) for key in (K_BASE, K_QUAL, K_OWNER, K_VAL))
        if not len(base) == len(qual) == len(owner) == len(value):
            raise ValueError('layout_changed')
        groups[group] = {'type': kind, 'base': base, 'qual': qual, 'owner': owner, 'value': value}
    tables = {name: table(root.get(key)) for name, key in (('base', T_BASE), ('qual', T_QUAL), ('owner', T_OWNER))}
    return groups, tables


def table_names(tables):
    """Like savedit.table_names: readable names for the three tables, None where unknown."""
    names = {value: key for key, value in BASE_HASHES.items() if key != 'unknown'}
    quals = {value: key for key, value in QUAL_HASHES.items() if key}
    owners = {0: 'Total', 1: 'Lucia', 2: 'Jason'}
    return {'base': [names.get(h) for h in tables['base']], 'qual': [quals.get(h) for h in tables['qual']],
            'owner': [owners.get(i) or OWNER_NAMES.get(h) for i, h in enumerate(tables['owner'])]}


def money_bases(names=None):
    """Like savedit.money_bases: the money rows' base indexes, found by name in this save's base table."""
    if names is None:
        return PROTECTED_BASES
    return tuple(index for index, value in enumerate(names) if value == BASE_HASHES['checking'])


def is_protected(group, base_index, bases=PROTECTED_BASES):
    return group == MONEY_GROUP and base_index in bases


def stat_value(kind, value):
    return round(float(value), 6) if kind == 'float' else value


def stat_same(kind, a, b):
    """Like savedit._same: floats within 1e-6 (relative above 1) are the same value."""
    if kind == 'float':
        return abs(float(a) - float(b)) <= max(1e-6, abs(float(b)) * 1e-6)
    return a == b


def stats_apply(data, changes):
    """Like savedit._apply_stats: refuses a stale row or a money row, skips a row sent with its current value, writes
    each new value, and keeps the game-wide total (owner 0) equal to Lucia's plus Jason's where it was before, logging
    that as stat_total."""
    sections = unpack_save(data)
    groups, _ = stat_rows(savedit_section(data, STATS))
    log = []
    edited = set()
    for change in changes:
        group, row = change['group'], int(change['row'])
        columns = groups.get(group)
        if not columns or not 0 <= row < len(columns['value']):
            raise ValueError('stale_item')
        if (columns['base'][row], columns['qual'][row], columns['owner'][row]) != (
                change['base'], change['qual'], change['owner']) or columns['value'][row] != change['value']:
            raise ValueError('stale_item')
        if is_protected(group, columns['base'][row], engine_bases(data)):
            raise ValueError('protected_stat')
        new_value = stat_value(columns['type'], change['newValue'])
        if stat_same(columns['type'], new_value, columns['value'][row]):
            continue  # like the engine: a row sent with its current value is not an edit
        sections[STATS][group][K_VAL][row] = new_value
        edited.add((group, row))
        log.append({'what': 'stat', 'group': group, 'row': row, 'from': change['value'], 'to': new_value})
    for group, columns in groups.items():
        rows = {(columns['base'][r], columns['qual'][r], columns['owner'][r]): r for r in range(len(columns['value']))}
        for (base, qual, owner), total_row in rows.items():
            parts = [rows.get((base, qual, who)) for who in (1, 2)]
            if (owner != 0 or None in parts or (group, total_row) in edited
                    or not any((group, part) in edited for part in parts)):
                continue
            was = columns['value']
            if was[total_row] != was[parts[0]] + was[parts[1]]:
                continue
            now = sections[STATS][group][K_VAL]
            total = now[parts[0]] + now[parts[1]]
            now[total_row] = total
            log.append({'what': 'stat_total', 'group': group, 'row': total_row, 'from': was[total_row], 'to': total})
    return pack_save(sections), log


def engine_bases(data):
    """The money bases savedit._apply_stats protects: found by name in the save's own base table."""
    _, tables = stat_rows(savedit_section(data, STATS))
    return money_bases(tables['base'])


# The longest autosave the game reads (savedit.AUTOSAVE_MAX); the fake's saves are far smaller.
AUTOSAVE_MAX = 2080000


def make_engine():
    parts = {PART_MODULES.get(part, part): SimpleNamespace(read=part_read(part))
             for part in COMPLETION_PARTS if part != 'challenges' and part not in NEW_PARTS}
    parts['activities2'] = SimpleNamespace(read=part_read('activities2'), UNLOCKS=ACTIVITY_UNLOCKS,
                                           UNLOCK_NAME=dict(ACTIVITY_UNLOCK_NAME))
    return SimpleNamespace(
        **parts,
        checklist=SimpleNamespace(read=checklist_read),
        challenges=SimpleNamespace(SEC=CHALLENGES, K_UNLOCK_IDS=IDS, K_UNLOCK_STATES=STATES, UNLOCKED=2,
                                   read=part_read('challenges'), read_cheats=cheats_read, apply_cheats=cheats_apply),
        featurelib=SimpleNamespace(STATS=STATS, CODE=CODE),
        growth=SimpleNamespace(MAX=100, SEC=PLAYER, CAPACITY=CAP_MAX, read=lambda data: stats_read(
            data, 'growth', 'capacities', lambda value: {'value': value, 'consistent': True})),
        levels=SimpleNamespace(LEVEL_MAX=LEVEL_MAX, CHAR_MAX=CHAR_MAX, read=levels_read),
        outfits=SimpleNamespace(read=outfits_read, apply=outfits_apply),
        money=SimpleNamespace(scan=money_scan, SEC_INV=MONEY, SEC_STAT=STATS, _load=money_load, _sec=money_section,
                              _inventory=money_inventory, _account=money_account),
        player=SimpleNamespace(METER_FULL=100, SKILL_MAX=99, PROFILE_MIN=-100.0, PROFILE_MAX=4.0,
                               profile_token=lambda v: f'{v:.6f}'.encode(), read=attributes_read),
        savedit=SimpleNamespace(apply=savedit_apply, COMPLETION_PARTS=COMPLETION_PARTS, GROUP_TYPES=GROUP_TYPES,
                                TYPE_RANGE=TYPE_RANGE, section=savedit_section, stat_rows=stat_rows,
                                table_names=table_names, is_protected=is_protected, money_bases=money_bases,
                                AUTOSAVE_FILE='sdimg_sce_sdmemory', AUTOSAVE_MAX=AUTOSAVE_MAX,
                                gamelabels=SimpleNamespace(GAME_LABELS=GAME_LABELS, QUALIFIER_LABELS={},
                                                           OWNER_LABELS={0x3003: MISSION})),
        world=SimpleNamespace(HEALTH_MAX=250, read=lambda data: {
            'health': unpack_save(data)[STATS].get('health', 45)
        }),
    )


class FakeEngineTest(unittest.TestCase):
    """A temporary folder with story.jsav from fixture(), and the CLI wired to the fake engine."""

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.path = Path(self.work.name)
        self.source = self.path / 'story.jsav'
        self.source.write_bytes(fixture())
        self.output = self.path / 'modified.jsav'
        self.engine = make_engine()
        loader = patch('save_lab.load_engine', return_value=contextlib.nullcontext(self.engine))
        loader.start()
        self.addCleanup(loader.stop)

    def run_cli(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = save_lab.main(['--engine', str(self.path), *map(str, args)])
        return status, stdout.getvalue(), stderr.getvalue()
