"""Create an offline report from a serialized CLI result."""

import base64
from html import escape
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"


def render(payload: str) -> str:
    template = (ASSETS / "report.html").read_text(encoding="utf8")
    icon = base64.b64encode((ASSETS / "logo.svg").read_bytes()).decode("ascii")
    # Insert serialized input last, as text only. Never evaluate data as markup.
    return template.replace("@@ICON@@", icon).replace(
        "@@PAYLOAD@@", escape(payload, quote=False)
    )


def export_report(path: Path, payload: str) -> None:
    if path.suffix.lower() != ".html" or ":" in path.name:
        raise ValueError("Input report destination must be a new .html file")
    page = render(payload)
    with path.open("x", encoding="utf8", newline="\n") as out:
        out.write(page)
