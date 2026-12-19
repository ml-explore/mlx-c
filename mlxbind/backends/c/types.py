"""C type mapping: structured Type AST -> C ABI conventions.

Each entry says how a C++ Type (matched by canonical Type.sig()) is:

  - passed as a C parameter (may expand to two, e.g. pointer + length)
  - converted back to C++ for the call
  - returned via out-parameter(s)
  - assigned from the C++ result expression

Placeholders: {name} is the C parameter name, {value} is the C++ expression.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from ...manifest import Type


@dataclass(frozen=True)
class CType:
    keys: Tuple[str, ...]  # canonical Type.sig() strings this entry matches
    # parameter passing (empty = cannot be a parameter)
    param_decls: Tuple[str, ...] = ()
    to_cpp: Optional[str] = None
    # return passing (empty = cannot be a return type)
    return_decls: Tuple[str, ...] = ()
    assign: Optional[str] = None  # statement storing {value} into out-param {name}


def _handle(cname: str, *keys: str) -> CType:
    """Handle type: ctx pointer passed by value, converted with _get_/_set_."""
    return CType(
        keys=keys,
        param_decls=(f"const {cname} {{name}}",),
        to_cpp=f"{cname}_get_({{name}})",
        return_decls=(f"{cname}* {{name}}",),
        assign=f"{cname}_set_(*{{name}}, {{value}})",
    )


def _scalar(ctype: str, *keys: str) -> CType:
    return CType(
        keys=keys,
        param_decls=(f"{ctype} {{name}}",),
        to_cpp="{name}",
        return_decls=(f"{ctype}* {{name}}",),
        assign="*{name} = {value}",
    )


def _enum(ctype: str, *keys: str) -> CType:
    return CType(
        keys=keys,
        param_decls=(f"{ctype} {{name}}",),
        to_cpp=f"{ctype}_to_cpp({{name}})",
        return_decls=(f"{ctype}* {{name}}",),
        assign=f"*{{name}} = {ctype}_to_c({{value}})",
    )


def _raw_vector(elem: str, *keys: str) -> CType:
    """Contiguous C array + length passed as two parameters."""
    return CType(
        keys=keys,
        param_decls=(f"const {elem}* {{name}}", "size_t {name}_num"),
        to_cpp=f"std::vector<{elem}>({{name}}, {{name}} + {{name}}_num)",
    )


def _return_tuple(cnames: List[str], *keys: str) -> CType:
    """Tuple/pair return: one out-param per element, named {name}_0.."""
    n = len(cnames)
    decls = tuple(f"{c}* {{name}}_{i}" for i, c in enumerate(cnames))
    assign = (
        "{{ auto ["
        + ", ".join(f"tpl_{i}" for i in range(n))
        + "] = {value}; "
        + " ".join(f"{c}_set_(*{{name}}_{i}, tpl_{i});" for i, c in enumerate(cnames))
        + " }}"
    )
    return CType(keys=keys, return_decls=decls, assign=assign)


def _optional_ctx(cname: str, *keys: str) -> CType:
    """Optional handle: null ctx means nullopt."""
    return CType(
        keys=keys,
        param_decls=(f"const {cname} {{name}} /* may be null */",),
        to_cpp=f"({{name}}.ctx ? std::make_optional({cname}_get_({{name}})) : std::nullopt)",
    )


TABLE: List[CType] = [
    # -- handles --------------------------------------------------------------
    _handle("mlx_array", "array"),
    _handle("mlx_stream", "Stream", "StreamOrDevice"),
    _handle("mlx_vector_string", "vector<std::string>"),
    _handle("mlx_vector_array", "vector<array>"),
    _handle("mlx_map_string_to_array", "map<std::string, array>"),
    _handle("mlx_map_string_to_string", "map<std::string, std::string>"),
    _handle("mlx_node_namer", "NodeNamer"),
    _handle("mlx_closure", "fn<vector<array>(vector<array>)>"),
    _handle("mlx_closure_value_and_grad", "ValueAndGradFn"),
    _handle(
        "mlx_closure_custom",
        "fn<vector<array>(vector<array>, vector<array>, vector<array>)>",
    ),
    _handle("mlx_compile_cache", "CompileCacheWeakPtr"),
    # -- strings, io ----------------------------------------------------------
    CType(
        keys=("std::string",),
        param_decls=("const char* {name}",),
        to_cpp="std::string({name})",
        return_decls=("mlx_string* {name}",),
        assign="mlx_string_set_(*{name}, {value})",
    ),
    CType(
        keys=("std::shared_ptr<io::Reader>",),
        param_decls=("mlx_io_reader {name}",),
        to_cpp="mlx_io_reader_get_({name})",
    ),
    CType(
        keys=("std::shared_ptr<io::Writer>",),
        param_decls=("mlx_io_writer {name}",),
        to_cpp="mlx_io_writer_get_({name})",
    ),
    CType(
        keys=("std::ostream",),
        param_decls=("FILE* {name}",),
        to_cpp="CFileOutputStream::as_lvalue(CFileOutputStream({name}))",
    ),
    # -- enums ----------------------------------------------------------------
    _enum("mlx_dtype", "Dtype"),
    _enum("mlx_compile_mode", "CompileMode"),
    _enum("mlx_fft_norm", "FFTNorm"),
    # -- scalars --------------------------------------------------------------
    _scalar("int", "int"),
    _scalar("size_t", "size_t"),
    _scalar("float", "float"),
    _scalar("double", "double"),
    _scalar("bool", "bool"),
    _scalar("uint64_t", "uint64_t"),
    _scalar("uintptr_t", "uintptr_t", "std::uintptr_t"),
    # -- vectors --------------------------------------------------------------
    _raw_vector("int", "vector<int>"),
    _raw_vector("uint64_t", "vector<uint64_t>"),
    CType(
        keys=("Shape",),
        param_decls=("const int* {name}", "size_t {name}_num"),
        to_cpp="mlx::core::Shape({name}, {name} + {name}_num)",
    ),
    CType(
        keys=("Strides",),
        param_decls=("const int64_t* {name}", "size_t {name}_num"),
        to_cpp="mlx::core::Strides({name}, {name} + {name}_num)",
    ),
    CType(
        keys=("optional<vector<int>>",),
        param_decls=(
            "const int* {name} /* may be null */",
            "size_t {name}_num",
        ),
        to_cpp=(
            "({name} ? std::make_optional(std::vector<int>({name}, {name} + {name}_num))"
            " : std::nullopt)"
        ),
    ),
    # -- optionals ------------------------------------------------------------
    CType(
        keys=("optional<float>",),
        param_decls=("mlx_optional_float {name}",),
        to_cpp="({name}.has_value ? std::make_optional<float>({name}.value) : std::nullopt)",
    ),
    CType(
        keys=("optional<int>",),
        param_decls=("mlx_optional_int {name}",),
        to_cpp="({name}.has_value ? std::make_optional<int>({name}.value) : std::nullopt)",
    ),
    CType(
        keys=("optional<Dtype>",),
        param_decls=("mlx_optional_dtype {name}",),
        to_cpp=(
            "({name}.has_value ? std::make_optional<mlx::core::Dtype>"
            "(mlx_dtype_to_cpp({name}.value)) : std::nullopt)"
        ),
    ),
    _optional_ctx("mlx_array", "optional<array>"),
    _optional_ctx("mlx_distributed_group", "optional<Group>"),
    _optional_ctx(
        "mlx_closure_custom",
        "optional<fn<vector<array>(vector<array>, vector<array>, vector<array>)>>",
    ),
    _optional_ctx(
        "mlx_closure_custom_jvp",
        "optional<fn<vector<array>(vector<array>, vector<array>, vector<int>)>>",
    ),
    _optional_ctx(
        "mlx_closure_custom_vmap",
        "optional<fn<pair<vector<array>, vector<int>>(vector<array>, vector<int>)>>",
    ),
    # -- int aggregates -------------------------------------------------------
    CType(
        keys=("pair<int, int>",),
        param_decls=("int {name}_0", "int {name}_1"),
        to_cpp="std::make_pair({name}_0, {name}_1)",
        return_decls=("int* {name}_0", "int* {name}_1"),
        assign="std::tie(*{name}_0, *{name}_1) = {value}",
    ),
    CType(
        keys=("tuple<int, int, int>",),
        param_decls=("int {name}_0", "int {name}_1", "int {name}_2"),
        to_cpp="std::make_tuple({name}_0, {name}_1, {name}_2)",
    ),
    # -- tuple returns --------------------------------------------------------
    _return_tuple(["mlx_array", "mlx_array"], "pair<array, array>"),
    _return_tuple(
        ["mlx_vector_array", "mlx_vector_array"],
        "pair<vector<array>, vector<array>>",
    ),
    _return_tuple(
        ["mlx_map_string_to_array", "mlx_map_string_to_string"],
        "SafetensorsLoad",
    ),
    # -- void -----------------------------------------------------------------
    CType(keys=("void",), assign="{value}"),
]


MATCH: Dict[str, CType] = {}


def _build():
    for entry in TABLE:
        for k in entry.keys:
            if k in MATCH:
                raise RuntimeError(f"duplicate type key: {k}")
            MATCH[k] = entry


_build()


def lookup(t: Type) -> Optional[CType]:
    return MATCH.get(t.sig())
