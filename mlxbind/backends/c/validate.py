"""Generation-time validation: the C policy tables against cpp_api.json.

Runs as part of emit -- and therefore as part of the regen_c CMake
target. A policy that no longer matches the snapshot stops generation,
loudly, before anything is written. Everything here needs only the IR
and the tables, never the committed reference:

  stale-entries       a key in any table pointing at a function or enum
                      that does not exist
  signature-mismatch  an OVERLOADS signature that does not match a unique
                      overload (or two suffixes bound to the same signature)
  unmapped-enums      a top-level enum in a bound module with no entry in
                      ENUM_MAPPERS
  unsupported-types   a binding the type table cannot express and that
                      is not hand-bound -- the emitter could not honor
                      its own policy
"""

from collections import Counter
from typing import List

from ...manifest import Manifest
from . import policy
from .emit_handles import find_enum
from .handles import ENUM_MAPPERS
from .types import lookup


def validate(manifest: Manifest) -> List[str]:
    """The findings that must stop a generation; empty means go."""
    # only this backend's function modules; class-shaped modules
    # (device, stream, array, ...) carry enums/classes rather than
    # generated function modules
    bound_mods = [m for m in manifest.modules if m.name in policy.MODULES]
    funcs = [f for m in bound_mods for f in m.functions]
    by_key = {policy.cpp_key(f): f for m in manifest.modules for f in m.functions}

    stale: List[str] = []
    for key in policy.OVERLOADS:
        if key not in by_key:
            stale.append(f"OVERLOADS {key}")
    for key in policy.SKIP:
        if key not in by_key:
            stale.append(f"SKIP {key}")
    detail_keys = {policy.cpp_key(f) for f in funcs if "detail" in f.namespace}
    for key in policy.DETAIL_ALLOWLIST:
        if key not in detail_keys:
            stale.append(f"DETAIL_ALLOWLIST {key}")

    sig_errors: List[str] = []
    for key, decisions in policy.OVERLOADS.items():
        f = by_key.get(key)
        if f is None:
            continue
        counts = Counter(policy.overload_sig(o) for o in f.overloads)
        seen_sigs = {}
        for suffix, sig in decisions.items():
            label = suffix or "<base>"
            if sig in seen_sigs:
                sig_errors.append(
                    f"OVERLOADS {key}: suffixes {seen_sigs[sig]!r} and "
                    f"{label!r} map to the same signature ({sig})"
                )
            seen_sigs[sig] = label
            n = counts.get(sig, 0)
            if n == 0:
                sig_errors.append(
                    f"OVERLOADS {key} ({label}): signature ({sig}) "
                    f"not found; available: {sorted(counts)}"
                )
            elif n > 1:
                sig_errors.append(
                    f"OVERLOADS {key} ({label}): signature ({sig}) "
                    f"matches {n} overloads ambiguously"
                )

    enum_errors: List[str] = []
    mapped_enums = set()
    for spec in ENUM_MAPPERS:
        if find_enum(manifest, spec.ir_module, spec.ir_enum) is None:
            enum_errors.append(
                f"ENUM_MAPPERS {spec.c_type}: {spec.ir_module}::{spec.ir_enum} not in manifest"
            )
        else:
            mapped_enums.add((spec.ir_module, spec.ir_enum))
    for m in bound_mods:
        for e in m.enums:
            if (m.name, e.name) not in mapped_enums:
                enum_errors.append(
                    f"unmapped enum {m.name}::{e.name}: add an EnumMapper in handles.py"
                )

    bound_keys = set()
    unsupported: List[str] = []
    for f in funcs:
        if policy.skip_reason(f):
            continue
        key = policy.cpp_key(f)
        bound_keys.add(key)
        if policy.MANUAL.get(key) == "replace":
            continue  # hand-bound by design
        base = policy.c_prefix(f.namespace) + "_" + f.name
        for overload, suffix in policy.selected_overloads(f):
            cname = base + ("_" + suffix if suffix else "")
            entry = lookup(overload.ret)
            if entry is None or entry.assign is None:
                unsupported.append(f"{cname}: unmappable return {overload.ret.sig()}")
            for p in overload.params:
                pentry = lookup(p.type)
                if pentry is None or not pentry.param_decls or pentry.to_cpp is None:
                    unsupported.append(f"{cname}: unmappable param {p.type.sig()}")
                elif p.mut and p.type.sig() != "std::ostream":
                    unsupported.append(
                        f"{cname}: mutable reference param {p.name} ({p.type.sig()}&)"
                    )
    for key in policy.MANUAL:
        if key not in bound_keys:
            stale.append(f"MANUAL {key}")

    return sorted(stale + sig_errors + enum_errors + unsupported)
