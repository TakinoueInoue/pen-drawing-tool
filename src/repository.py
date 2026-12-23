"""永続化層。JSON 保存・読み込みを担う（PNG 書き出しはタスク5で追加）。"""
from __future__ import annotations

import json
from pathlib import Path

from model import DrawingDocument


class DocumentRepository:
    def save(self, document: DrawingDocument, path: str | Path) -> None:
        path = Path(path)
        path.write_text(
            json.dumps(document.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        document.mark_saved()

    def load(self, path: str | Path) -> DrawingDocument:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return DrawingDocument.from_dict(data)
