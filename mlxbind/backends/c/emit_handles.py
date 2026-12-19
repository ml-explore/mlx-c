"""Handle module emitter: families, value types, and enum mappers.

The C code lives in template files under templates/ — the file shapes
(family.h.tpl, impl.tpl, private.tpl, enums_private.h.tpl) as well as
the per-entry blocks (vector.h.tpl, ...). This module computes the
template variables from the tables in handles.py. The one piece of
real logic is the closure conversion lambda, built linearly by
_lambda_body: wrap the inputs, call, free, check, move the outputs
back — one statement list, no fragment interleaving.

Three families (vector, map, closure) get a public .h/.cpp pair plus
a private/ header each; the value types get private/ headers only —
their public headers in mlx/c/ are hand-written class-like APIs.
"""

from typing import Dict, List, Optional, Tuple

from ...manifest import Enum, Manifest
from .emit import BindError
from .handles import (
    CLOSURES,
    ENUM_MAPPERS,
    MAPS,
    PRIVATE_HEADERS,
    VECTORS,
    ClosureSpec,
    EnumMapper,
    MapSpec,
    VectorSpec,
)
from .stamp import stamp


def _includes(*headers: str) -> str:
    return "\n".join(f'#include "{h}"' for h in headers)


def _blocks(entries, tpl_name: str, ctx) -> str:
    return "\n\n".join(stamp(tpl_name, **ctx(e)) for e in entries)


def _private_header(
    base: str, blocks: List[str], mlx_include: str = "mlx/mlx.h"
) -> str:
    return (
        stamp(
            "private.tpl",
            guard=f"MLX_{base.upper()}_PRIVATE_H",
            module=base,
            mlx_include=mlx_include,
            blocks="\n\n".join(blocks),
        )
        + "\n"
    )


# ---------------------------------------------------------------------------
# vector family
# ---------------------------------------------------------------------------


def _vector_ctx(e: VectorSpec) -> dict:
    v = e.c_name
    cpp_vec = f"std::vector<{e.cpp_elem}>"
    val_cpp = e.push_expr.format(x="val")
    return {
        "name": e.name,
        "v": v,
        "cpp_vec": cpp_vec,
        "data_ptr": e.data_ptr,
        "value": e.value,
        "get_res": e.get_res,
        "push_data": e.push_expr.format(x="data[i]"),
        "push_value": e.push_expr.format(x="value"),
        "new_value_init": f"{{{val_cpp}}}",
        "set_value_expr": f"{cpp_vec}({{{val_cpp}}})",
        "get_assign": e.get_assign.format(at=f"{v}_get_(vec).at(index)"),
    }


def emit_vector_h() -> str:
    return (
        stamp(
            "family.h.tpl",
            guard="MLX_VECTOR_H",
            includes=_includes("mlx/c/array.h", "mlx/c/stream.h", "mlx/c/string.h"),
            group="mlx_vector",
            doc="Vectors",
            objects="MLX vector objects.",
            blocks=_blocks(VECTORS, "vector.h.tpl", _vector_ctx),
        )
        + "\n"
    )


def emit_vector_cpp() -> str:
    return (
        stamp(
            "impl.tpl",
            includes=_includes(
                "mlx/c/vector.h", "mlx/c/error.h", "mlx/c/private/mlx.h"
            ),
            blocks=_blocks(VECTORS, "vector.cpp.tpl", _vector_ctx),
        )
        + "\n"
    )


def emit_vector_private() -> str:
    blocks = [
        stamp("ctx_helpers.tpl", c=e.c_name, cpp=f"std::vector<{e.cpp_elem}>")
        for e in VECTORS
    ]
    return _private_header("vector", blocks)


# ---------------------------------------------------------------------------
# map family
# ---------------------------------------------------------------------------


def _map_ctx(e: MapSpec) -> dict:
    m = e.c_name
    it = f"{m}_iterator"
    return {
        "value_name": e.value_name,
        "m": m,
        "it": it,
        "map_cpp": f"std::unordered_map<std::string, {e.cpp_value}>",
        "c_value": e.c_value,
        "c_get_res": e.c_get_res,
        "insert_conv": e.insert_conv.format(v="value"),
        "get_assign": e.get_assign.format(second="search->second"),
        "iter_assign": e.get_assign.format(second=f"{it}_get_(it)->second"),
    }


def emit_map_h() -> str:
    return (
        stamp(
            "family.h.tpl",
            guard="MLX_MAP_H",
            includes=_includes("mlx/c/array.h", "mlx/c/string.h"),
            group="mlx_map",
            doc="Maps",
            objects="MLX map objects.",
            blocks=_blocks(MAPS, "map.h.tpl", _map_ctx),
        )
        + "\n"
    )


def emit_map_cpp() -> str:
    return (
        stamp(
            "impl.tpl",
            includes=_includes("mlx/c/map.h", "mlx/c/error.h", "mlx/c/private/mlx.h"),
            blocks=_blocks(MAPS, "map.cpp.tpl", _map_ctx),
        )
        + "\n"
    )


def emit_map_private() -> str:
    blocks = []
    for e in MAPS:
        ctx = _map_ctx(e)
        blocks.append(stamp("ctx_helpers.tpl", c=ctx["m"], cpp=ctx["map_cpp"]))
        blocks.append(
            stamp("ctx_set.tpl", c=ctx["it"], cpp=f"{ctx['map_cpp']}::iterator")
        )
        blocks.append(stamp("map_iterator.tpl", it=ctx["it"], map_cpp=ctx["map_cpp"]))
    return _private_header("map", blocks)


# ---------------------------------------------------------------------------
# closure family
# ---------------------------------------------------------------------------


def _ins(spec: ClosureSpec) -> List[Tuple[Optional[str], str]]:
    """Closure inputs as (handle_type_or_None, name), positionally
    indexed: input_0, input_1, ... A raw int-vector input is a
    pointer + length pair ({name}, {name}_num)."""
    return [
        (ins[7:] if ins.startswith("handle:") else None, f"input_{i}")
        for i, ins in enumerate(spec.ins)
    ]


def _fun_ptr(spec: ClosureSpec, payload: bool = False) -> str:
    """The C function-pointer type of _new_func[_payload]."""
    params = list(spec.outs)
    for h, name in _ins(spec):
        if h:
            params.append(f"const {h}")
        else:  # raw int vector: pointer + length
            params.append("const int*")
            params.append(f"size_t {name}_num")
    if payload:
        params.append("void*")
    return "int (*fun)(" + ", ".join(params) + ")"


def _apply_params(spec: ClosureSpec) -> str:
    """Parameter list of _apply: outs, cls, ins (with names)."""
    params = [f"{out} res_{i}" for i, out in enumerate(spec.outs)]
    params.append(f"{spec.c_name} cls")
    for h, name in _ins(spec):
        if h:
            params.append(f"const {h} {name}")
        else:
            params.append(f"const int* {name}")
            params.append(f"size_t {name}_num")
    return ", ".join(params)


def _apply_body(spec: ClosureSpec) -> str:
    call_args = [
        f"{h}_get_({name})" if h else f"std::vector<int>({name}, {name} + {name}_num)"
        for h, name in _ins(spec)
    ]
    call = f"{spec.c_name}_get_(cls)({', '.join(call_args)})"
    if len(spec.outs) == 1:
        return f"    {spec.outs[0][:-1]}_set_(*res_0, {call});"
    lines = ["    {", f"      auto [tpl_0, tpl_1] = {call};"]
    lines += [
        f"      {o[:-1]}_set_(*res_{i}, tpl_{i});" for i, o in enumerate(spec.outs)
    ]
    lines.append("    };")
    return "\n".join(lines)


def _lambda_body(spec: ClosureSpec, payload: bool) -> str:
    """The conversion lambda inside _new_func[_payload], as one linear
    block: wrap the C++ inputs in handles, call the C function pointer,
    free the inputs, propagate a non-zero status, move the outputs
    back. The payload variant captures the shared_ptr and passes it as
    the trailing argument."""
    assert len(spec.args_cpp) == len(spec.ins)
    c = spec.c_name
    ins = _ins(spec)
    outs = [(o[:-1], f"res_{i}") for i, o in enumerate(spec.outs)]
    lines = []
    for h, name in ins:
        if h:
            lines += [
                f"auto {name} = {h}_new_();",
                f"{h}_set_({name}, cpp_{name});",
            ]
        else:
            lines += [
                f"const int* {name} = cpp_{name}.data();",
                f"size_t {name}_num = cpp_{name}.size();",
            ]
    for h, name in outs:
        lines.append(f"auto {name} = {h}_new_();")
    args = [f"&{name}" for _, name in outs]
    for h, name in ins:
        args.append(name)
        if not h:
            args.append(f"{name}_num")
    if payload:
        args.append("cpp_payload.get()")
    lines.append(f"auto status = fun({', '.join(args)});")
    lines += [f"{h}_free({name});" for h, name in ins if h]
    lines.append("if (status) {")
    lines += [f"  {h}_free({name});" for h, name in outs]
    lines.append(f'  throw std::runtime_error("{c} returned a non-zero value");')
    lines.append("}")
    if len(outs) == 1:
        h, name = outs[0]
        lines += [
            f"auto cpp_res = {h}_get_({name});",
            f"{h}_free({name});",
        ]
    else:
        # every multi-output closure in the inventory returns a pair
        gets = ", ".join(f"{h}_get_({name})" for h, name in outs)
        lines.append(f"auto cpp_res = std::make_pair({gets});")
        lines += [f"{h}_free({name});" for h, name in outs]
    lines.append("return cpp_res;")
    return "\n".join(f"        {line}" for line in lines)


def _closure_ctx(spec: ClosureSpec) -> dict:
    c = spec.c_name
    unary_decl = ""
    unary_impl = ""
    if spec.unary:
        unary_decl = f"\n\n{c} {c}_new_unary(int (*fun)(mlx_array*, const mlx_array));"
        unary_impl = "\n\n" + stamp("closure.unary.tpl", c=c)
    return {
        "c": c,
        "fun_ptr": _fun_ptr(spec),
        "fun_ptr_payload": _fun_ptr(spec, payload=True),
        "lambda_params": ", ".join(
            f"{arg} cpp_input_{i}" for i, arg in enumerate(spec.args_cpp)
        ),
        "lambda_body": _lambda_body(spec, payload=False),
        "lambda_body_pl": _lambda_body(spec, payload=True),
        "apply_params": _apply_params(spec),
        "apply_body": _apply_body(spec),
        "unary_decl": unary_decl,
        "unary_impl": unary_impl,
    }


def emit_closure_h() -> str:
    return (
        stamp(
            "family.h.tpl",
            guard="MLX_CLOSURE_H",
            includes=_includes(
                "mlx/c/array.h",
                "mlx/c/map.h",
                "mlx/c/optional.h",
                "mlx/c/stream.h",
                "mlx/c/vector.h",
            ),
            group="mlx_closure",
            doc="Closures",
            objects="MLX closure objects.",
            blocks=_blocks(CLOSURES, "closure.h.tpl", _closure_ctx),
        )
        + "\n"
    )


def emit_closure_cpp() -> str:
    return (
        stamp(
            "impl.tpl",
            includes=_includes(
                "mlx/c/closure.h", "mlx/c/error.h", "mlx/c/private/mlx.h"
            ),
            blocks=_blocks(CLOSURES, "closure.cpp.tpl", _closure_ctx),
        )
        + "\n"
    )


def emit_closure_private() -> str:
    blocks = [
        stamp(
            "ctx_helpers.tpl",
            c=spec.c_name,
            cpp=f"std::function<{spec.ret_cpp}({', '.join(spec.args_cpp)})>",
        )
        for spec in CLOSURES
    ]
    return _private_header("closure", blocks)


# ---------------------------------------------------------------------------
# value types (private/ headers only)
# ---------------------------------------------------------------------------


def emit_value_private() -> Dict[str, str]:
    """The private/ headers of the value types: {filename: contents}."""
    out = {}
    for h in PRIVATE_HEADERS:
        blocks = []
        for t in h.types:
            if t.alias:
                blocks.append(stamp("using_alias.tpl", alias=t.alias, cpp=t.cpp))
            tpl = "ctx_helpers_nocopy.tpl" if t.no_copy else "ctx_helpers.tpl"
            blocks.append(stamp(tpl, c=t.c_name, cpp=t.alias or t.cpp))
        out[f"private/{h.file}.h"] = _private_header(
            h.header_base, blocks, mlx_include=h.mlx_include
        )
    return out


# ---------------------------------------------------------------------------
# enum mappers (private/enums.h)
# ---------------------------------------------------------------------------


def find_enum(manifest: Manifest, module_name: str, enum_path: str) -> Optional[Enum]:
    """Look up an enum in the manifest by module and name (or Class::Enum)."""
    mod = next((m for m in manifest.modules if m.name == module_name), None)
    if mod is None:
        return None
    if "::" in enum_path:
        cls_name, ename = enum_path.split("::", 1)
        cls = next((c for c in mod.classes if c.name == cls_name), None)
        if cls is None:
            return None
        return next((e for e in cls.enums if e.name == ename), None)
    return next((e for e in mod.enums if e.name == enum_path), None)


def _enum_mapper_block(spec: EnumMapper, enum: Enum) -> str:
    to_c_cases = []
    to_cpp_cases = []
    for v in enum.values:
        c_val = spec.c_prefix + v.rstrip("_").upper()
        to_c_cases.append(f"    case {spec.case_prefix}{v}:\n      return {c_val};")
        to_cpp_cases.append(f"    case {c_val}:\n      return {spec.val_prefix}{v};")
    return stamp(
        "enum_mapper.tpl",
        c_type=spec.c_type,
        cpp_type=spec.cpp_type,
        to_c_expr=spec.to_c_expr,
        to_c_cases="\n".join(to_c_cases),
        to_cpp_cases="\n".join(to_cpp_cases),
    )


def emit_enums_private(manifest: Manifest) -> str:
    blocks = []
    includes = sorted({m.c_header for m in ENUM_MAPPERS})
    for spec in ENUM_MAPPERS:
        enum = find_enum(manifest, spec.ir_module, spec.ir_enum)
        if enum is None:
            raise BindError(
                f"enum mapper {spec.c_type}: {spec.ir_module}::{spec.ir_enum} not in manifest"
            )
        blocks.append(_enum_mapper_block(spec, enum))
    return (
        stamp(
            "enums_private.h.tpl",
            includes=_includes(*includes),
            blocks="\n".join(blocks),
        )
        + "\n"
    )


# ---------------------------------------------------------------------------


def emit_handles(manifest: Manifest) -> Dict[str, str]:
    """All handle-module files: the three families, value-type private/
    headers, and private/enums.h ({filename: contents})."""
    return {
        "vector.h": emit_vector_h(),
        "vector.cpp": emit_vector_cpp(),
        "private/vector.h": emit_vector_private(),
        "map.h": emit_map_h(),
        "map.cpp": emit_map_cpp(),
        "private/map.h": emit_map_private(),
        "closure.h": emit_closure_h(),
        "closure.cpp": emit_closure_cpp(),
        "private/closure.h": emit_closure_private(),
        "private/enums.h": emit_enums_private(manifest),
        **emit_value_private(),
    }
