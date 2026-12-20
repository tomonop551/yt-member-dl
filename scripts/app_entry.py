"""PyInstaller のエントリーポイント。GUI を起動するだけ。

ダブルクリック起動では cwd が不定なので、保存先はアプリ側で必ず
ホームの Downloads 配下を既定値にしている（gui.py 側で対応済み）。
"""

from yt_member_dl.gui import main

raise SystemExit(main())
