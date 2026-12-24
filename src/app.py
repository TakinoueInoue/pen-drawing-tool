"""GUI層。Tkinterによる表示とマウス入力だけを担う。

描画データそのものはモデル層の DrawingDocument が持ち、
このクラスは「入力をモデルへの操作に変換すること」と
「モデルを画面に描き直すこと」だけを行う。
依存方向は GUI -> モデルで、モデルはGUIを知らない。

実行方法（プロジェクト直下で）:
    python src/app.py
"""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from model import DrawingDocument, Stroke

# 設計確認（2026-12-24）で合意した最小構成
COLORS = [
    ("黒", "#000000"),
    ("赤", "#e53935"),
    ("青", "#1e88e5"),
    ("緑", "#43a047"),
]
WIDTHS = [
    ("細", 2),
    ("中", 4),
    ("太", 8),
]
ERASER_WIDTH = 16


class DrawingApp:
    """ペン描画ツールの画面。"""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.document = DrawingDocument()  # 960x640、白背景がデフォルト
        self.current_tool = "pen"  # "pen" または "eraser"
        self.current_color = COLORS[0][1]
        self.current_width = WIDTHS[1][1]  # 初期値は「中」
        self.current_stroke: Stroke | None = None
        self.last_point: tuple[int, int] | None = None

        root.title("ペン描画ツール（仮称）")
        self._build_toolbar()
        self.canvas = tk.Canvas(
            root,
            width=self.document.width,
            height=self.document.height,
            bg=self.document.background,
            highlightthickness=1,
            highlightbackground="#cccccc",
            cursor="crosshair",
        )
        self.canvas.pack()
        self.status = tk.Label(root, text="", anchor="w")
        self.status.pack(fill="x")

        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        root.bind("<Control-z>", lambda _event: self.on_undo())
        root.bind("<Control-y>", lambda _event: self.on_redo())
        self._update_status()

    # --- 画面構築 -----------------------------------------------------
    def _build_toolbar(self) -> None:
        toolbar = tk.Frame(self.root)
        toolbar.pack(fill="x", padx=4, pady=4)

        self.pen_button = tk.Button(
            toolbar, text="ペン", command=lambda: self._set_tool("pen")
        )
        self.pen_button.pack(side="left")
        self.eraser_button = tk.Button(
            toolbar, text="消しゴム", command=lambda: self._set_tool("eraser")
        )
        self.eraser_button.pack(side="left", padx=(2, 10))

        tk.Label(toolbar, text="色:").pack(side="left")
        for name, code in COLORS:
            tk.Button(
                toolbar,
                text=name,
                bg=code,
                fg="white",
                width=4,
                command=lambda code=code: self._set_color(code),
            ).pack(side="left", padx=1)

        tk.Label(toolbar, text="太さ:").pack(side="left", padx=(10, 0))
        for name, width in WIDTHS:
            tk.Button(
                toolbar,
                text=name,
                width=4,
                command=lambda width=width: self._set_width(width),
            ).pack(side="left", padx=1)

        tk.Button(toolbar, text="元に戻す", command=self.on_undo).pack(
            side="left", padx=(10, 2)
        )
        tk.Button(toolbar, text="やり直し", command=self.on_redo).pack(side="left")
        tk.Button(toolbar, text="全消去", command=self.on_clear).pack(
            side="left", padx=(10, 0)
        )
        self._refresh_tool_buttons()

    # --- ツール選択 ---------------------------------------------------
    def _set_tool(self, tool: str) -> None:
        self.current_tool = tool
        self._refresh_tool_buttons()
        self._update_status()

    def _set_color(self, code: str) -> None:
        self.current_color = code
        # 色を選んだらペンに戻るのが自然な操作感になる
        self.current_tool = "pen"
        self._refresh_tool_buttons()
        self._update_status()

    def _set_width(self, width: int) -> None:
        self.current_width = width
        self._update_status()

    def _refresh_tool_buttons(self) -> None:
        self.pen_button.config(
            relief="sunken" if self.current_tool == "pen" else "raised"
        )
        self.eraser_button.config(
            relief="sunken" if self.current_tool == "eraser" else "raised"
        )

    # --- マウス入力: モデルへの操作に変換する -------------------------
    def on_mouse_down(self, event: tk.Event) -> None:
        if self.current_tool == "eraser":
            # 消しゴムは背景色の太いストロークとして実装する（MVP）
            color = self.document.background
            width = ERASER_WIDTH
        else:
            color = self.current_color
            width = self.current_width
        self.current_stroke = Stroke(color=color, width=width)
        point = self._clamp(event.x, event.y)
        self.current_stroke.add_point(*point)
        self.last_point = point
        self._draw_segment(point, point, color, width)

    def on_mouse_drag(self, event: tk.Event) -> None:
        if self.current_stroke is None or self.last_point is None:
            return
        point = self._clamp(event.x, event.y)
        if point == self.last_point:
            return
        self.current_stroke.add_point(*point)
        self._draw_segment(
            self.last_point, point, self.current_stroke.color, self.current_stroke.width
        )
        self.last_point = point

    def on_mouse_up(self, _event: tk.Event) -> None:
        if self.current_stroke is None:
            return
        # ここで初めてモデルに確定する（保存はまだしない）
        self.document.add_stroke(self.current_stroke)
        self.current_stroke = None
        self.last_point = None
        self._update_status()

    def _clamp(self, x: int, y: int) -> tuple[int, int]:
        """キャンバスの外へドラッグされても座標を範囲内に収める。"""
        return (
            max(0, min(x, self.document.width)),
            max(0, min(y, self.document.height)),
        )

    # --- ボタン操作 ---------------------------------------------------
    def on_undo(self) -> None:
        if self.document.undo():
            self._redraw()
            self._update_status()

    def on_redo(self) -> None:
        if self.document.redo():
            self._redraw()
            self._update_status()

    def on_clear(self) -> None:
        if not self.document.strokes:
            return
        # 全消去はUndoで戻せないため、確認ダイアログを出す
        if messagebox.askyesno("全消去", "すべて消去しますか？"):
            self.document.clear()
            self._redraw()
            self._update_status()

    # --- 描画 ---------------------------------------------------------
    def _draw_segment(
        self,
        start: tuple[int, int],
        end: tuple[int, int],
        color: str,
        width: int,
    ) -> None:
        if start == end:
            # クリックだけの場合は点として描く
            radius = max(1, width // 2)
            self.canvas.create_oval(
                start[0] - radius,
                start[1] - radius,
                start[0] + radius,
                start[1] + radius,
                fill=color,
                outline=color,
            )
        else:
            self.canvas.create_line(
                start[0],
                start[1],
                end[0],
                end[1],
                fill=color,
                width=width,
                capstyle="round",
                joinstyle="round",
                smooth=True,
            )

    def _redraw(self) -> None:
        """モデルのストローク列から画面を描き直す。"""
        self.canvas.delete("all")
        for stroke in self.document.strokes:
            if len(stroke.points) == 1:
                point = stroke.points[0]
                self._draw_segment(point, point, stroke.color, stroke.width)
            else:
                for start, end in zip(stroke.points, stroke.points[1:]):
                    self._draw_segment(start, end, stroke.color, stroke.width)

    def _update_status(self) -> None:
        tool = "ペン" if self.current_tool == "pen" else "消しゴム"
        dirty = "未保存の変更あり" if self.document.is_dirty else "変更なし"
        self.status.config(
            text=f"ツール: {tool} / ストローク数: {len(self.document.strokes)} / {dirty}"
        )


def main() -> None:
    root = tk.Tk()
    DrawingApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
