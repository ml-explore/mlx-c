"""Module specs: which MLX headers map to which mlxbind module.

Shared by the extractor and every backend. This is the module grouping the
C frontend (mlx/c/) is organized around.
"""

from dataclasses import dataclass
from typing import List


@dataclass
class ModuleSpec:
    name: str  # mlxbind module name, e.g. "ops"
    headers: List[str]  # MLX headers (relative to the MLX include root)
    doc: str  # group docstring for the generated C header


MODULES: List[ModuleSpec] = [
    ModuleSpec("ops", ["mlx/ops.h", "mlx/einsum.h"], "Core array operations"),
    ModuleSpec("random", ["mlx/random.h"], "Random number operations"),
    ModuleSpec("fft", ["mlx/fft.h"], "FFT operations"),
    ModuleSpec("transforms", ["mlx/transforms.h"], "Transform operations"),
    ModuleSpec("io", ["mlx/io.h"], "IO operations"),
    ModuleSpec(
        "compile", ["mlx/compile.h", "mlx/compile_impl.h"], "Compilation operations"
    ),
    ModuleSpec("linalg", ["mlx/linalg.h"], "Linear algebra operations"),
    ModuleSpec(
        "transforms_impl",
        ["mlx/transforms_impl.h"],
        "Implementation detail operations",
    ),
    ModuleSpec("fast", ["mlx/fast.h"], "Fast custom operations"),
    ModuleSpec("metal", ["mlx/backend/metal/metal.h"], "Metal specific operations"),
    ModuleSpec("cuda", ["mlx/backend/cuda/cuda.h"], "Cuda specific operations"),
    ModuleSpec("memory", ["mlx/memory.h"], "Memory operations"),
    ModuleSpec(
        "distributed",
        ["mlx/distributed/ops.h", "mlx/distributed/distributed.h"],
        "Distributed collectives",
    ),
    ModuleSpec("graph_utils", ["mlx/graph_utils.h"], "Graph Utils"),
    ModuleSpec(
        "export",
        ["mlx/export.h", "mlx/export_impl.h"],
        "Function export/import",
    ),
    ModuleSpec("device", ["mlx/device.h"], "Device types and functions"),
    ModuleSpec("stream", ["mlx/stream.h"], "Stream types and functions"),
    ModuleSpec(
        "config",
        ["mlx/config.h"],
        "Process-wide configuration options",
    ),
    ModuleSpec(
        "array",
        ["mlx/array.h", "mlx/utils.h", "mlx/dtype.h"],
        "The array class, Dtype, finfo/iinfo, and array-adjacent utilities",
    ),
    ModuleSpec("version", ["mlx/version.h"], "MLX version"),
]
