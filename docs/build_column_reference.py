"""Write docs/_static/column_reference/columns.json from ``exposure_database.columns.CATALOG``."""

from __future__ import annotations

import json
from pathlib import Path

TARGET = Path(__file__).parent / "_static" / "column_reference" / "columns.json"


def render() -> str:
    """The JSON text of the widget data (stable: sorted keys are not used, order follows the catalogue)."""
    from exposure_database.columns import to_json_data

    return json.dumps(to_json_data(), indent=1, ensure_ascii=False) + "\n"


def build(target: Path = TARGET) -> Path:
    """Regenerate ``columns.json`` (only rewritten when it changed)."""
    text = render()
    # columns.js carries the same data for a <script> tag, so the page also works when opened from disk (file://)
    for path, body in ((target, text), (target.with_suffix(".js"), "window.COLUMN_DATA = " + text.rstrip() + ";\n")):
        if not path.exists() or path.read_text(encoding="utf-8") != body:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
    return target


if __name__ == "__main__":
    print(build())
