"""ペン描画ツールのモデル層。

GUI（Tkinter）を知らない純粋なドメインオブジェクトだけを置く。
ここが検証しやすいことが、AI生成コードを人間が確かめる足場になる。
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Stroke:
    """ペンの一筆。色・太さ・点列を持つ。"""

    color: str = "#000000"
    width: int = 3
    points: list[tuple[int, int]] = field(default_factory=list)

    def add_point(self, x: int, y: int) -> None:
        self.points.append((int(x), int(y)))

    def to_dict(self) -> dict:
        return {
            "color": self.color,
            "width": self.width,
            "points": [[x, y] for x, y in self.points],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Stroke":
        return cls(
            color=str(data.get("color", "#000000")),
            width=int(data.get("width", 3)),
            points=[(int(x), int(y)) for x, y in data.get("points", [])],
        )


class DrawingDocument:
    """描画全体。ストローク列と Undo/Redo、未保存フラグを管理する。"""

    def __init__(
        self,
        width: int = 960,
        height: int = 640,
        background: str = "#ffffff",
    ) -> None:
        self.width = width
        self.height = height
        self.background = background
        self.strokes: list[Stroke] = []
        self._redo_stack: list[Stroke] = []
        self.is_dirty: bool = False

    def add_stroke(self, stroke: Stroke) -> None:
        if not stroke.points:
            return
        self.strokes.append(stroke)
        # 新しい描画をしたら、やり直し履歴は無効になる
        self._redo_stack.clear()
        self.is_dirty = True

    def undo(self) -> bool:
        """最後の一筆を取り消す。取り消せたら True。"""
        if not self.strokes:
            return False
        self._redo_stack.append(self.strokes.pop())
        self.is_dirty = True
        return True

    def redo(self) -> bool:
        """取り消した一筆を戻す。戻せたら True。"""
        if not self._redo_stack:
            return False
        self.strokes.append(self._redo_stack.pop())
        self.is_dirty = True
        return True

    def clear(self) -> None:
        if not self.strokes:
            return
        self.strokes.clear()
        self._redo_stack.clear()
        self.is_dirty = True

    def mark_saved(self) -> None:
        self.is_dirty = False

    def to_dict(self) -> dict:
        return {
            "version": 1,
            "canvas": {
                "width": self.width,
                "height": self.height,
                "background": self.background,
            },
            "strokes": [s.to_dict() for s in self.strokes],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "DrawingDocument":
        version = data.get("version", 1)
        if version != 1:
            raise ValueError(f"未対応のファイル形式です (version={version})")
        canvas = data.get("canvas", {})
        doc = cls(
            width=int(canvas.get("width", 960)),
            height=int(canvas.get("height", 640)),
            background=str(canvas.get("background", "#ffffff")),
        )
        doc.strokes = [Stroke.from_dict(s) for s in data.get("strokes", [])]
        doc.is_dirty = False
        return doc
