# The C backend

Emits the generated C ABI in `mlx/c` style from `cpp_api.json` plus the
backend's policy and handle tables: 47 `.h`/`.cpp` files (14 function
modules, 3 handle modules with their `private/` ctx helpers, 9
value-type private headers, and `private/enums.h`).

## What is generated

- **Function modules** (ops, fft, linalg, ...) wrap MLX C++ functions.
  `extract_cpp.py` snapshots the signatures into `cpp_api.json`, and `emit.py`
  stamps them out with the overload policy.
- **Handle modules** (vector, map, closure) provide the container and
  closure infrastructure those functions pass around. They are regular
  families declared in `handles.py`: 5 vector element types, 2 map
  combinations, 6 closure signatures, each carrying its wrapped C++
  type alongside its C ABI details (parameter types, conversion
  expressions, closure out/in shapes). `emit_handles.py` stamps each
  family into its `.h`/`.cpp` pair plus the `private/` header with the
  inline ctx cast helpers.
- **Value-type private headers** (`private/array.h`, `device.h`,
  `stream.h`, `string.h`, `distributed_group.h`, `export.h`, `gguf.h`,
  `graph_utils.h`, `compile.h`) carry the same ctx helpers for the
  twelve opaque value types (`mlx_array`, `mlx_device`,
  `mlx_device_info`, `mlx_stream`, `mlx_stream_thread_local`,
  `mlx_string`, `mlx_distributed_group`, `mlx_function_exporter`,
  `mlx_imported_function`, `mlx_io_gguf`, `mlx_node_namer`,
  `mlx_compile_cache`), declared in `PRIVATE_HEADERS` in `handles.py`
  (which types share a header — `gguf.h` is guarded as `io_types` after
  the public header its type belongs to — and the move-only helper
  shape for the no-copy types). `emit_handles.py` stamps them from the
  same ctx-helper templates.
- **Enum mappers** (`private/enums.h`) carry the `switch`-based
  `to_c`/`to_cpp` conversions for `mlx_compile_mode`, `mlx_dtype`,
  `mlx_device_type`, and `mlx_fft_norm`, generated from the enum values
  in `cpp_api.json` (`ENUM_MAPPERS` in `handles.py`). Because the cases come
  from the parsed C++ enums rather than positional arrays, added or
  reordered enumerators stay in sync with MLX headers.

The C code itself lives in template files (`templates/`), using
`$name` placeholders — literal braces need no escaping, so the
templates read as ordinary C. There are two kinds: file shapes
(`family.h.tpl`, `module.h.tpl`, `impl.tpl`, `private.tpl`,
`enums_private.h.tpl` — banner, guards, includes, the doxygen group)
and per-entry blocks (`vector.h.tpl`, `binding.cpp.tpl` with its
try/catch skeleton, `enum.tpl`, `enum_mapper.tpl`, ...). The emitters
(`emit.py`, `emit_handles.py`) compute the template variables and stamp
through `stamp.py`. The single piece of real logic left is the closure
lambda body, whose fragments (output declarations, input frees, ...)
vary with the ABI shape.

## What is deliberately not generated

The public class headers — `device`, `stream`, `string`, `version`,
`distributed_group`, `array`, and the `mlx.h` umbrella — are NOT
generated. They are hand-shaped C APIs: opaque handle structs,
new/free/set lifecycle rows, per-scalar-type expansions (`item_*` x 14,
`data_*` x 14, `new_*`/`set_*` x 7), and doc prose that exists in no
MLX header. A generator could only restate them as policy rows, so they
stay ordinary committed source (the IR still parses their headers for
nested enums such as `Dtype::Val` and `Device::DeviceType`). The same
reasoning keeps `error`, `export`, `half`, `io_types`, and `optional`
hand-written.

Two private headers also remain ordinary source files: `private/mlx.h`
is a short umbrella that includes the others, and `private/io.h` is a
one-off `CReader`/`CWriter` adapter bridging `mlx::core::io::Reader` to
a C vtable.

## Documentation

The C headers emit the C++ doxygen per overload (extracted with the
signature) as a `/** */` block above each declaration — faithful to the
source: the doc belongs to the exact overload bound, and functions MLX
does not document stay bare (no fallback to a different overload's
text). The manual `.h` snippets carry their docs by hand.

## Policy, and regenerating against a new MLX

The backend is default-driven: of 330 functions, 250 bind with zero
table data, and `policy.py` holds only the exceptions (67 overload
tables, 6 manual entries, 6 detail allowlist names, 12 recorded skips).
A version bump therefore costs roughly:

1. Save the current snapshot if you want a diff, then `extract` against
   the new headers:
   `cp mlxbind/cpp_api.json /tmp/old.json && python3 -m mlxbind extract`
   then `diff /tmp/old.json mlxbind/cpp_api.json`. The snapshot is not
   committed — the MLX tree is the source of truth, and `extract` is
   the first step of every workflow.
2. `emit c` — validation runs as part of emission and STOPS the run
   before anything is written when the policy does not match the
   snapshot (this is what fails the `regen_c` target):
   - `stale-entries`: a key in any table — `OVERLOADS`, `SKIP`,
     `MANUAL`, `DETAIL_ALLOWLIST`, `ENUM_MAPPERS` — pointing at a
     function or enum the extractor no longer sees. Fix or remove.
   - `signature-mismatch`: an `OVERLOADS` signature that no longer
     matches a unique overload (or two suffixes pointing to the same
     signature). Because entries key on parameter-type signatures
     rather than positions, header reordering or extra sugar overloads
     cannot silently swap which C symbol binds which overload.
   - `unmapped-enums`: a top-level enum in a bound module with no entry
     in `ENUM_MAPPERS`.
   - `unsupported-types`: a binding the type table cannot express and
     nothing hand-binds — the `types.py`/`manual/` TODO list.
3. `cmake --build build --target regen_c` + `git diff mlx/c` +
   `cmake --build build --target mlxc` — review the API delta and build
   the library. A new multi-overload arrival binds longest-only by the
   default rule and is recorded under `defaulted_multi` in
   `<module>.report.json`; whether it needs suffixes — and under what
   names — is the judgment to make, recorded as an `OVERLOADS` entry.
4. Touch tables only where validation or the diff says: `modules.py` for
   new modules, `types.py` for new types, `handles.py`/`emit_handles.py`
   for new handle families, `manual/` for new class-like APIs.

## Files

```
types.py            C++ type -> C ABI conventions (declarative)
policy.py           overload selection, suffix decisions, skips
handles.py          handle family, value-type, and enum-mapper definitions
emit.py             function module emitter (.h/.cpp)
emit_handles.py     handle, value-type, and enum-mapper emitter
validate.py         generation-time policy validation (runs in emit)
stamp.py            the template stamper shared by the emitters
templates/          the C code: file shapes and per-entry blocks
manual/             checked-in snippets for class-like APIs
```
