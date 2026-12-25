"""モデル層と JSON 往復の自動テスト。

追加インストールなしで動くよう unittest 形式で書く（pytest でも実行可）。
実行:  python -m unittest discover -s tests -v   （プロジェクト直下で）
"""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from model import DrawingDocument, Stroke  # noqa: E402
from repository import DocumentRepository  # noqa: E402


def make_stroke(color="#000000", width=3, points=((10, 20), (12, 24))):
    stroke = Stroke(color=color, width=width)
    for x, y in points:
        stroke.add_point(x, y)
    return stroke


class TestDrawingDocument(unittest.TestCase):
    def test_add_stroke_marks_dirty(self):
        doc = DrawingDocument()
        self.assertFalse(doc.is_dirty)
        doc.add_stroke(make_stroke())
        self.assertEqual(len(doc.strokes), 1)
        self.assertTrue(doc.is_dirty)

    def test_empty_stroke_is_ignored(self):
        doc = DrawingDocument()
        doc.add_stroke(Stroke())
        self.assertEqual(doc.strokes, [])
        self.assertFalse(doc.is_dirty)

    def test_undo_redo(self):
        doc = DrawingDocument()
        doc.add_stroke(make_stroke(color="#ff0000"))
        doc.add_stroke(make_stroke(color="#0000ff"))
        self.assertTrue(doc.undo())
        self.assertEqual([s.color for s in doc.strokes], ["#ff0000"])
        self.assertTrue(doc.redo())
        self.assertEqual(len(doc.strokes), 2)
        self.assertFalse(doc.redo())

    def test_new_stroke_clears_redo(self):
        doc = DrawingDocument()
        doc.add_stroke(make_stroke())
        doc.undo()
        doc.add_stroke(make_stroke(color="#00ff00"))
        self.assertFalse(doc.redo())

    def test_undo_on_empty(self):
        self.assertFalse(DrawingDocument().undo())

    def test_clear(self):
        doc = DrawingDocument()
        doc.add_stroke(make_stroke())
        doc.clear()
        self.assertEqual(doc.strokes, [])
        self.assertTrue(doc.is_dirty)


class TestJsonRoundTrip(unittest.TestCase):
    def test_save_and_load(self):
        doc = DrawingDocument(width=800, height=600, background="#ffffee")
        doc.add_stroke(make_stroke(color="#123456", width=5,
                                   points=((1, 2), (3, 4), (5, 6))))
        repo = DocumentRepository()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "drawing.json"
            repo.save(doc, path)
            self.assertFalse(doc.is_dirty)  # 保存で未保存フラグが下りる
            loaded = repo.load(path)
        self.assertEqual(loaded.width, 800)
        self.assertEqual(loaded.background, "#ffffee")
        self.assertEqual(len(loaded.strokes), 1)
        self.assertEqual(loaded.strokes[0].color, "#123456")
        self.assertEqual(loaded.strokes[0].points, [(1, 2), (3, 4), (5, 6)])
        self.assertFalse(loaded.is_dirty)

    def test_unknown_version_rejected(self):
        with self.assertRaises(ValueError):
            DrawingDocument.from_dict({"version": 99, "strokes": []})


@unittest.skipUnless(
    importlib.util.find_spec("PIL") is not None, "Pillow が必要"
)
class TestPngExport(unittest.TestCase):
    def test_export_png_keeps_dirty(self):
        doc = DrawingDocument()
        doc.add_stroke(make_stroke())
        repo = DocumentRepository()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "drawing.png"
            repo.export_png(doc, path)
            data = path.read_bytes()
        # PNGファイルの先頭8バイトは決まった署名になっている
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        # PNGは共有用。書き出しても未保存状態は消えない
        self.assertTrue(doc.is_dirty)


if __name__ == "__main__":
    unittest.main()
