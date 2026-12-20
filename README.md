# yt-member-dl

YouTube の動画をダウンロードするデスクトップツール。**メンバーシップ限定動画に対応**し、CLI と GUI の両方から使えます。

- ブラウザのログイン情報を**自動で借用**するので、アカウント入力も Cookie の書き出しも不要
- チャンネル/再生リストの URL から動画を一覧表示して、**選んでダウンロード**
- PC に詳しくない人でも GUI でクリックだけで使えることを目標に作っています

## Requirements

- macOS（Windows/Linux でも動くはずですが未検証）
- YouTube にログイン済みのブラウザ（Chrome / Edge / Brave / Firefox / Safari）
- [uv](https://docs.astral.sh/uv/)（開発時）と Node.js（yt-dlp が高品質フォーマットを解決するのに必要）
- ffmpeg（1080p 超の映像・音声マージに必要。`brew install ffmpeg`）

## GUI で使う

```bash
uv run yt-member-dl-gui
```

1. URL を貼り付けて「読み込み」
2. チャンネル URL なら動画一覧が出るのでチェックを入れる（単一動画 URL ならそのまま1本読み込まれる）
3. 「ダウンロード開始」

認証は起動時に自動検出したブラウザのセッションを使います。画面にログイン入力欄は現れません。

## CLI で使う

```bash
# 単一動画（認証は自動検出）
uv run yt-member-dl "https://www.youtube.com/watch?v=xxxx"

# チャンネル/再生リストから番号で選ぶ（対話）
uv run yt-member-dl "https://www.youtube.com/@channel/videos"

# 番号を指定して実行（スクリプト向け）
uv run yt-member-dl "https://www.youtube.com/@channel/videos" -s 1,3-5

# ブラウザ指定 / cookies.txt / 保存先 / 無認証
uv run yt-member-dl -b firefox -o ./videos "https://youtu.be/xxxx"
uv run yt-member-dl -c cookies.txt "https://youtu.be/xxxx"
uv run yt-member-dl -b none "https://youtu.be/xxxx"
```

保存ファイルは `<video_id>.mp4` で、同じ ID が既にあれば yt-dlp の既定でスキップされます。

## アーキテクチャ

UI とダウンロード処理を明確に分離しています。

```
UI 適配層         cli.py / gui.py（お互いを知らない。どちらからも使えない機能は無い）
   │  DownloadRequest / DownloadResult / VideoEntry だけが行き交う
アプリ層          input_validation.py（URL検証）
                  catalog.py（チャンネル一覧 + 選択解釈）
                  auth_detect.py（ブラウザ自動検出）
                  downloader.py（yt-dlp 呼び出し）
   │
エンジン          yt-dlp + ffmpeg
```

- ダウンロード層・アプリ層は UI の存在を一切知りません。新しい UI（Web など）は `gui.py` と同じ位置に同じ API を組み立てるだけで入ります
- `build_ydl_opts()` が yt-dlp の知識の集約点です
- `download()` の `on_progress` フックで進捗を UI に流します
- ログイン UI は意図的に作っていません。認証はブラウザセッションの借用のみが設計方針です

## 開発

```bash
uv sync
uv run pytest              # URL検証・選択解釈・オプション翻訳・認証検出の純関数テスト
uv run ruff check src tests
```

## 注意事項

- **自分がメンバー登録している、または権利を保有している動画のバックアップ用途に限り使用してください。** 再配布や権利侵害に当たる利用を目的としたものではありません
- このツールは YouTube のログイン処理を行わず、ブラウザが保持しているセッションを利用します。取得した認証情報の保存・送信はしません（`cookies*.txt` は .gitignore 済み）
- yt-dlp は YouTube の頻繁な仕様変更の影響を受けます。不調時は `uv sync --upgrade-package yt-dlp` を試してください

## License

MIT
