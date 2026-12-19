"""Command line: extract, emit.

Usage (from the repo root):

    python3 -m mlxbind extract
    python3 -m mlxbind emit <backend>

Artifacts:
    mlxbind/cpp_api.json     C++ API snapshot extracted from the MLX headers
    mlxbind/out/<backend>/   emitted output, one directory per backend

The commands are backend-agnostic. emit takes a backend by name and
hands it the output directory; which backends exist is discovered from
mlxbind/backends/ (the interface each one implements is documented
there). extract knows about sources, not targets.
"""

import argparse
from pathlib import Path

from .backends import CPP_API_JSON, PKG, REPO

DEFAULT_MLX_INCLUDE = REPO / "build/_deps/mlx-src"
OUT = PKG / "out"


def cmd_extract(args):
    from .extract_cpp import extract

    mlx_include = Path(args.mlx_include) if args.mlx_include else DEFAULT_MLX_INCLUDE
    ir = extract(mlx_include)
    ir.save(CPP_API_JSON)
    n_funcs = sum(len(f.overloads) for m in ir.modules for f in m.functions)
    print(
        f"extracted {len(ir.modules)} modules, {n_funcs} functions "
        f"(mlx {ir.meta.get('mlx_version', '?')}) -> cpp_api.json"
    )


def cmd_emit(args):
    from .backends import get

    backend = get(args.backend)
    out_dir = Path(args.out) if args.out else OUT / args.backend
    files = backend.emit(out_dir, modules=args.module or None)
    print(f"emitted {len(files)} files -> {out_dir}")
    _format(out_dir, files)
    if args.install:
        _install(Path(args.install), files, out_dir)


def _format(out_dir: Path, files: dict):
    """Format what was emitted. Generated code is formatted code; the
    formatters are the single source of formatting truth, so the
    templates only need to be readable, not typographically exact.

    .h/.cpp -> clang-format (the repo's .clang-format)
    .py     -> black
    """
    import shutil
    import subprocess

    c_targets = [str(out_dir / f) for f in files if f.endswith((".h", ".cpp"))]
    if c_targets:
        cf = (
            shutil.which("clang-format")
            or "/Library/Developer/CommandLineTools/usr/bin/clang-format"
        )
        if not Path(cf).exists():
            raise SystemExit("clang-format not found; cannot format emitted C sources")
        subprocess.run(
            [cf, "-style=file:" + str(REPO / ".clang-format"), "-i"] + c_targets,
            check=True,
        )


def _install(target: Path, files: dict, out_dir: Path):
    """Copy the generated .h/.cpp set into the target tree (e.g. mlx/c).

    Reports stay in the staging dir; only the sources the generator
    owns move, so an in-place regeneration never adds stray files.
    """
    import shutil

    count = 0
    for fname in files:
        if not fname.endswith((".h", ".cpp")):
            continue
        dst = target / fname
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(out_dir / fname, dst)
        count += 1
    print(f"installed {count} generated files into {target}")


def main():
    from .backends import names

    ap = argparse.ArgumentParser("mlxbind")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("extract", help="MLX sources -> cpp_api.json")
    p.add_argument("--mlx-include", default=None)
    p.set_defaults(fn=cmd_extract)

    p = sub.add_parser("emit", help="sources -> backend output")
    p.add_argument("backend", choices=names())
    p.add_argument("--out", default=None)
    p.add_argument(
        "--install",
        default=None,
        help="after emitting to staging, copy the generated .h/.cpp "
        "set into this directory (e.g. mlx/c)",
    )
    p.add_argument("--module", action="append")
    p.set_defaults(fn=cmd_emit)

    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
