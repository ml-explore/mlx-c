"""C binding policy: lowering cpp_api.json -> C ABI symbols.

Everything here is data keyed uniformly by qualified C++ function name
("namespace::name", e.g. "mlx::core::roll", "mlx::core::linalg::norm").

Overload selection semantics:
  - OVERLOADS maps "namespace::name" to {suffix: param_signature},
    where "" = bind with no suffix, "suffix" = bind as mlx_<fn>_<suffix>,
    and param_signature is the comma-joined canonical Type.sig() of each
    parameter.
  - Matching by canonical parameter-type signature rather than list
    position means header reordering or extra C++ sugar overloads cannot
    silently swap which overload gets which C name.
  - A function with multiple overloads and no table entry binds only the
    first (longest) overload with no suffix, and is recorded under
    defaulted_multi in the module's report.json.
  - Every key and signature in every table is validated against
    cpp_api.json before generation; validate.py stops loudly on drift.
"""

from typing import Dict, List, Optional, Tuple

from ...manifest import Function, Overload

# The function modules this backend binds. The manifest also extracts
# the class-shaped headers (device, stream, array, ...) for enum and
# class metadata; their public C headers are hand-shaped APIs and stay
# ordinary committed source.
MODULES = [
    "ops",
    "random",
    "fft",
    "transforms",
    "io",
    "compile",
    "linalg",
    "transforms_impl",
    "fast",
    "metal",
    "cuda",
    "memory",
    "distributed",
    "graph_utils",
]


def cpp_key(func: Function) -> str:
    """Canonical qualified key used across all policy tables."""
    return f"{func.namespace}::{func.name}"


def c_prefix(namespace: str) -> str:
    """C++ namespace -> C symbol prefix.

    mlx::core -> mlx, mlx::core::fft -> mlx_fft, mlx::core::cu -> mlx_cuda.
    """
    parts = namespace.split("::")
    if parts[0] == "mlx" and len(parts) > 1 and parts[1] == "core":
        parts.pop(1)
        if len(parts) == 2 and parts[1] == "cu":
            parts[1] = "cuda"
    return "_".join(parts)


def overload_sig(overload: Overload) -> str:
    """Canonical parameter-type signature of one overload."""
    return ", ".join(p.type.sig() for p in overload.params)


# Overload decisions keyed by "namespace::name" -> {c_suffix: param_signature}.
# "" binds under the base C name; any other key binds under mlx_<fn>_<suffix>.
# Overloads not listed are skipped.
OVERLOADS: Dict[str, Dict[str, str]] = {
    "mlx::core::arange": {
        "": "double, double, double, Dtype, StreamOrDevice",
    },
    "mlx::core::eye": {
        "": "int, int, int, Dtype, StreamOrDevice",
    },
    "mlx::core::tri": {
        "": "int, int, int, Dtype, StreamOrDevice",
    },
    "mlx::core::flatten": {
        "": "array, int, int, StreamOrDevice",
    },
    "mlx::core::squeeze": {
        "axes": "array, vector<int>, StreamOrDevice",
        "axis": "array, int, StreamOrDevice",
        "": "array, StreamOrDevice",
    },
    "mlx::core::expand_dims": {
        "axes": "array, vector<int>, StreamOrDevice",
        "": "array, int, StreamOrDevice",
    },
    "mlx::core::slice": {
        "": "array, Shape, Shape, Shape, StreamOrDevice",
        "dynamic": "array, array, vector<int>, Shape, StreamOrDevice",
    },
    "mlx::core::slice_update": {
        "": "array, array, Shape, Shape, Shape, StreamOrDevice",
        "dynamic": "array, array, array, vector<int>, StreamOrDevice",
    },
    "mlx::core::split": {
        "": "array, int, int, StreamOrDevice",
        "sections": "array, Shape, int, StreamOrDevice",
    },
    "mlx::core::concatenate": {
        "axis": "vector<array>, int, StreamOrDevice",
        "": "vector<array>, StreamOrDevice",
    },
    "mlx::core::stack": {
        "axis": "vector<array>, int, StreamOrDevice",
        "": "vector<array>, StreamOrDevice",
    },
    "mlx::core::repeat": {
        "axis": "array, int, int, StreamOrDevice",
        "": "array, int, StreamOrDevice",
    },
    "mlx::core::transpose": {
        "axes": "array, vector<int>, StreamOrDevice",
        "": "array, StreamOrDevice",
    },
    "mlx::core::all": {
        "axes": "array, vector<int>, bool, StreamOrDevice",
        "axis": "array, int, bool, StreamOrDevice",
        "": "array, bool, StreamOrDevice",
    },
    "mlx::core::any": {
        "axes": "array, vector<int>, bool, StreamOrDevice",
        "axis": "array, int, bool, StreamOrDevice",
        "": "array, bool, StreamOrDevice",
    },
    "mlx::core::sum": {
        "axes": "array, vector<int>, bool, StreamOrDevice",
        "axis": "array, int, bool, StreamOrDevice",
        "": "array, bool, StreamOrDevice",
    },
    "mlx::core::mean": {
        "axes": "array, vector<int>, bool, StreamOrDevice",
        "axis": "array, int, bool, StreamOrDevice",
        "": "array, bool, StreamOrDevice",
    },
    "mlx::core::var": {
        "axes": "array, vector<int>, bool, int, StreamOrDevice",
        "axis": "array, int, bool, int, StreamOrDevice",
        "": "array, bool, int, StreamOrDevice",
    },
    "mlx::core::std": {
        "axes": "array, vector<int>, bool, int, StreamOrDevice",
        "axis": "array, int, bool, int, StreamOrDevice",
        "": "array, bool, int, StreamOrDevice",
    },
    "mlx::core::prod": {
        "axes": "array, vector<int>, bool, StreamOrDevice",
        "axis": "array, int, bool, StreamOrDevice",
        "": "array, bool, StreamOrDevice",
    },
    "mlx::core::max": {
        "axes": "array, vector<int>, bool, StreamOrDevice",
        "axis": "array, int, bool, StreamOrDevice",
        "": "array, bool, StreamOrDevice",
    },
    "mlx::core::min": {
        "axes": "array, vector<int>, bool, StreamOrDevice",
        "axis": "array, int, bool, StreamOrDevice",
        "": "array, bool, StreamOrDevice",
    },
    "mlx::core::argmax": {
        "axis": "array, int, bool, StreamOrDevice",
        "": "array, bool, StreamOrDevice",
    },
    "mlx::core::argmin": {
        "axis": "array, int, bool, StreamOrDevice",
        "": "array, bool, StreamOrDevice",
    },
    "mlx::core::load": {
        "reader": "std::shared_ptr<io::Reader>, StreamOrDevice",
        "": "std::string, StreamOrDevice",
    },
    "mlx::core::load_safetensors": {
        "reader": "std::shared_ptr<io::Reader>, StreamOrDevice",
        "": "std::string, StreamOrDevice",
    },
    "mlx::core::pad": {
        "": "array, vector<int>, Shape, Shape, array, std::string, StreamOrDevice",
        "symmetric": "array, int, array, std::string, StreamOrDevice",
    },
    "mlx::core::save": {
        "writer": "std::shared_ptr<io::Writer>, array",
        "": "std::string, array",
    },
    "mlx::core::save_safetensors": {
        "writer": "std::shared_ptr<io::Writer>, map<std::string, array>, map<std::string, std::string>",
        "": "std::string, map<std::string, array>, map<std::string, std::string>",
    },
    "mlx::core::gather": {
        "": "array, vector<array>, vector<int>, Shape, StreamOrDevice",
        "single": "array, array, int, Shape, StreamOrDevice",
    },
    "mlx::core::scatter": {
        "": "array, vector<array>, array, vector<int>, StreamOrDevice",
        "single": "array, array, array, int, StreamOrDevice",
    },
    "mlx::core::scatter_add": {
        "": "array, vector<array>, array, vector<int>, StreamOrDevice",
        "single": "array, array, array, int, StreamOrDevice",
    },
    "mlx::core::scatter_min": {
        "": "array, vector<array>, array, vector<int>, StreamOrDevice",
        "single": "array, array, array, int, StreamOrDevice",
    },
    "mlx::core::scatter_prod": {
        "": "array, vector<array>, array, vector<int>, StreamOrDevice",
        "single": "array, array, array, int, StreamOrDevice",
    },
    "mlx::core::scatter_max": {
        "": "array, vector<array>, array, vector<int>, StreamOrDevice",
        "single": "array, array, array, int, StreamOrDevice",
    },
    "mlx::core::argpartition": {
        "axis": "array, int, int, StreamOrDevice",
        "": "array, int, StreamOrDevice",
    },
    "mlx::core::partition": {
        "axis": "array, int, int, StreamOrDevice",
        "": "array, int, StreamOrDevice",
    },
    "mlx::core::argsort": {
        "axis": "array, int, StreamOrDevice",
        "": "array, StreamOrDevice",
    },
    "mlx::core::sort": {
        "axis": "array, int, StreamOrDevice",
        "": "array, StreamOrDevice",
    },
    "mlx::core::topk": {
        "axis": "array, int, int, StreamOrDevice",
        "": "array, int, StreamOrDevice",
    },
    "mlx::core::take": {
        "axis": "array, array, int, StreamOrDevice",
        "": "array, array, StreamOrDevice",
    },
    "mlx::core::roll": {
        "axis": "array, Shape, int, StreamOrDevice",
        "axes": "array, Shape, vector<int>, StreamOrDevice",
        "": "array, Shape, StreamOrDevice",
    },
    "mlx::core::logsumexp": {
        "axes": "array, vector<int>, bool, StreamOrDevice",
        "axis": "array, int, bool, StreamOrDevice",
        "": "array, bool, StreamOrDevice",
    },
    "mlx::core::softmax": {
        "axes": "array, vector<int>, bool, StreamOrDevice",
        "axis": "array, int, bool, StreamOrDevice",
        "": "array, bool, StreamOrDevice",
    },
    "mlx::core::tensordot": {
        "": "array, array, vector<int>, vector<int>, StreamOrDevice",
        "axis": "array, array, int, StreamOrDevice",
    },
    "mlx::core::array_equal": {
        "": "array, array, bool, StreamOrDevice",
    },
    "mlx::core::round": {
        "": "array, int, StreamOrDevice",
    },
    "mlx::core::trace": {
        "axes": "array, int, int, int, Dtype, StreamOrDevice",
        "": "array, StreamOrDevice",
    },
    "mlx::core::zeros_like": {
        "dtype": "array, Dtype, StreamOrDevice",
        "": "array, StreamOrDevice",
    },
    "mlx::core::ones_like": {
        "dtype": "array, Dtype, StreamOrDevice",
        "": "array, StreamOrDevice",
    },
    "mlx::core::count_nonzero": {
        "axis": "array, int, bool, StreamOrDevice",
        "axes": "array, vector<int>, bool, StreamOrDevice",
        "": "array, bool, StreamOrDevice",
    },
    "mlx::core::flip": {
        "axes": "array, vector<int>, StreamOrDevice",
        "axis": "array, int, StreamOrDevice",
        "": "array, StreamOrDevice",
    },
    "mlx::core::unstack": {
        "axis": "array, int, StreamOrDevice",
        "": "array, StreamOrDevice",
    },
    "mlx::core::median": {
        "axes": "array, vector<int>, bool, StreamOrDevice",
        "axis": "array, int, bool, StreamOrDevice",
        "": "array, bool, StreamOrDevice",
    },
    "mlx::core::logcumsumexp": {
        "axis": "array, int, bool, bool, StreamOrDevice",
        "": "array, bool, bool, StreamOrDevice",
    },
    "mlx::core::cumsum": {
        "axis": "array, int, bool, bool, optional<Dtype>, StreamOrDevice",
        "": "array, bool, bool, optional<Dtype>, StreamOrDevice",
    },
    "mlx::core::cumprod": {
        "axis": "array, int, bool, bool, optional<Dtype>, StreamOrDevice",
        "": "array, bool, bool, optional<Dtype>, StreamOrDevice",
    },
    "mlx::core::cummax": {
        "axis": "array, int, bool, bool, StreamOrDevice",
        "": "array, bool, bool, StreamOrDevice",
    },
    "mlx::core::cummin": {
        "axis": "array, int, bool, bool, StreamOrDevice",
        "": "array, bool, bool, StreamOrDevice",
    },
    "mlx::core::linspace": {
        "endpoint": "double, double, int, bool, Dtype, StreamOrDevice",
        "": "double, double, int, Dtype, StreamOrDevice",
    },
    "mlx::core::linalg::norm": {
        "": "array, double, optional<vector<int>>, bool, StreamOrDevice",
        "matrix": "array, std::string, optional<vector<int>>, bool, StreamOrDevice",
        "l2": "array, optional<vector<int>>, bool, StreamOrDevice",
    },
    "mlx::core::random::categorical": {
        "shape": "array, int, Shape, optional<array>, StreamOrDevice",
        "num_samples": "array, int, int, optional<array>, StreamOrDevice",
        "": "array, int, optional<array>, StreamOrDevice",
    },
    "mlx::core::random::permutation": {
        "": "array, int, optional<array>, StreamOrDevice",
        "arange": "int, optional<array>, StreamOrDevice",
    },
    "mlx::core::random::split": {
        "num": "array, int, StreamOrDevice",
        "": "array, StreamOrDevice",
    },
    "mlx::core::random::uniform": {
        "": "array, array, Shape, Dtype, optional<array>, StreamOrDevice",
    },
    "mlx::core::random::normal": {
        "broadcast": "Shape, Dtype, optional<array>, optional<array>, optional<array>, StreamOrDevice",
        "": "Shape, Dtype, float, float, optional<array>, StreamOrDevice",
    },
    "mlx::core::fast::rope": {
        "": "array, int, bool, optional<float>, float, int, optional<array>, StreamOrDevice",
        "dynamic": "array, int, bool, optional<float>, float, array, optional<array>, StreamOrDevice",
    },
}

# Functions never bound, with reasons. Keyed by "namespace::name".
SKIP: Dict[str, str] = {
    "mlx::core::grad": "takes std::function; transforms stay unbound",
    "mlx::core::vmap": "takes/returns std::function; transforms stay unbound",
    "mlx::core::minmax": "returns pair<array, array> variant; no C mapping",
    "mlx::core::einsum_path": "returns pair<vector<vector<int>>, std::string>; no C mapping",
    "mlx::core::fft::stft": "optional<bool> parameter; no C mapping yet",
    "mlx::core::fft::istft": "optional<bool> parameter; no C mapping yet",
    "mlx::core::metal::device_info": "returns the device-info map; not bound by the C API",
    "mlx::core::cu::device_info": "returns the device-info map; not bound by the C API",
    "mlx::core::fast::precompiled_cuda_kernel": "takes vector<Shape>/Dtype/ScalarArg; not bound by the C API",
    # distributed.h (extracted alongside ops.h for the Group class)
    "mlx::core::distributed::is_available": "bound by the hand-written distributed_group files, not the distributed function module",
    "mlx::core::distributed::init": "bound by the hand-written distributed_group files, not the distributed function module",
    "mlx::core::distributed::clear_backends": "bound by the hand-written distributed_group files, not the distributed function module",
}

# The detail namespace is internal; only these qualified names are bound.
DETAIL_ALLOWLIST = (
    "mlx::core::detail::compile",
    "mlx::core::detail::compile_cache",
    "mlx::core::detail::compile_clear_cache",
    "mlx::core::detail::compile_erase",
    "mlx::core::detail::vmap_replace",
    "mlx::core::detail::vmap_trace",
)

# Manual entries keyed by "namespace::name": checked-in snippet pair
# under manual/<c_name>.{h,cpp}. "replace" emits only the snippet;
# "prepend" emits the snippet then the standard binding.
MANUAL: Dict[str, str] = {
    "mlx::core::fast::metal_kernel": "replace",
    "mlx::core::fast::cuda_kernel": "replace",
    "mlx::core::load_gguf": "replace",
    "mlx::core::save_gguf": "replace",
    "mlx::core::export_to_dot": "prepend",
    "mlx::core::compile": "prepend",
}


def decisions_for(func: Function) -> Optional[Dict[str, str]]:
    """Per-overload decisions {suffix: param_signature}, or None for default."""
    return OVERLOADS.get(cpp_key(func))


def selected_overloads(func: Function) -> List[Tuple[Overload, str]]:
    """The (overload, suffix) pairs selected for one non-skipped function.

    Preserves func.overloads order (longest first, ties in header order).
    """
    decisions = decisions_for(func)
    if decisions is None:
        return [(func.overloads[0], "")]
    by_sig = {sig: suffix for suffix, sig in decisions.items()}
    return [
        (o, by_sig[overload_sig(o)])
        for o in func.overloads
        if overload_sig(o) in by_sig
    ]


def skip_reason(func: Function) -> Optional[str]:
    """Why this function is not bound at all, or None if it is a candidate."""
    key = cpp_key(func)
    if key in SKIP:
        return SKIP[key]
    if func.name.startswith("operator"):
        return "C++ operator"
    if func.namespace.endswith("::detail") or func.namespace == "detail":
        if key not in DETAIL_ALLOWLIST:
            return "internal detail"
    return None
