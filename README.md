# PenDrawerX

Windows 向けのシンプルな自由描画ツールです。ペンで自由に描き、名前を付けて保存し、後で読み込んで編集を続けられます。PNG 画像としての書き出しもできます。

このプロジェクトは、AIエージェント開発（仕様駆動開発）を実際に経験するための題材として作られています。仕様・設計・タスクは `specs/` にあります。

## ダウンロード
- GitHub Releases の PenDrawerX v0.1.0 から `PenDrawerX.exe` をダウンロードしてダブルクリックしてください。インストールは不要です
- 署名のないexeのため、ダウンロード時や初回起動時にWindowsの警告が出る場合があります

## 使い方
- ペン／消しゴム、色、太さを選んでキャンバスに描きます
- 「保存」で描画データ（JSON）を保存し、「開く」で読み込んで続きを描けます
- 「PNG書き出し」で画像として共有できます
- 未保存の変更がある状態で新規・開く・終了を選ぶと、保存するか確認します

## 開発
- Python 3.15.2 / Tkinter / Pillow（PNG書き出し）
- 依存の導入: `python -m pip install -r requirements.txt`
- 起動: `python src/app.py`
- テスト: `python -m unittest discover -s tests -v`
- exe化（Windows上、venv使用）:
  - `python -m venv .venv`
  - `.venv\Scripts\python -m pip install -r requirements.txt pyinstaller`
  - 確認用フォルダ型: `.venv\Scripts\python -m PyInstaller --onedir --console --name PenDrawerX src/app.py`
  - 配布用1ファイル型: `.venv\Scripts\python -m PyInstaller --onefile --windowed --noconfirm --name PenDrawerX src/app.py`
