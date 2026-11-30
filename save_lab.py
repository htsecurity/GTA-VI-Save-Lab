"""Inspect and edit a copy of a decrypted GTA VI story save (command line over savelab.core)."""

import argparse
import hashlib
import json
import sys
from functools import partial
from pathlib import Path

from engine_loader import ENGINE_VERSION, default_engine_dir, load_engine
from savelab import core
from savelab.errors import LabError
from savelab.i18n import DEFAULT_LANGUAGE, LANGUAGES, localize_argument_error, translate
from savelab.service import NOT_A_STORY


CONFIG_LIMIT = 32 * 1024
FLAG_OPTIONS = ('unlock_cheats', 'allow_before_ending', 'max_attributes', 'full_armour')
VALUE_OPTIONS = ('lucia_profile', 'jason_profile', 'health')
# Where each command-line option or config key lives in a savelab plan. Plan errors name
# the option the user typed, so the messages stay as they were before the plan existed.
PLAN_PATHS = {
    'allow_before_ending': ('allowBeforeEnding',),
    'max_attributes': ('character', 'maxAttributes'),
    'full_armour': ('character', 'fullArmour'),
    'lucia_profile': ('character', 'profiles', 'lucia'),
    'jason_profile': ('character', 'profiles', 'jason'),
    'health': ('character', 'health'),
}
OPTION_NAMES = {'.'.join(path): option for option, path in PLAN_PATHS.items()}


def read_settings(args):
    known = set(FLAG_OPTIONS + VALUE_OPTIONS + ('cheat',))
    settings = {}
    if args.config is not None:
        settings = json.loads(core.read_file(args.config, CONFIG_LIMIT))
        if not isinstance(settings, dict) or set(settings) - known:
            raise LabError('unknown_config')
    for option in known:
        value = getattr(args, option)
        if value is not None:
            settings = {**settings, option: value}
    return settings


def with_value(tree, path, value):
    head, *rest = path
    return {**tree, head: with_value(tree.get(head, {}), rest, value) if rest else value}


def settings_to_plan(settings):
    if 'unlock_cheats' in settings and type(settings['unlock_cheats']) is not bool:
        raise LabError('boolean_option', name='unlock_cheats')
    plan = {}
    picks = settings.get('cheat')
    if picks is not None:
        # A config `cheat` must be a list (a plan's 'all' means every cheat); anything
        # else becomes an empty selection, which fails with the usual cheat_count error.
        plan['cheats'] = picks if isinstance(picks, list) else []
    elif settings.get('unlock_cheats'):
        plan['cheats'] = 'all'
    for option, path in PLAN_PATHS.items():
        if option in settings:
            plan = with_value(plan, path, settings[option])
    return plan


def read_plan(args, engine):
    settings = read_settings(args)
    try:
        plan = core.validate_plan(settings_to_plan(settings), engine)
    except LabError as error:
        option = OPTION_NAMES.get(error.values.get('name'))
        if option is None:
            raise
        raise LabError(error.message_id, **{**error.values, 'name': option}) from error
    if settings.get('cheat') and settings.get('unlock_cheats'):
        raise LabError('cheat_conflict')
    return plan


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
    parser.add_argument('--engine', type=Path, help=localize('help_engine', version=ENGINE_VERSION))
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


def open_story(path, engine):
    """core.open_story, with a file that can't be read or isn't a story save told as the editor service tells it."""
    try:
        return core.open_story(path, engine)
    except LabError:
        raise
    except OSError as error:
        raise LabError('input_unreadable') from error
    except NOT_A_STORY as error:
        raise LabError('jsav_required') from error


def write_new_file(destination, data):
    """core.write_new_file, with a folder that is missing or can't be written to told as the editor service tells it
    (not as the hidden temporary file the OS error names)."""
    try:
        core.write_new_file(destination, data)
    except OSError as error:
        raise LabError('output_folder') from error


def main(argv=None):
    args = parse_args(argv)
    try:
        with load_engine(args.engine or default_engine_dir()) as engine:
            story = open_story(args.source, engine)
            if args.command == 'inspect':
                report = core.inspect(story, engine, args.list_cheats)
            else:
                plan = read_plan(args, engine)
                result, log = core.apply(story, plan, engine)
                report = {
                    'input_sha256': story.sha256,
                    'output_sha256': hashlib.sha256(result).hexdigest(),
                    'changed': result != story.data,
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
