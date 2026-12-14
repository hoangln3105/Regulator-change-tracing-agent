"""Xuất JSON Schema từ các model Pydantic ra docs/schemas/.

Dùng cho prompt của Node 1 (ChangeRecord) và Node 4 (ImpactRecord), và để validate đầu ra LLM.
Chạy: uv run python scripts/export_schemas.py
"""

import json
from pathlib import Path

from pydantic import BaseModel

from regchange.schemas import (
    ChangeRecord,
    ImpactRecord,
    InternalProcess,
    LegalDocument,
    LegalUnitVersion,
)

OUT_DIR = Path(__file__).resolve().parent.parent / "docs" / "schemas"

MODELS: list[type[BaseModel]] = [
    ChangeRecord,
    ImpactRecord,
    LegalUnitVersion,
    LegalDocument,
    InternalProcess,
]


def export(model: type[BaseModel], out_dir: Path) -> Path:
    path = out_dir / f"{model.__name__}.schema.json"
    schema = model.model_json_schema()
    path.write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for model in MODELS:
        path = export(model, OUT_DIR)
        print(f"{model.__name__:20} -> {path.relative_to(OUT_DIR.parent.parent)}")


if __name__ == "__main__":
    main()
