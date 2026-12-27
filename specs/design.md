# 設計: PenDrawerX

## 技術選定
| 項目 | 選定 | 理由 |
|---|---|---|
| 言語 | Python 3.15.2（実機確認済み） | 本人が知識を持つ。標準ライブラリで GUI が作れる |
| GUI | Tkinter | 標準ライブラリ。追加インストール不要で exe 化も素直 |
| 保存形式 | JSON（ストローク列） | 編集継続・アンドゥ・将来拡張に強い。人が読める |
| PNG書き出し | Pillow | 定番ライブラリ。ストロークを再描画して画像化 |
| exe化 | PyInstaller | 定番。Windows 上または GitHub Actions でビルド |
| テスト | unittest（モデル層のみ） | 標準ライブラリのみで、GUI を介さず検証できる |

代替案: PySide6（Qt）は見た目と機能が豊富だが、依存が大きく学習コストも上がる。今回は Tkinter で始め、拡張時に再検討する。

## アーキテクチャ
モデル（ドメイン）と GUI（表示・入力）と永続化を分ける。依存方向は GUI → モデル、永続化 → モデル。モデルは GUI を知らない。

```plantuml
@startuml
class Stroke {
  color: str
  width: int
  points: list[tuple[int,int]]
  add_point(x, y)
}
class DrawingDocument {
  strokes: list[Stroke]
  add_stroke(stroke)
  undo()
  redo()
  clear()
  is_dirty: bool
}
class DocumentRepository {
  save(document, path)
  load(path) -> DrawingDocument
  export_png(document, path, size)
}
class DrawingApp {
  canvas
  current_tool
  on_mouse_down()
  on_mouse_drag()
  on_mouse_up()
}
DrawingDocument "1" o-- "*" Stroke
DocumentRepository ..> DrawingDocument
DrawingApp --> DrawingDocument
DrawingApp --> DocumentRepository
@enduml
```

## 保存形式（JSON）
```json
{
  "version": 1,
  "canvas": {"width": 960, "height": 640, "background": "#ffffff"},
  "strokes": [
    {"color": "#000000", "width": 3, "points": [[10, 20], [12, 24], [15, 30]]}
  ]
}
```
- `version` を持たせ、将来の形式変更に備える。
- 消しゴムは「背景色の太いストローク」として実装する（MVP）。ストローク削除方式は将来課題。
- JSONへの保存は、ストローク確定のたびではなく、利用者が「保存」を選んだときだけ行う。作業中の状態はメモリ上の DrawingDocument が保持し、`is_dirty` で未保存を管理する（2026-12-24確認）。

## GUI最小版（タスク4、2026-12-24設計確認）
- キャンバス960×640、白背景。上部ツールバーにペン／消しゴム、色、太さ、Undo、Redo、全消去を置く。
- 色は黒・赤・青・緑、太さは細2・中4・太8（初期値は中）、消しゴムの太さは16固定。
- マウスを押す→ドラッグ→離す、でストロークを開始・点追加・モデルへ確定する。
- 全消去はUndoで戻せないため、確認ダイアログを出す。

## ファイル操作（タスク5、2026-12-25設計確認）
- ツールバー2段目に新規／開く／保存／名前を付けて保存／PNG書き出しを置く。現在のファイル名はGUI（`DrawingApp.current_path`）が持ち、タイトルにファイル名と未保存印（`*`）を表示する。
- 保存先が決まっていれば上書き、無ければ名前を付けて保存。拡張子は `.json`。
- 開くときは読み込み成功後に現在の描画と入れ替える。失敗したらエラーを表示し、今の描画は残す。
- 新規・開く・終了の前に未保存確認の3択（はい／いいえ／キャンセル）。キャンセルでは何も失われない。
- PNG書き出しはPillowでストロークを再描画する。共有用なので未保存状態は消えない。保存直後のUndoで内容が戻っても `is_dirty` は未保存のまま（MVPの割り切り）。

## exe化（タスク8、2026-12-27設計確認）
- 依存はプロジェクト専用venv（`.venv`）に隔離する。PillowとPyInstallerはvenvへ入れる。
- 理解のため、まずフォルダ型（`--onedir --console`）で中身と動作を確かめ、次に配布用1ファイル型（`--onefile --windowed`）を作る。
- `build/`、`dist/`、`*.spec`、`.venv/` は生成物・環境固有物としてGitに入れない。exe本体はGitHub Releasesで配布する。

## 検証方針
- モデル: ストローク追加、Undo/Redo、全消去、JSON 保存→読み込みの往復を自動テスト。
- GUI: 手動確認チェックリスト（描画の滑らかさ、ファイルダイアログ、未保存確認）。
- 配布: .exe を別環境（Python なし）で起動確認。SmartScreen 警告の出方も記録する。
