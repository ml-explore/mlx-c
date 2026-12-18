"""The C backend: cpp_api.json -> C headers and implementations."""

from pathlib import Path
from typing import Dict


class Backend:
    def emit(self, out_dir: Path, modules=None) -> Dict[str, str]:
        from .. import load_cpp_api
        from . import policy
        from .emit import emit_module
        from .emit_handles import emit_handles
        from .validate import validate

        ir = load_cpp_api()
        # generation-time validation: a policy that no longer matches
        # the snapshot stops the run before anything is written (this
        # is what fails regen_c)
        findings = validate(ir)
        if findings:
            raise SystemExit(
                "policy does not match the snapshot; generation stopped:\n  "
                + "\n  ".join(findings)
            )
        out = {}
        for module in ir.modules:
            if module.name not in policy.MODULES:
                continue
            if modules and module.name not in modules:
                continue
            out.update(emit_module(module))
        # handle modules and enum mappers
        if not modules or "handles" in modules:
            out.update(emit_handles(ir))
        if out:
            out_dir.mkdir(parents=True, exist_ok=True)
            for fname, contents in out.items():
                path = out_dir / fname
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(contents)
        return out
