"""Load only verified source modules from a local Save Garage checkout."""

import contextlib
import hashlib
import importlib
import importlib.abc
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace


ENGINE_VERSION = '1.36.2'
MAIN_MODULES = ('challenges', 'featurelib', 'growth', 'levels', 'player', 'savedit', 'world')
LOCK = Path(__file__).with_name('engine-sha256.json')


class LabError(Exception):
    """A recoverable local CLI failure."""


class VerifiedModules(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def __init__(self, sources):
        self.sources = sources

    def find_spec(self, fullname, path=None, target=None):
        if fullname in self.sources:
            source, _ = self.sources[fullname]
            return importlib.util.spec_from_file_location(fullname, source, loader=self)
        return None

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        source, data = self.sources[module.__name__]
        exec(compile(data, str(source), 'exec', dont_inherit=True), module.__dict__)


@contextlib.contextmanager
def load_engine(checkout):
    directory = checkout.resolve() / 'engine'
    expected = json.loads(LOCK.read_text(encoding='utf-8'))
    sources = {}
    for name, digest in expected.items():
        source = directory / f'{name}.py'
        if not source.is_file():
            raise LabError(f'Falta {name}.py en el motor. Usa el código oficial v{ENGINE_VERSION}.')
        with source.open('rb') as stream:
            data = stream.read(8 * 1024 * 1024 + 1).replace(b'\r\n', b'\n')
        if hashlib.sha256(data).hexdigest() != digest:
            raise LabError(f'La huella de {name}.py no coincide con Save Garage v{ENGINE_VERSION}.')
        if name in sys.modules:
            raise LabError(f'El módulo {name} ya está cargado. Ejecuta el comando en un proceso nuevo.')
        sources[name] = (source, data)

    loader = VerifiedModules(sources)
    sys.meta_path.insert(0, loader)
    try:
        yield SimpleNamespace(**{name: importlib.import_module(name) for name in MAIN_MODULES})
    finally:
        sys.meta_path.remove(loader)
        for name in sources:
            if getattr(sys.modules.get(name), '__loader__', None) is loader:
                del sys.modules[name]
