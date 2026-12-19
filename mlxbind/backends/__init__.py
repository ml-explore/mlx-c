"""Backend registry: discovery, and the interface a backend implements.

A backend is a package under backends/ whose __init__ defines
`class Backend` with:

    emit(out_dir, modules=None) -> {relative_path: contents}
        Emit into out_dir, return what was written (paths relative to
        out_dir). The backend loads its own inputs -- each one knows
        which snapshot it binds (cpp_api.json, the committed
        mlx/c tree) and where they live; the CLI hands it
        nothing but the output directory.

The registry is discovered from the directories: adding a backend is
adding a package, removing one is deleting it. Nothing outside
backends/<name>/ names a specific backend, so each ships alone.

The snapshot locations live here because they are facts about this
repo, not about any backend.
"""

import importlib
import sys
from pathlib import Path

_PKG = Path(__file__).resolve().parent
PKG = _PKG.parent  # mlxbind/
REPO = PKG.parent
CPP_API_JSON = PKG / "cpp_api.json"


def names():
    return sorted(
        p.name for p in _PKG.iterdir() if p.is_dir() and (p / "__init__.py").is_file()
    )


def get(name: str):
    if name not in names():
        sys.exit(f"no such backend: {name} (have: {', '.join(names())})")
    mod = importlib.import_module(f".{name}", __name__)
    return mod.Backend()


def load_cpp_api():
    """The C++ API snapshot, or the error that names the fix."""
    from ..manifest import Manifest

    if not CPP_API_JSON.exists():
        sys.exit("no cpp_api.json; run extract first")
    return Manifest.load(CPP_API_JSON)
