"""The API manifest schema: lossless structured IR for MLX's C++ surface.

Extracted from the MLX C++ headers (extract_cpp.py), stored as a reviewable
JSON snapshot (cpp_api.json), and consumed by emitters (backends/).

Design rules:
  - Types are lossless structured AST nodes (Type), never flat strings
    that backends have to regex-parse. Every C++ nominal type and width
    is preserved (Shape != Strides != vector<int>, float != double,
    uint64_t != size_t).
  - Defaults are typed values (Default: null, empty, bool, int, float,
    str, list, dtype, enum, plus expr fallback for raw C++ expressions).
  - Overloads are first-class, stored in canonical binding order
    (longest first, ties in header order).
  - No timestamps, no absolute paths: regeneration is deterministic and
    diffs are meaningful.
"""

from dataclasses import dataclass, field
import json
import re
from typing import Any, Dict, List, Optional, Tuple

PRIMITIVE_TYPES = frozenset(
    {
        "void",
        "bool",
        "char",
        "short",
        "int",
        "long",
        "int8_t",
        "int16_t",
        "int32_t",
        "int64_t",
        "uint8_t",
        "uint16_t",
        "uint32_t",
        "uint64_t",
        "size_t",
        "ssize_t",
        "uintptr_t",
        "std::uintptr_t",
        "float",
        "double",
        "float16_t",
        "bfloat16_t",
        "complex64_t",
    }
)

_DTYPES = frozenset(
    {
        "bool_",
        "uint8",
        "uint16",
        "uint32",
        "uint64",
        "int8",
        "int16",
        "int32",
        "int64",
        "float16",
        "float32",
        "float64",
        "bfloat16",
        "complex64",
    }
)


@dataclass(frozen=True)
class Type:
    """Lossless structured type AST.

    Kinds:
      prim      fundamental/scalar type (int, float, double, bool, void, ...)
      named     nominal type or alias (array, Shape, Strides, std::string, ...)
      optional  optional<T>            (args=(T,))
      vector    vector<T> / list<T>    (args=(T,))
      pair      pair<A, B>             (args=(A, B))
      tuple     tuple<T1, ...>         (args=(T1, ...))
      map       map<K, V>              (args=(K, V))
      union     variant<...> / union   (args=(T1, ...))
      fn        fn<R(A1, ...)>         (ret=R, args=(A1, ...))
      ptr       ptr<T>                 (args=(T,))
      template  name<A1, ...>          (name="std::shared_ptr", args=(A1, ...))
    """

    kind: str
    name: str = ""
    args: Tuple["Type", ...] = ()
    ret: Optional["Type"] = None
    const: bool = False  # for ptr: const T* vs T*

    def sig(self) -> str:
        """Canonical lossless string form (used in policy/type tables)."""
        if self.kind in ("prim", "named"):
            return self.name
        if self.kind == "ptr":
            inner = self.args[0].sig()
            return f"ptr<const {inner}>" if self.const else f"ptr<{inner}>"
        if self.kind == "fn":
            ret = self.ret.sig() if self.ret is not None else "void"
            return f"fn<{ret}({', '.join(a.sig() for a in self.args)})>"
        if self.kind == "template":
            return f"{self.name}<{', '.join(a.sig() for a in self.args)}>"
        return f"{self.kind}<{', '.join(a.sig() for a in self.args)}>"


@dataclass(frozen=True)
class Default:
    """Typed default value: language-neutral literals plus C++ expr fallback.

    Kinds: null, empty, bool, int, float, str, list, dtype, enum, expr.
    """

    kind: str
    value: Any = None


def parse_default(raw: Optional[str]) -> Optional[Default]:
    """Parse a raw C++ / Python default expression into a typed Default."""
    if raw is None:
        return None
    s = raw.strip()
    if s in ("std::nullopt", "nullopt", "None", "nb::none()"):
        return Default("null")
    if s in ("{}", "mx::Shape{}", "Shape{}"):
        return Default("empty")
    if s in ("true", "True"):
        return Default("bool", True)
    if s in ("false", "False"):
        return Default("bool", False)
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return Default("str", s[1:-1])
    if re.fullmatch(r"-?\d+", s):
        return Default("int", int(s))
    if re.fullmatch(
        r"-?(?:\d+\.\d*|\.\d+|\d+[eE][+-]?\d+|\d+\.\d*[eE][+-]?\d+)[fF]?", s
    ):
        return Default("float", float(s.rstrip("fF")))
    m = re.fullmatch(r"(?:std::vector<int>)?\{([^}]*)\}", s)
    if m:
        body = m.group(1).strip()
        if not body:
            return Default("empty")
        items = [x.strip() for x in body.split(",")]
        if all(re.fullmatch(r"-?\d+", x) for x in items):
            return Default("list", [int(x) for x in items])
    dtype_name = re.sub(r"^(?:mlx::core::|mx::)", "", s)
    if dtype_name in _DTYPES:
        return Default("dtype", dtype_name)
    if re.fullmatch(r"[A-Za-z_]\w*(?:::[A-Za-z_]\w*)+", s):
        return Default("enum", re.sub(r"^(?:mlx::core::|mx::)", "", s))
    return Default("expr", s)


@dataclass
class Param:
    name: str
    type: Type
    default: Optional[Default] = None
    passing: str = (
        "positional_or_kw"  # positional_only | positional_or_kw | kw_only | varargs | kwargs
    )
    mut: bool = False  # True for non-const C++ lvalue reference (T&)


@dataclass
class Overload:
    params: List[Param] = field(default_factory=list)
    ret: Type = field(default_factory=lambda: Type("prim", "void"))
    doc: str = ""  # doxygen / docstring text, frame stripped
    const: bool = False  # True for const-qualified C++ methods
    lowering: Optional[Dict[str, Any]] = None  # high-level -> cpp_api dispatch


@dataclass
class Function:
    name: str  # function name
    namespace: str  # e.g. "mlx::core::fft"
    overloads: List[Overload] = field(default_factory=list)


@dataclass
class Enum:
    name: str  # e.g. "FFTNorm"
    namespace: str
    values: List[str] = field(default_factory=list)


@dataclass
class Field:
    name: str
    type: Type
    static: bool = False


@dataclass
class Class:
    """A class/struct: opaque or class-like value (Device, Stream, array, ...)."""

    name: str
    namespace: str
    ctors: List[Overload] = field(default_factory=list)
    methods: List[Function] = field(default_factory=list)  # operators included
    fields: List[Field] = field(default_factory=list)
    enums: List[Enum] = field(default_factory=list)  # nested
    bases: List[str] = field(default_factory=list)
    doc: str = ""
    properties: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class Alias:
    name: str  # alias name, e.g. "Args"
    namespace: str
    type: Type


@dataclass
class Module:
    name: str  # "ops", "fft", ...
    doc: str  # group docstring, e.g. "FFT operations"
    headers: List[str] = field(default_factory=list)  # source headers
    functions: List[Function] = field(default_factory=list)
    enums: List[Enum] = field(default_factory=list)
    classes: List[Class] = field(default_factory=list)
    aliases: List[Alias] = field(default_factory=list)
    attrs: Dict[str, Any] = field(default_factory=dict)
    implicit: List[List[str]] = field(default_factory=list)


@dataclass
class Manifest:
    modules: List[Module] = field(default_factory=list)
    meta: Dict[str, str] = field(default_factory=dict)

    # -- serialization ------------------------------------------------------

    def to_json(self) -> str:
        return json.dumps(_manifest_to_dict(self), indent=2, sort_keys=False) + "\n"

    @staticmethod
    def from_json(text: str) -> "Manifest":
        return _manifest_from_dict(json.loads(text))

    def save(self, path):
        with open(path, "w") as f:
            f.write(self.to_json())

    @staticmethod
    def load(path) -> "Manifest":
        with open(path) as f:
            return Manifest.from_json(f.read())

    # -- lookups -------------------------------------------------------------

    def module(self, name: str) -> Module:
        for m in self.modules:
            if m.name == name:
                return m
        raise KeyError(f"no such module: {name}")

    def find(self, namespace: str, name: str) -> Optional[Function]:
        """Find a function by C++ name in any module."""
        for m in self.modules:
            for f in m.functions:
                if f.namespace == namespace and f.name == name:
                    return f
        return None


# ---------------------------------------------------------------------------
# dict helpers (stable, explicit; no dataclasses.asdict magic)
# ---------------------------------------------------------------------------


def _type_to_dict(t: Type) -> dict:
    if t.kind in ("prim", "named"):
        return {"kind": t.kind, "name": t.name}
    if t.kind == "ptr":
        out: Dict[str, Any] = {"kind": "ptr", "of": _type_to_dict(t.args[0])}
        if t.const:
            out["const"] = True
        return out
    if t.kind in ("optional", "vector"):
        return {"kind": t.kind, "of": _type_to_dict(t.args[0])}
    if t.kind in ("pair", "tuple", "union"):
        return {"kind": t.kind, "of": [_type_to_dict(a) for a in t.args]}
    if t.kind == "map":
        return {
            "kind": "map",
            "key": _type_to_dict(t.args[0]),
            "value": _type_to_dict(t.args[1]),
        }
    if t.kind == "fn":
        return {
            "kind": "fn",
            "ret": _type_to_dict(t.ret or Type("prim", "void")),
            "args": [_type_to_dict(a) for a in t.args],
        }
    if t.kind == "template":
        return {
            "kind": "template",
            "name": t.name,
            "args": [_type_to_dict(a) for a in t.args],
        }
    raise ValueError(f"unknown Type kind: {t.kind}")


def _type_from_dict(d: dict) -> Type:
    kind = d["kind"]
    if kind in ("prim", "named"):
        return Type(kind, name=d["name"])
    if kind == "ptr":
        return Type("ptr", args=(_type_from_dict(d["of"]),), const=bool(d.get("const")))
    if kind in ("optional", "vector"):
        return Type(kind, args=(_type_from_dict(d["of"]),))
    if kind in ("pair", "tuple", "union"):
        return Type(kind, args=tuple(_type_from_dict(a) for a in d["of"]))
    if kind == "map":
        return Type(
            "map", args=(_type_from_dict(d["key"]), _type_from_dict(d["value"]))
        )
    if kind == "fn":
        return Type(
            "fn",
            ret=_type_from_dict(d["ret"]),
            args=tuple(_type_from_dict(a) for a in d["args"]),
        )
    if kind == "template":
        return Type(
            "template",
            name=d["name"],
            args=tuple(_type_from_dict(a) for a in d["args"]),
        )
    raise ValueError(f"unknown Type kind: {kind}")


def _default_to_dict(d: Optional[Default]) -> Optional[dict]:
    if d is None:
        return None
    if d.kind in ("null", "empty"):
        return {"kind": d.kind}
    return {"kind": d.kind, "value": d.value}


def _default_from_dict(d: Optional[dict]) -> Optional[Default]:
    if d is None:
        return None
    return Default(d["kind"], d.get("value"))


def _param_to_dict(p: Param) -> dict:
    out: Dict[str, Any] = {
        "name": p.name,
        "type": _type_to_dict(p.type),
        "default": _default_to_dict(p.default),
    }
    if p.passing != "positional_or_kw":
        out["passing"] = p.passing
    if p.mut:
        out["mut"] = True
    return out


def _param_from_dict(d: dict) -> Param:
    return Param(
        name=d["name"],
        type=_type_from_dict(d["type"]),
        default=_default_from_dict(d.get("default")),
        passing=d.get("passing", "positional_or_kw"),
        mut=bool(d.get("mut")),
    )


def _enum_to_dict(e: Enum) -> dict:
    return {"name": e.name, "namespace": e.namespace, "values": e.values}


def _enum_from_dict(d: dict) -> Enum:
    return Enum(d["name"], d["namespace"], d["values"])


def _overload_to_dict(o: Overload, ret: Optional[Type] = None) -> dict:
    out: Dict[str, Any] = {
        "ret": _type_to_dict(o.ret if ret is None else ret),
        "doc": o.doc,
        "params": [_param_to_dict(p) for p in o.params],
    }
    if o.const:
        out["const"] = True
    if o.lowering is not None:
        out["lowering"] = o.lowering
    return out


def _overload_from_dict(d: dict) -> Overload:
    return Overload(
        params=[_param_from_dict(p) for p in d["params"]],
        ret=_type_from_dict(d["ret"]),
        doc=d.get("doc", ""),
        const=bool(d.get("const")),
        lowering=d.get("lowering"),
    )


def _func_to_dict(f: Function) -> dict:
    return {
        "name": f.name,
        "namespace": f.namespace,
        "overloads": [_overload_to_dict(o) for o in f.overloads],
    }


def _func_from_dict(d: dict) -> Function:
    return Function(
        d["name"], d["namespace"], [_overload_from_dict(o) for o in d["overloads"]]
    )


def _class_to_dict(c: Class) -> dict:
    ret_t = Type("named", c.name)
    out: Dict[str, Any] = {
        "name": c.name,
        "namespace": c.namespace,
        "ctors": [_overload_to_dict(o, ret=ret_t) for o in c.ctors],
        "methods": [_func_to_dict(f) for f in c.methods],
        "fields": [
            {"name": fl.name, "type": _type_to_dict(fl.type), "static": fl.static}
            for fl in c.fields
        ],
        "bases": c.bases,
        "enums": [_enum_to_dict(e) for e in c.enums],
    }
    if c.doc:
        out["doc"] = c.doc
    if c.properties:
        out["properties"] = c.properties
    return out


def _class_from_dict(cd: dict) -> Class:
    return Class(
        name=cd["name"],
        namespace=cd["namespace"],
        ctors=[_overload_from_dict(o) for o in cd.get("ctors", [])],
        methods=[_func_from_dict(f) for f in cd.get("methods", [])],
        fields=[
            Field(fl["name"], _type_from_dict(fl["type"]), fl.get("static", False))
            for fl in cd.get("fields", [])
        ],
        bases=cd.get("bases", []),
        enums=[_enum_from_dict(e) for e in cd.get("enums", [])],
        doc=cd.get("doc", ""),
        properties=cd.get("properties", []),
    )


def _module_to_dict(m: Module) -> dict:
    out: Dict[str, Any] = {
        "name": m.name,
        "doc": m.doc,
        "headers": m.headers,
        "enums": [_enum_to_dict(e) for e in m.enums],
        "aliases": [
            {
                "name": a.name,
                "namespace": a.namespace,
                "type": _type_to_dict(a.type),
            }
            for a in m.aliases
        ],
        "functions": [_func_to_dict(f) for f in m.functions],
        "classes": [_class_to_dict(c) for c in m.classes],
    }
    if m.attrs:
        out["attrs"] = m.attrs
    if m.implicit:
        out["implicit"] = m.implicit
    return out


def _module_from_dict(md: dict) -> Module:
    return Module(
        name=md["name"],
        doc=md.get("doc", ""),
        headers=md.get("headers", []),
        functions=[_func_from_dict(f) for f in md.get("functions", [])],
        enums=[_enum_from_dict(e) for e in md.get("enums", [])],
        classes=[_class_from_dict(c) for c in md.get("classes", [])],
        aliases=[
            Alias(a["name"], a["namespace"], _type_from_dict(a["type"]))
            for a in md.get("aliases", [])
        ],
        attrs=md.get("attrs", {}),
        implicit=md.get("implicit", []),
    )


def _manifest_to_dict(m: Manifest) -> dict:
    return {
        "meta": m.meta,
        "modules": [_module_to_dict(mod) for mod in m.modules],
    }


def _manifest_from_dict(d: dict) -> Manifest:
    return Manifest(
        modules=[_module_from_dict(md) for md in d["modules"]],
        meta=d.get("meta", {}),
    )
