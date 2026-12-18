"""C emitter: cpp_api.json -> mlx/c style headers and implementations.

Produces one <module>.h / <module>.cpp pair per module, plus a report
of what was bound, skipped, and why. The file shapes live in template
files under templates/ (module.h.tpl, impl.tpl, binding.h.tpl,
binding.cpp.tpl, enum.tpl, doc.tpl); this module applies the policy
tables and computes the template variables in a single pass. Output is
deterministic and run through clang-format.

Conventions of the emitted ABI:
  - Every function returns int (0 ok, 1 error, message via mlx_error).
  - Out-parameters come first, named res (res_0, res_1 for aggregates).
  - C++ exceptions stop at the boundary: caught, reported, converted.
  - Overloads flatten to suffixed symbols (mlx_all_axis, mlx_all_axes).
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

from ...manifest import Enum, Function, Module, Overload
from . import policy
from .stamp import stamp
from .types import CType, lookup

MANUAL_DIR = Path(__file__).parent / "manual"


def _snake(name: str) -> str:
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    name = re.sub(r"([a-z\d])([A-Z])", r"\1_\2", name)
    return name.lower()


def _enum_c_name(e: Enum) -> str:
    return "mlx_" + _snake(e.name)


def _enum_value_c_name(e: Enum, value: str) -> str:
    return "MLX_" + _snake(e.name).upper() + "_" + value.upper()


def _doc_body(doc: str) -> str:
    """Doxygen body lines: ' * text' per line, ' *' for blanks."""
    return "\n".join((" * " + line).rstrip() for line in doc.split("\n")) + "\n"


def _c_name(func: Function, suffix: str) -> str:
    base = policy.c_prefix(func.namespace) + "_" + func.name
    return base + ("_" + suffix if suffix else "")


def _manual_snippet(cname: str, ext: str) -> str:
    path = MANUAL_DIR / f"{cname}{ext}"
    if not path.exists():
        raise BindError(f"missing manual snippet: {path}")
    text = path.read_text()
    # drop exactly the final newline: the caller's join re-adds it,
    # so blank-line structure inside the snippet is preserved verbatim
    return text[:-1] if text.endswith("\n") else text


class BindError(Exception):
    pass


def _bind_overload(overload: Overload) -> Tuple[str, List[str], CType]:
    """Compute (c_params, to_cpp_args, return_entry) for one overload."""
    ret_entry = lookup(overload.ret)
    if ret_entry is None or ret_entry.assign is None:
        raise BindError(f"unsupported return type: {overload.ret.sig()}")
    params = [d.format(name="res") for d in ret_entry.return_decls]
    to_cpp_args = []
    for p in overload.params:
        pentry = lookup(p.type)
        if pentry is None or not pentry.param_decls or pentry.to_cpp is None:
            raise BindError(f"unsupported parameter type: {p.type.sig()}")
        name = p.name or "param"
        params.extend(d.format(name=name) for d in pentry.param_decls)
        to_cpp_args.append(pentry.to_cpp.format(name=name))
    return ", ".join(params) if params else "void", to_cpp_args, ret_entry


def emit_module(module: Module) -> Dict[str, str]:
    """Emit one module in a single pass; returns {filename: contents}."""
    report: Dict[str, list] = {
        "bound": [],
        "skipped": [],  # (c_name_candidates, reason)
        "manual": [],
        "defaulted_multi": [],  # multi-overload functions using longest-only default
    }
    decls: List[str] = []
    bodies: List[str] = []

    for func in sorted(module.functions, key=lambda f: f.name):
        key = policy.cpp_key(func)
        reason = policy.skip_reason(func)
        if reason:
            report["skipped"].append((key, reason))
            continue
        manual_mode = policy.MANUAL.get(key)
        if manual_mode is not None:
            cname = _c_name(func, "")
            report["manual"].append(cname)
            decls.append(_manual_snippet(cname, ".h"))
            bodies.append(_manual_snippet(cname, ".cpp"))
            if manual_mode == "replace":
                continue
        if policy.decisions_for(func) is None and len(func.overloads) > 1:
            report["defaulted_multi"].append(f"{key} ({len(func.overloads)} overloads)")
        for overload, suffix in policy.selected_overloads(func):
            c = _c_name(func, suffix)
            params_str, to_cpp_args, ret_entry = _bind_overload(overload)
            if overload.doc:
                decls.append(stamp("doc.tpl", body=_doc_body(overload.doc)))
            decls.append(stamp("binding.h.tpl", cname=c, params=params_str))
            call = f"{key}({', '.join(to_cpp_args)})"
            bodies.append(
                stamp(
                    "binding.cpp.tpl",
                    cname=c,
                    params=params_str,
                    body=ret_entry.assign.format(name="res", value=call),
                )
            )
            report["bound"].append(c)

    enums = "".join(
        stamp(
            "enum.tpl",
            cname=_enum_c_name(e),
            values=", ".join(_enum_value_c_name(e, v) for v in e.values),
        )
        + "\n\n"
        for e in module.enums
    )
    header = (
        stamp(
            "module.h.tpl",
            guard=f"MLX_{module.name.upper()}_H",
            group=module.name,
            doc=module.doc,
            enums=enums,
            decls="\n".join(decls),
        )
        + "\n"
    )

    # Include every header this module was extracted from, AFTER
    # private/mlx.h (some C++ headers like transforms_impl.h rely on
    # the umbrella preamble from mlx/mlx.h being in scope first).
    includes = [
        f'#include "mlx/c/{module.name}.h"',
        '#include "mlx/c/error.h"',
        '#include "mlx/c/private/mlx.h"',
        *(f'#include "{h}"' for h in module.headers),
    ]
    impl = (
        stamp(
            "impl.tpl",
            includes="\n".join(includes),
            # module files pack their functions with no blank lines,
            # unlike the family files
            blocks="\n".join(bodies),
        )
        + "\n"
    )

    return {
        f"{module.name}.h": header,
        f"{module.name}.cpp": impl,
        f"{module.name}.report.json": _report_json(report),
    }


def _report_json(report: dict) -> str:
    report = {k: (sorted(v) if isinstance(v, list) else v) for k, v in report.items()}
    return json.dumps(report, indent=2) + "\n"
