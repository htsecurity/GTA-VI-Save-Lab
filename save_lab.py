"""Inspect and edit a copy of a decrypted GTA VI story save."""

import argparse
import hashlib
import json
import math
import os
import struct
import sys
import tempfile
from functools import partial
from pathlib import Path

from engine_loader import ENGINE_VERSION, load_engine
from lab_messages import DEFAULT_LANGUAGE, LANGUAGES, LabError, localize_argument_error, translate


PLAYERS = ('lucia', 'jason')
CHEAT_COUNT = 61
INPUT_LIMIT = 128 * 1024 * 1024
FLAG_OPTIONS = ('unlock_cheats', 'allow_before_ending', 'max_attributes', 'full_armour')
VALUE_OPTIONS = ('lucia_profile', 'jason_profile', 'health')


def read_file(path, limit):
    if not path.is_file():
        raise LabError('local_file')
    with path.open('rb') as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise LabError('file_size')
    return data


def parse_story(data, engine):
    if len(data) < 16 or data[:4] != b'JSAV':
        raise LabError('jsav_required')
    count = sum(struct.unpack_from('<II', data, 8))
    offset = 16 + count * 20
    if count == 0 or offset > len(data):
        raise LabError('invalid_sections')
    required = {engine.challenges.SEC, engine.featurelib.STATS, engine.growth.SEC}
    sections = set()
    arrays = []
    id_key = engine.challenges.K_UNLOCK_IDS
    state_key = engine.challenges.K_UNLOCK_STATES
    for index in range(count):
        section, _, _, start, size = struct.unpack_from('<IIIII', data, 16 + index * 20)
        stop = start + size
        if size == 0 or start < offset or stop > len(data):
            raise LabError('section_overlaps')
        offset = stop
        doc = json.loads(data[start:stop])
        wrapper = doc.get(engine.featurelib.CODE) if isinstance(doc, dict) else None
        section_data = wrapper.get(f'$0x{section:08x}') if isinstance(wrapper, dict) else None
        if not isinstance(section_data, dict):
            continue
        if section in required and section in sections:
            raise LabError('duplicate_section')
        sections.add(section)
        if id_key not in section_data and state_key not in section_data:
            continue
        ids = unlock_values(section_data.get(id_key), 'int_array', -(1 << 31), (1 << 32) - 1)
        states = unlock_values(section_data.get(state_key), 'char_array', 0, 255)
        if len(ids) != len(states):
            raise LabError('unlock_lengths')
        arrays.append((section, tuple(zip(ids, states))))
    if not required <= sections or not arrays:
        raise LabError('missing_sections')
    return tuple(arrays)


def unlock_values(value, content_type, minimum, maximum):
    if not isinstance(value, dict) or value.get('$content') != content_type:
        raise LabError('unlock_structure')
    values = value.get('$data', [])
    if not isinstance(values, list) or any(type(v) is not int or not minimum <= v <= maximum for v in values):
        raise LabError('unlock_range')
    return values


def call_engine(function, *args):
    try:
        return function(*args)
    except Exception as error:
        raise LabError('engine_process', error=error) from error


def read_cheats(data, engine):
    state = call_engine(engine.challenges.read_cheats, data)
    if state['problem'] or len(state['cheats']) != CHEAT_COUNT or not state['storyFlag']:
        raise LabError('cheat_structure')
    ids = [int(cheat['id'], 16) for cheat in state['cheats']]
    if len(set(ids)) != CHEAT_COUNT or int(state['storyFlag']['id'], 16) in ids:
        raise LabError('duplicate_cheats')
    return state


def inspect_story(data, engine, cheats, list_cheats=False):
    players = {
        character['key']: {'profile': character['profile'], 'skills': character['skills']}
        for character in call_engine(engine.player.read, data)['characters']
    }
    report = {
        'sha256': hashlib.sha256(data).hexdigest(),
        'bytes': len(data),
        'players': players,
        'capacities': call_engine(engine.growth.read, data),
        'levels': call_engine(engine.levels.read, data),
        'world': call_engine(engine.world.read, data),
        'cheats': {
            'unlocked': cheats['unlocked'],
            'known': CHEAT_COUNT,
            'completed_trackers': sum(c['trackerDone'] for c in cheats['cheats']),
            'before_ending': cheats['storyFlag']['set'],
        },
    }
    if list_cheats:
        report['cheats']['entries'] = [{k: row[k] for k in ('id', 'name', 'unlocked', 'condition') if k in row}
                                        for row in cheats['cheats']]
    return report


def read_options(args, engine):
    known = set(FLAG_OPTIONS + VALUE_OPTIONS + ('cheat',))
    settings = {}
    if args.config is not None:
        settings = json.loads(read_file(args.config, 32 * 1024))
        if not isinstance(settings, dict) or set(settings) - known:
            raise LabError('unknown_config')
    for option in known:
        value = getattr(args, option)
        if value is not None:
            settings[option] = value

    for name in FLAG_OPTIONS:
        if name in settings and type(settings[name]) is not bool:
            raise LabError('boolean_option', name=name)
    for name in VALUE_OPTIONS:
        if name not in settings:
            continue
        value = settings[name]
        low, high = (1, engine.world.HEALTH_MAX) if name == 'health' else (
            engine.player.PROFILE_MIN, engine.player.PROFILE_MAX,
        )
        if type(value) not in (float, int) or not low <= value <= high or not math.isfinite(value):
            raise LabError('range_option', name=name, low=low, high=high)
    picks = settings.get('cheat')
    if picks is not None and (not isinstance(picks, list) or not 1 <= len(picks) <= CHEAT_COUNT
                              or any(not isinstance(name, str) or not 1 <= len(name.strip()) <= 100 for name in picks)):
        raise LabError('cheat_count')
    if picks and settings.get('unlock_cheats'):
        raise LabError('cheat_conflict')
    if settings.get('allow_before_ending') and not (settings.get('unlock_cheats') or picks):
        raise LabError('before_ending_requires_cheats')
    if not any(settings.get(name) for name in ('unlock_cheats', 'cheat', 'max_attributes', 'full_armour')) and not (
        set(VALUE_OPTIONS) & settings.keys()
    ):
        raise LabError('no_edits')
    return settings


def build_world(data, settings, engine):
    edit = {}
    if settings.get('max_attributes'):
        edit['growth'] = {who: dict.fromkeys(engine.growth.CAPACITY, engine.growth.MAX) for who in PLAYERS}
        edit['levels'] = {who: dict(engine.levels.LEVEL_MAX) for who in PLAYERS}
        for who in PLAYERS:
            edit[who] = {'skills': engine.player.SKILL_MAX, 'meter': 'full'}
    for who in PLAYERS:
        option = f'{who}_profile'
        if option in settings:
            edit.setdefault(who, {})['profile'] = settings[option]
    if 'health' in settings:
        edit['health'] = settings['health']
    if settings.get('full_armour'):
        edit['armour'] = 'full'
        for who in call_engine(engine.player.read, data)['characters']:
            if who['vest']['state'] == 'can_add':
                edit.setdefault(who['key'], {})['vest'] = True
    return edit


def verify_world(data, edit, engine):
    if any(who in edit for who in PLAYERS):
        players = {p['key']: p for p in call_engine(engine.player.read, data)['characters']}
        for who in PLAYERS:
            wanted = edit.get(who, {})
            if 'profile' in wanted:
                target = float(engine.player.profile_token(wanted['profile']))
                if players[who]['profile'] != target:
                    raise LabError('profile_mismatch', who=who)
            if wanted.get('meter') == 'full' and players[who]['meter'] < engine.player.METER_FULL:
                raise LabError('incomplete_meter', who=who)
            if wanted.get('vest') and players[who]['vest']['state'] != 'worn':
                raise LabError('missing_vest', who=who)
            if 'skills' in wanted:
                actual = players[who]['skills']
                if not actual or min(actual) < wanted['skills']:
                    raise LabError('skill_mismatch', who=who)
    for module, name, column, flag in (
        (engine.growth, 'growth', 'capacities', 'consistent'),
        (engine.levels, 'levels', 'levels', 'stat'),
    ):
        if name not in edit:
            continue
        result = call_engine(module.read, data)
        if result['problem']:
            raise LabError('attribute_verification', name=name)
        actual = {character['key']: character[column] for character in result['characters']}
        for who, attrs in edit[name].items():
            for key, target in attrs.items():
                entry = actual[who][key]
                if entry['value'] != target or entry[flag] != (True if flag == 'consistent' else target):
                    raise LabError('attribute_mismatch', key=key, who=who)
    if 'health' in edit or 'armour' in edit:
        world = call_engine(engine.world.read, data)
        if 'health' in edit and not math.isclose(world['health'], edit['health'], abs_tol=0.000001):
            raise LabError('health_mismatch')
        if 'armour' in edit and world['armour'] < world['armourMax']:
            raise LabError('incomplete_armour')


def select_cheats(cheats, picks):
    by_name = {}
    for row in cheats['cheats']:
        by_name[row['id'].lower().removeprefix('0x')] = row['id']
        if 'name' in row:
            by_name[row['name'].casefold()] = row['id']
    chosen = []
    for pick in picks:
        key = pick.strip().casefold().removeprefix('0x')
        if key not in by_name:
            raise LabError('unknown_cheat', pick=pick)
        chosen.append(by_name[key])
    return list(dict.fromkeys(chosen))


def edit_story(data, original_unlocks, cheats, settings, engine):
    result = data
    log = []
    world = build_world(data, settings, engine)
    if world:
        result, log = call_engine(engine.savedit.apply, result, {'world': world})
        if parse_story(result, engine) != original_unlocks or read_cheats(result, engine) != cheats:
            raise LabError('character_changed_unlocks')
        verify_world(result, world, engine)

    if settings.get('unlock_cheats') or settings.get('cheat'):
        before_ending = settings.get('allow_before_ending', False)
        chosen = 'all' if settings.get('unlock_cheats') else select_cheats(cheats, settings['cheat'])
        result, cheat_log = call_engine(
            engine.challenges.apply_cheats, result, {'cheats': chosen, 'story_flag': before_ending},
        )
        log += cheat_log
        targeted_cheats = {cheat['id'] for cheat in cheats['cheats'] if chosen == 'all' or cheat['id'] in chosen}
        targets = {int(identifier, 16) for identifier in targeted_cheats}
        if before_ending:
            targets.add(int(cheats['storyFlag']['id'], 16))
        mask = engine.challenges.UNLOCKED
        expected = tuple(
            (section, tuple((key, state | mask if key & 0xffffffff in targets else state) for key, state in values))
            for section, values in original_unlocks
        )
        if parse_story(result, engine) != expected:
            raise LabError('unexpected_unlocks')
        after = read_cheats(result, engine)
        original_cheats = {row['id']: row for row in cheats['cheats']}
        for row in after['cheats']:
            if row['id'] in targeted_cheats:
                if not (row['unlocked'] and row['trackerDone']):
                    raise LabError('unlock_verification')
            elif row != original_cheats[row['id']]:
                raise LabError('unselected_cheat_changed')
        verify_world(result, world, engine)
    return result, log


def write_new_file(destination, data):
    if destination.exists() or destination.is_symlink():
        raise LabError('output_exists')
    parent = destination.parent.resolve(strict=True)
    fd, temporary = tempfile.mkstemp(prefix='.save-lab-', dir=parent)
    temporary = Path(temporary)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        # Publish completed bytes atomically. The link fails if another process
        # creates the output after the earlier existence check.
        try:
            os.link(temporary, parent / destination.name)
        except FileExistsError as error:
            raise LabError('output_exists') from error
        except OSError as error:
            raise LabError('output_filesystem') from error
    finally:
        temporary.unlink()


class LabHelpFormatter(argparse.HelpFormatter):
    def __init__(self, prog, usage_prefix):
        super().__init__(prog)
        self.usage_prefix = usage_prefix

    def add_usage(self, usage, actions, groups, prefix=None):
        super().add_usage(usage, actions, groups, self.usage_prefix if prefix is None else prefix)


class LabArgumentParser(argparse.ArgumentParser):
    def __init__(self, *, language, **kwargs):
        self.language = language
        localize = partial(translate, language)
        formatter = partial(LabHelpFormatter, usage_prefix=localize('help_usage'))
        super().__init__(formatter_class=formatter, add_help=False, **kwargs)
        self._positionals.title = localize('help_positionals')
        self._optionals.title = localize('help_options')
        self.add_argument('-h', '--help', action='help', help=localize('help_help'))
        self.add_argument('--lang', choices=LANGUAGES, default=argparse.SUPPRESS, help=localize('help_language'))

    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, f'{self.prog}: error: {localize_argument_error(self.language, message)}\n')

    def _get_option_tuples(self, option_string):
        # argparse handles exact matches separately. Keep --lang out of
        # abbreviation matching so existing prefixes like --l still work.
        matches = super()._get_option_tuples(option_string)
        return [match for match in matches if match[1] != '--lang']


def select_language(argv):
    # argparse handles and validates the option. This pass lets even early
    # help or error messages use the requested language.
    language = DEFAULT_LANGUAGE
    for index, argument in enumerate(argv):
        if argument == '--':
            break
        flag, equals, value = argument.partition('=')
        if flag == '--lang':
            if not equals and index + 1 < len(argv):
                value = argv[index + 1]
            if value in LANGUAGES:
                language = value
    return language


def parse_args(argv):
    argv = sys.argv[1:] if argv is None else list(argv)
    language = select_language(argv)
    localize = partial(translate, language)
    parser_class = partial(LabArgumentParser, language=language)
    parser = parser_class(description=localize('help_description'))
    parser.set_defaults(lang=DEFAULT_LANGUAGE)
    parser.add_argument('--engine', type=Path, required=True, help=localize('help_engine', version=ENGINE_VERSION))
    commands = parser.add_subparsers(dest='command', required=True, parser_class=parser_class)
    inspect = commands.add_parser('inspect', help=localize('help_inspect'))
    inspect.add_argument('source', type=Path, help=localize('help_source'))
    inspect.add_argument('--list-cheats', action='store_true', help=localize('help_list_cheats'))
    edit = commands.add_parser('edit', help=localize('help_edit'))
    edit.add_argument('source', type=Path, help=localize('help_source'))
    edit.add_argument('--output', type=Path, required=True, help=localize('help_output'))
    edit.add_argument('--config', type=Path, help=localize('help_config'))
    edit.add_argument('--unlock-cheats', action='store_true', default=None, help=localize('help_unlock_cheats'))
    edit.add_argument('--cheat', action='append', help=localize('help_cheat'))
    edit.add_argument('--full-armour', action='store_true', default=None, help=localize('help_full_armour'))
    edit.add_argument('--allow-before-ending', action='store_true', default=None, help=localize('help_before_ending'))
    edit.add_argument('--max-attributes', action='store_true', default=None, help=localize('help_max_attributes'))
    edit.add_argument('--lucia-profile', type=float, help=localize('help_lucia_profile'))
    edit.add_argument('--jason-profile', type=float, help=localize('help_jason_profile'))
    edit.add_argument('--health', type=float, help=localize('help_health'))
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    try:
        source = read_file(args.source, INPUT_LIMIT)
        with load_engine(args.engine) as engine:
            unlocks = parse_story(source, engine)
            cheats = read_cheats(source, engine)
            if args.command == 'inspect':
                report = inspect_story(source, engine, cheats, args.list_cheats)
            else:
                settings = read_options(args, engine)
                result, log = edit_story(source, unlocks, cheats, settings, engine)
                report = {
                    'input_sha256': hashlib.sha256(source).hexdigest(),
                    'output_sha256': hashlib.sha256(result).hexdigest(),
                    'changed': result != source,
                    'changes_logged': len(log),
                }
                write_new_file(args.output, result)
        print(json.dumps(report, indent=2, allow_nan=False))
    except (LabError, OSError, ImportError, ValueError, TypeError, KeyError, OverflowError) as error:
        message = error.localized(args.lang) if isinstance(error, LabError) else str(error)
        print(f'Error: {message}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
