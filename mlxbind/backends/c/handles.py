"""Handle family definitions and C ABI details.

Every handle is a one-field struct holding a ctx pointer to a heap C++
object; emit_handles.py stamps out the public .h/.cpp pairs (vector, map,
closure), the private/ ctx cast helpers (for the three families and
the twelve value types), and private/enums.h (generated from cpp_api.json).
"""

from dataclasses import dataclass
from typing import List, Optional

# -- vector -------------------------------------------------------------------


@dataclass(frozen=True)
class VectorSpec:
    """One element type of the vector family: mlx_vector_<name>."""

    name: str
    cpp_elem: str  # C++ element type
    data_ptr: str  # C data parameter type (pointer form)
    value: str  # C value parameter type
    get_res: str  # C out-parameter type of _get
    push_expr: str  # element expression for push_back/init ("{x}" placeholder)
    get_assign: str  # statement assigning _get's out-param ("{at}" = .at(index))

    @property
    def c_name(self) -> str:
        return f"mlx_vector_{self.name}"


VECTORS: List[VectorSpec] = [
    VectorSpec(
        name="array",
        cpp_elem="mlx::core::array",
        data_ptr="const mlx_array*",
        value="const mlx_array",
        get_res="mlx_array*",
        push_expr="mlx_array_get_({x})",
        get_assign="mlx_array_set_(*res, {at})",
    ),
    VectorSpec(
        name="vector_array",
        cpp_elem="std::vector<mlx::core::array>",
        data_ptr="const mlx_vector_array*",
        value="const mlx_vector_array",
        get_res="mlx_vector_array*",
        push_expr="mlx_vector_array_get_({x})",
        get_assign="mlx_vector_array_set_(*res, {at})",
    ),
    VectorSpec(
        name="int",
        cpp_elem="int",
        data_ptr="int*",
        value="int",
        get_res="int*",
        push_expr="{x}",
        get_assign="*res = {at}",
    ),
    VectorSpec(
        name="string",
        cpp_elem="std::string",
        data_ptr="const char**",
        value="const char*",
        get_res="char**",
        push_expr="{x}",
        get_assign="*res = {at}.data()",
    ),
    VectorSpec(
        name="stream",
        cpp_elem="mlx::core::Stream",
        data_ptr="const mlx_stream*",
        value="const mlx_stream",
        get_res="mlx_stream*",
        push_expr="mlx_stream_get_({x})",
        get_assign="mlx_stream_set_(*res, {at})",
    ),
]


# -- map ----------------------------------------------------------------------


@dataclass(frozen=True)
class MapSpec:
    """One string-keyed map specialization: mlx_map_string_to_<value_name>."""

    value_name: str
    cpp_value: str
    c_value: str  # C value parameter type
    c_get_res: str  # C out-parameter type of _get
    insert_conv: str  # C value -> C++ ("{v}" placeholder)
    get_assign: str  # statement assigning out-param ("{second}" placeholder)

    @property
    def c_name(self) -> str:
        return f"mlx_map_string_to_{self.value_name}"


MAPS: List[MapSpec] = [
    MapSpec(
        value_name="array",
        cpp_value="mlx::core::array",
        c_value="const mlx_array",
        c_get_res="mlx_array*",
        insert_conv="mlx_array_get_({v})",
        get_assign="mlx_array_set_(*value, {second})",
    ),
    MapSpec(
        value_name="string",
        cpp_value="std::string",
        c_value="const char*",
        c_get_res="const char**",
        insert_conv="std::string({v})",
        get_assign="*value = {second}.data()",
    ),
]


# -- closure ------------------------------------------------------------------


@dataclass(frozen=True)
class ClosureSpec:
    """One closure type: a C++ std::function signature behind mlx_<name>."""

    name: str
    ret_cpp: str  # C++ return type
    args_cpp: List[str]  # C++ argument types
    outs: List[str]  # C out-parameter types of fun/apply (handle pointers)
    # C input parameter types; "handle:<type>" passes a handle by value,
    # "raw_int" passes an int vector as pointer + length
    ins: List[str]
    unary: bool = False  # extra _new_unary constructor (mlx_closure only)

    @property
    def c_name(self) -> str:
        return f"mlx_{self.name}"


CLOSURES: List[ClosureSpec] = [
    ClosureSpec(
        name="closure",
        ret_cpp="std::vector<mlx::core::array>",
        args_cpp=["const std::vector<mlx::core::array>&"],
        outs=["mlx_vector_array*"],
        ins=["handle:mlx_vector_array"],
        unary=True,
    ),
    ClosureSpec(
        name="closure_kwargs",
        ret_cpp="std::vector<mlx::core::array>",
        args_cpp=[
            "const std::vector<mlx::core::array>&",
            "const std::unordered_map<std::string, mlx::core::array>&",
        ],
        outs=["mlx_vector_array*"],
        ins=["handle:mlx_vector_array", "handle:mlx_map_string_to_array"],
    ),
    ClosureSpec(
        name="closure_value_and_grad",
        ret_cpp="std::pair<std::vector<mlx::core::array>, std::vector<mlx::core::array>>",
        args_cpp=["const std::vector<mlx::core::array>&"],
        outs=["mlx_vector_array*", "mlx_vector_array*"],
        ins=["handle:mlx_vector_array"],
    ),
    ClosureSpec(
        name="closure_custom",
        ret_cpp="std::vector<mlx::core::array>",
        args_cpp=[
            "const std::vector<mlx::core::array>&",
            "const std::vector<mlx::core::array>&",
            "const std::vector<mlx::core::array>&",
        ],
        outs=["mlx_vector_array*"],
        ins=["handle:mlx_vector_array"] * 3,
    ),
    ClosureSpec(
        name="closure_custom_jvp",
        ret_cpp="std::vector<mlx::core::array>",
        args_cpp=[
            "const std::vector<mlx::core::array>&",
            "const std::vector<mlx::core::array>&",
            "const std::vector<int>&",
        ],
        outs=["mlx_vector_array*"],
        ins=["handle:mlx_vector_array", "handle:mlx_vector_array", "raw_int"],
    ),
    ClosureSpec(
        name="closure_custom_vmap",
        ret_cpp="std::pair<std::vector<mlx::core::array>, std::vector<int>>",
        args_cpp=[
            "const std::vector<mlx::core::array>&",
            "const std::vector<int>&",
        ],
        outs=["mlx_vector_array*", "mlx_vector_int*"],
        ins=["handle:mlx_vector_array", "raw_int"],
    ),
]


# -- value types (private/ headers only) --------------------------------------
# The value types themselves have no public surface here: their
# mlx/c/<name>.h headers are hand-written class-like APIs.


@dataclass(frozen=True)
class ValueType:
    """One opaque value type: mlx_<name>, wrapping a single C++ value."""

    name: str
    cpp: str  # wrapped C++ type
    # move-only helper shape (no copy ctor, set_ releases old value): a
    # binding convention for the heavier types, not a C++ property
    no_copy: bool = False
    alias: Optional[str] = None  # optional C++ using-alias emitted above helpers

    @property
    def c_name(self) -> str:
        return f"mlx_{self.name}"


@dataclass(frozen=True)
class PrivateHeader:
    """One private/<file>.h file carrying value-type ctx helpers."""

    file: str
    types: List[ValueType]
    base: Optional[str] = None  # guard & mlx/c/ include name (defaults to file)
    mlx_include: str = "mlx/mlx.h"

    @property
    def header_base(self) -> str:
        return self.base or self.file


PRIVATE_HEADERS: List[PrivateHeader] = [
    PrivateHeader("array", [ValueType("array", "mlx::core::array")]),
    PrivateHeader(
        "device",
        [
            ValueType("device", "mlx::core::Device"),
            ValueType(
                "device_info",
                "std::unordered_map<std::string, std::variant<std::string, size_t>>",
                alias="mlx_device_info_cpp",
            ),
        ],
    ),
    PrivateHeader(
        "stream",
        [
            ValueType("stream", "mlx::core::Stream"),
            ValueType("stream_thread_local", "mlx::core::ThreadLocalStream"),
        ],
    ),
    PrivateHeader("string", [ValueType("string", "std::string")]),
    PrivateHeader(
        "distributed_group",
        [ValueType("distributed_group", "mlx::core::distributed::Group")],
    ),
    PrivateHeader(
        "export",
        [
            ValueType("function_exporter", "mlx::core::FunctionExporter", no_copy=True),
            ValueType("imported_function", "mlx::core::ImportedFunction", no_copy=True),
        ],
    ),
    # the public mlx_io_gguf API lives in io_types.h, and the header
    # follows it (guard MLX_IO_TYPES_PRIVATE_H) even though the file
    # is named gguf.h
    PrivateHeader(
        "gguf",
        [ValueType("io_gguf", "mlx::core::GGUFLoad", no_copy=True)],
        base="io_types",
    ),
    PrivateHeader(
        "graph_utils",
        [ValueType("node_namer", "mlx::core::NodeNamer", no_copy=True)],
        mlx_include="mlx/graph_utils.h",
    ),
    PrivateHeader(
        "compile",
        [ValueType("compile_cache", "mlx::core::detail::CompileCacheWeakPtr")],
        mlx_include="mlx/compile_impl.h",
    ),
]


# -- enum mappers (private/enums.h) -------------------------------------------


@dataclass(frozen=True)
class EnumMapper:
    """One C <-> C++ enum conversion pair emitted into private/enums.h.

    Enum values come from cpp_api.json (so additions or reorders stay in sync
    with MLX headers); this table only records the C/C++ spelling.
    """

    ir_module: str  # module in cpp_api.json holding the enum
    ir_enum: str  # enum name, or "Class::Enum" for a nested enum
    c_header: str  # public C header declaring the C enum
    c_type: str  # e.g. "mlx_dtype"
    cpp_type: str  # e.g. "mlx::core::Dtype"
    c_prefix: str  # e.g. "MLX_" or "MLX_FFT_NORM_"
    cpp_case_prefix: Optional[str] = None  # defaults to f"{cpp_type}::"
    cpp_val_prefix: Optional[str] = None  # defaults to f"{cpp_type}::"
    to_c_expr: str = "type"  # switch expression in _to_c

    @property
    def case_prefix(self) -> str:
        return self.cpp_case_prefix or f"{self.cpp_type}::"

    @property
    def val_prefix(self) -> str:
        return self.cpp_val_prefix or f"{self.cpp_type}::"


ENUM_MAPPERS: List[EnumMapper] = [
    EnumMapper(
        ir_module="compile",
        ir_enum="CompileMode",
        c_header="mlx/c/compile.h",
        c_type="mlx_compile_mode",
        cpp_type="mlx::core::CompileMode",
        c_prefix="MLX_COMPILE_MODE_",
    ),
    EnumMapper(
        ir_module="array",
        ir_enum="Dtype::Val",
        c_header="mlx/c/array.h",
        c_type="mlx_dtype",
        cpp_type="mlx::core::Dtype",
        c_prefix="MLX_",
        cpp_case_prefix="mlx::core::Dtype::Val::",
        cpp_val_prefix="mlx::core::",
        to_c_expr="type.val()",
    ),
    EnumMapper(
        ir_module="device",
        ir_enum="Device::DeviceType",
        c_header="mlx/c/device.h",
        c_type="mlx_device_type",
        cpp_type="mlx::core::Device::DeviceType",
        c_prefix="MLX_",
    ),
    EnumMapper(
        ir_module="fft",
        ir_enum="FFTNorm",
        c_header="mlx/c/fft.h",
        c_type="mlx_fft_norm",
        cpp_type="mlx::core::fft::FFTNorm",
        c_prefix="MLX_FFT_NORM_",
    ),
]
