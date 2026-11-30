"""Write engine-sha256.json for every engine module reachable by import from MAIN_MODULES.

Usage: python3 scripts/lock_engine.py <engine_dir>

<engine_dir> is the folder holding the modules (for example vendor/save-garage/engine). Imports are found by reading
the source (every `import` and `from ... import`, at any depth, including the ones inside functions); only names that
exist as <engine_dir>/<name>.py count. Hashes use the same CRLF->LF normalisation as engine_loader.
"""

import ast
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine_loader import LOCK, MAIN_MODULES  # noqa: E402


def read_module(engine_dir, name):
    return (Path(engine_dir) / f'{name}.py').read_bytes().replace(b'\r\n', b'\n')


def imported_names(source):
    names = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(alias.name.split('.')[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split('.')[0])
    return names


def reachable(engine_dir):
    engine_dir = Path(engine_dir)
    available = {path.stem for path in engine_dir.glob('*.py')}
    missing = set(MAIN_MODULES) - available
    if missing:
        raise FileNotFoundError(f'{engine_dir} lacks main modules: {", ".join(sorted(missing))}')
    found = set()
    pending = list(MAIN_MODULES)
    while pending:
        name = pending.pop()
        if name in found:
            continue
        found.add(name)
        pending.extend((imported_names(read_module(engine_dir, name)) & available) - found)
    return found


def lock(engine_dir):
    return {name: hashlib.sha256(read_module(engine_dir, name)).hexdigest() for name in sorted(reachable(engine_dir))}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    digests = lock(Path(argv[0]))
    LOCK.write_text(json.dumps(digests, indent=2) + '\n', encoding='utf-8')
    print(f'{LOCK.name}: {len(digests)} modules')
    return 0


if __name__ == '__main__':
    sys.exit(main())
