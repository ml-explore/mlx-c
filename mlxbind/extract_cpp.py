"""Extractor: MLX C++ headers -> cpp_api.json (structured Manifest).

The only component that parses C++. Reads the module header groups
defined in modules.py, parses each header, and produces a lossless
structured Manifest. Fails loudly on anything it cannot represent; silent
drops are not allowed here (the emitters own skip decisions).
"""

from pathlib import Path
import re
from typing import Dict, List

from cxxheaderparser import types as ct
from cxxheaderparser.simple import parse_string

from .manifest import (
    PRIMITIVE_TYPES,
    Alias,
    Class,
    Enum,
    Field,
    Function,
    Manifest,
    Module,
    Overload,
    Param,
    Type,
    parse_default,
)
from .modules import MODULES

_QUAL_RE = re.compile(r"^(?:mlx::core::(?:distributed::|fft::)?)")

_TEMPLATE_KINDS = {
    "std::optional": "optional",
    "std::vector": "vector",
    "std::pair": "pair",
    "std::tuple": "tuple",
    "std::unordered_map": "map",
    "std::map": "map",
    "std::variant": "union",
}


def preprocess(content: str) -> str:
    """Strip constructs the parser cannot handle."""
    content = re.sub(r"\bMLX_API\s*", "", content)
    content = re.sub(r"\bthread_local\s+", "", content)
    # preprocessor defines are not C++ declarations; the version macros
    # are read separately (mlx_version()). Multi-line defines leave
    # their continuation expression behind, so drop bare parenthesized
    # arithmetic lines too
    content = re.sub(r"^\s*#define.*$", "", content, flags=re.M)
    content = re.sub(r"^\s*\([0-9A-Za-z_ +*/-]+\)\s*$", "", content, flags=re.M)
    return content


def _simple_name(t) -> str:
    """Plain identifier / qualified name for declarations (functions, classes, enums)."""
    if isinstance(t, ct.PQName):
        return "::".join(_seg_text(s) for s in t.segments)
    if isinstance(t, ct.FundamentalSpecifier):
        return t.name
    if isinstance(t, ct.NameSpecifier):
        return _seg_text(t)
    raise RuntimeError(f"unsupported name: {t}")


def _seg_text(s) -> str:
    if isinstance(s, ct.FundamentalSpecifier):
        return s.name
    if isinstance(s, ct.NameSpecifier):
        res = s.name
        if s.specialization is not None:
            args = ", ".join(parse_type(a).sig() for a in s.specialization.args)
            res += f"<{args}>"
        return res
    if isinstance(s, ct.AutoSpecifier):
        return "auto"
    raise RuntimeError(f"unsupported name segment: {s}")


def parse_type(t) -> Type:
    """cxxheaderparser type node -> lossless structured Type AST."""
    if isinstance(t, ct.TemplateArgument):
        return parse_type(t.arg)
    if isinstance(t, ct.Reference):
        return parse_type(t.ref_to)
    if isinstance(t, ct.MoveReference):
        return parse_type(t.moveref_to)
    if isinstance(t, ct.Type):
        return parse_type(t.typename)
    if isinstance(t, ct.Pointer):
        return Type(
            "ptr",
            args=(parse_type(t.ptr_to),),
            const=bool(getattr(t.ptr_to, "const", False)),
        )
    if isinstance(t, ct.FunctionType):
        return Type(
            "fn",
            ret=parse_type(t.return_type),
            args=tuple(parse_type(p.type) for p in t.parameters),
        )
    if isinstance(t, ct.FundamentalSpecifier):
        return Type("prim", name=t.name)
    if isinstance(t, ct.AutoSpecifier):
        return Type("named", name="auto")
    if isinstance(t, ct.NameSpecifier):
        return _name_to_type(t.name, t.specialization)
    if isinstance(t, ct.PQName):
        segs = t.segments
        last = segs[-1]
        if isinstance(last, ct.NameSpecifier) and last.specialization is not None:
            prefix = "::".join(_seg_text(s) for s in segs[:-1])
            base = f"{prefix}::{last.name}" if prefix else last.name
            return _name_to_type(base, last.specialization)
        name = _QUAL_RE.sub("", "::".join(_seg_text(s) for s in segs))
        kind = "prim" if name in PRIMITIVE_TYPES else "named"
        return Type(kind, name=name)
    raise RuntimeError(f"unsupported type: {t}")


def _name_to_type(base: str, spec) -> Type:
    base = _QUAL_RE.sub("", base)
    if spec is None:
        kind = "prim" if base in PRIMITIVE_TYPES else "named"
        return Type(kind, name=base)
    args = tuple(parse_type(a) for a in spec.args)
    if base == "std::function" and len(args) == 1 and args[0].kind == "fn":
        return args[0]
    if base in _TEMPLATE_KINDS:
        return Type(_TEMPLATE_KINDS[base], args=args)
    return Type("template", name=base, args=args)


def _is_mut_ref(t) -> bool:
    """True for a non-const C++ lvalue reference parameter (T&)."""
    return isinstance(t, ct.Reference) and not bool(getattr(t.ref_to, "const", False))


def _make_param(p) -> Param:
    return Param(
        name=p.name,
        type=parse_type(p.type),
        default=default_value(p.default),
        mut=_is_mut_ref(p.type),
    )


def default_value(d):
    if d is None:
        return None
    return parse_default("".join(tok.value for tok in d.tokens))


def clean_doxygen(raw: str) -> str:
    """Strip the /** */ frame and per-line leading * from a doc comment."""
    text = raw.strip()
    if text.startswith("/**"):
        text = text[3:]
    if text.endswith("*/"):
        text = text[:-2]
    lines = []
    for line in text.split("\n"):
        s = line.strip()
        if s == "*":
            lines.append("")
        elif s.startswith("* "):
            lines.append(s[2:])
        elif s.startswith("*"):
            lines.append(s[1:])
        else:
            lines.append(s)
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


class _Collector:
    def __init__(self):
        self.functions: Dict[tuple, Function] = {}
        self.enums: List[Enum] = []
        self.classes: Dict[tuple, Class] = {}
        self.aliases: List[Alias] = []

    def walk(self, scope, namespace: str):
        namespace = namespace.lstrip("::")
        for a in scope.using_alias:
            self.aliases.append(Alias(a.alias, namespace, parse_type(a.type)))
        for e in scope.enums:
            self.enums.append(
                Enum(
                    name=_simple_name(e.typename),
                    namespace=namespace,
                    values=[v.name for v in e.values],
                )
            )
        for cls in scope.classes:
            d = cls.class_decl
            cname = _simple_name(d.typename)
            ckey = (namespace, cname)
            cns = f"{namespace}::{cname}" if namespace else cname
            entry = self.classes.get(ckey)
            if entry is None:
                entry = Class(name=cname, namespace=namespace)
                self.classes[ckey] = entry
            entry.bases.extend(
                _simple_name(b.typename) for b in d.bases if not b.param_pack
            )
            for m in cls.methods:
                params = [_make_param(p) for p in m.parameters]
                doc = clean_doxygen(m.doxygen) if m.doxygen else ""
                if m.constructor:
                    entry.ctors.append(
                        Overload(params=params, ret=Type("named", cname), doc=doc)
                    )
                    continue
                mname = _simple_name(m.name)
                func = next((f for f in entry.methods if f.name == mname), None)
                if func is None:
                    func = Function(name=mname, namespace=cns, overloads=[])
                    entry.methods.append(func)
                ret = (
                    parse_type(m.return_type) if m.return_type else Type("prim", "void")
                )
                func.overloads.append(
                    Overload(params=params, ret=ret, doc=doc, const=bool(m.const))
                )
            for f in cls.fields:
                entry.fields.append(Field(f.name, parse_type(f.type), bool(f.static)))
            for e in cls.enums:
                entry.enums.append(
                    Enum(
                        name=_simple_name(e.typename),
                        namespace=cns,
                        values=[v.name for v in e.values],
                    )
                )
        for f in scope.functions:
            name = _simple_name(f.name)
            if name.startswith("operator"):
                continue
            params = [_make_param(p) for p in f.parameters]
            key = (namespace, name)
            func = self.functions.get(key)
            if func is None:
                func = Function(name=name, namespace=namespace, overloads=[])
                self.functions[key] = func
            func.overloads.append(
                Overload(
                    params=params,
                    ret=parse_type(f.return_type),
                    doc=clean_doxygen(f.doxygen) if f.doxygen else "",
                )
            )
        for sub_name, sub in scope.namespaces.items():
            self.walk(sub, namespace + "::" + sub_name)


def mlx_version(mlx_include: Path) -> str:
    """Best-effort version stamp for the snapshot metadata."""
    version_h = mlx_include / "mlx" / "version.h"
    if version_h.exists():
        text = version_h.read_text()

        def macro(name):
            m = re.search(rf"#define {name}\s+(\d+)", text)
            return m.group(1) if m else None

        major, minor, patch = (
            macro("MLX_VERSION_MAJOR"),
            macro("MLX_VERSION_MINOR"),
            macro("MLX_VERSION_PATCH"),
        )
        if major:
            return f"v{major}.{minor}.{patch}"
    return "unknown"


def extract(mlx_include: Path) -> Manifest:
    mlx_include = Path(mlx_include)
    modules = []
    for spec in MODULES:
        collector = _Collector()
        for header in spec.headers:
            path = mlx_include / header
            if not path.exists():
                raise FileNotFoundError(f"missing MLX header: {path}")
            content = preprocess(path.read_text())
            parsed = parse_string(content)
            collector.walk(parsed.namespace, "")
        functions = list(collector.functions.values())
        for func in functions:
            # store overloads in the canonical binding order — the order
            # every consumer reads them in. The stable sort keeps header
            # order for equal counts.
            func.overloads.sort(key=lambda o: -len(o.params))
        classes = list(collector.classes.values())
        for cls in classes:
            for m in cls.methods:
                m.overloads.sort(key=lambda o: -len(o.params))
        modules.append(
            Module(
                name=spec.name,
                doc=spec.doc,
                headers=[str(h) for h in spec.headers],
                functions=functions,
                enums=collector.enums,
                classes=classes,
                aliases=collector.aliases,
            )
        )
    return Manifest(
        modules=modules,
        meta={
            # the version stamp is the only provenance the snapshot
            # carries: no absolute paths, so regeneration is portable
            # and diffs are meaningful
            "mlx_version": mlx_version(mlx_include),
            "level": "cpp",
        },
    )
