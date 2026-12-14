"""Nạp và ghi dữ liệu của đồ án: đơn vị pháp lý, thay đổi, quy trình nội bộ.

Mọi file đều được validate bằng Pydantic ngay khi nạp, và lỗi luôn kèm **vị trí** (số dòng hoặc
tên file). Phần lớn dữ liệu ở đây được gán nhãn tay nên sai cú pháp là chuyện thường; thông báo
lỗi chỉ đúng chỗ tiết kiệm rất nhiều thời gian so với một vết lỗi Pydantic trần.
"""

import json
from collections.abc import Iterable, Sequence
from pathlib import Path

import yaml
from pydantic import BaseModel, ValidationError

from regchange.schemas import (
    ChangeRecord,
    ImpactRecord,
    InternalProcess,
    LegalUnitVersion,
    PairLabel,
)

_DUOI_QUY_TRINH = {".json", ".yaml", ".yml"}


def nap_jsonl[M: BaseModel](path: str | Path, model: type[M]) -> list[M]:
    ket_qua: list[M] = []
    with open(path, encoding="utf-8") as f:
        for so_dong, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                ket_qua.append(model.model_validate_json(line))
            except (ValidationError, ValueError) as e:
                raise ValueError(f"{Path(path).name} dòng {so_dong}: {e}") from e
    return ket_qua


def ghi_jsonl(path: str | Path, ban_ghi: Iterable[BaseModel]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(
            json.dumps(b.model_dump(mode="json"), ensure_ascii=False) + "\n" for b in ban_ghi
        )


def nap_units(path: str | Path) -> list[LegalUnitVersion]:
    return nap_jsonl(path, LegalUnitVersion)


def nap_changes(path: str | Path) -> list[ChangeRecord]:
    return nap_jsonl(path, ChangeRecord)


def nap_impacts(path: str | Path) -> list[ImpactRecord]:
    return nap_jsonl(path, ImpactRecord)


def nap_pairs(path: str | Path) -> list[PairLabel]:
    """Nhãn cặp. File chưa tồn tại = chưa gán buổi nào, không phải lỗi — công cụ gán nhãn ghi
    nối tiếp vào đây nên lần chạy đầu luôn gặp file trống."""
    return nap_jsonl(path, PairLabel) if Path(path).exists() else []


def noi_jsonl(path: str | Path, ban_ghi: Iterable[BaseModel]) -> None:
    """Ghi **nối tiếp**. Công cụ gán nhãn ghi ngay sau mỗi nhãn: mất điện giữa buổi thì chỉ mất
    nhãn đang gõ dở, không mất cả buổi."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.writelines(
            json.dumps(b.model_dump(mode="json"), ensure_ascii=False) + "\n" for b in ban_ghi
        )


def nap_processes(thu_muc: str | Path) -> list[InternalProcess]:
    """Mỗi quy trình một file .json/.yaml. File khác đuôi (vd. TEMPLATE.md) bị bỏ qua."""
    thu_muc = Path(thu_muc)
    ket_qua = []
    for path in sorted(thu_muc.iterdir()) if thu_muc.is_dir() else []:
        if path.suffix.lower() not in _DUOI_QUY_TRINH or not path.is_file():
            continue
        du_lieu = yaml.safe_load(path.read_text(encoding="utf-8"))  # YAML đọc được cả JSON
        try:
            ket_qua.append(InternalProcess.model_validate(du_lieu))
        except ValidationError as e:
            raise ValueError(f"{path.name}: {e}") from e
    return ket_qua


def tom_tat(ban_ghi: Sequence[BaseModel]) -> str:
    return f"{len(ban_ghi)} bản ghi"
