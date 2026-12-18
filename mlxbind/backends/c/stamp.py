"""Template stamper: the bridge between the emitters and the C code.

All C text lives in template files under templates/ as string.Template
files ($name placeholders): literal braces need no escaping, so the
templates read as ordinary C. The emitters compute variables and
stamp; nothing else.
"""

from pathlib import Path
from string import Template

TEMPLATES = Path(__file__).parent / "templates"


def stamp(tpl_name: str, **ctx) -> str:
    text = (TEMPLATES / tpl_name).read_text()
    return Template(text).substitute(ctx).rstrip("\n")
