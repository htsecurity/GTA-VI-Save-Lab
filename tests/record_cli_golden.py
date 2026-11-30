"""Re-record tests/cli_golden.json: run every scenario in it against today's code and store the results.

Run it only when a CLI output changes on purpose (a new report key, a new default language), then review
`git diff tests/cli_golden.json` by hand: everything that changed must be explained by that change.

    python3 tests/record_cli_golden.py
"""

import json
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent
for directory in (TESTS.parent, TESTS):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

from test_core import GOLDEN, CliGoldenTest  # noqa: E402


def record():
    golden = json.loads(GOLDEN.read_text(encoding='utf-8'))
    case = CliGoldenTest('test_cli_matches_outputs_recorded_before_refactor')
    case.setUp()
    try:
        recorded = {name: {**scenario, **case.run_scenario(name, scenario)} for name, scenario in golden.items()}
    finally:
        case.doCleanups()
    GOLDEN.write_text(json.dumps(recorded, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return len(recorded)


if __name__ == '__main__':
    print(f'{record()} scenarios recorded in {GOLDEN}')
