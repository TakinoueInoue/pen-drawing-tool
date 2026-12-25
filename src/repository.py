"""永続化層。JSON 保存・読み込みと PNG 書き出しを担う。

モデルはファイル形式を知らない。JSON の形も PNG の描き方も、
この層がモデルを読み取って変換する。
"""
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

    def export_png(self, document: DrawingDocument, path: str | Path) -> None:
        """ストローク列を再描画して PNG 画像として書き出す。

        PNG は共有・印刷用で、編集の正本は JSON のまま。
        そのため、書き出しても未保存状態（is_dirty）は消えない。
        Pillow が無い環境では ImportError になるので、
        呼び出し側で案内を表示する。
        """
        from PIL import Image, ImageDraw

        image = Image.new(
            "RGB", (document.width, document.height), document.background
        )
        draw = ImageDraw.Draw(image)
        for stroke in document.strokes:
            if len(stroke.points) == 1:
                x, y = stroke.points[0]
                radius = max(1, stroke.width // 2)
                draw.ellipse(
                    [x - radius, y - radius, x + radius, y + radius],
                    fill=stroke.color,
                )
            else:
                draw.line(
                    stroke.points,
                    fill=stroke.color,
                    width=stroke.width,
                    joint="curve",
                )
        image.save(Path(path), format="PNG")
