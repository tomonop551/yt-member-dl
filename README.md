# yt-member-dl

YouTube の動画をダウンロードするアプリ。**メンバーシップ限定動画に対応**しています。

- **ダブルクリックで開くアプリ（macOS）** — コマンド不要・インストールは zip を解凍して Applications に移動するだけ
- ブラウザのログイン情報を**自動で使う**ので、アカウント入力の画面は一切出ません
- チャンネルの URL を貼ると動画が一覧表示され、**チェックして選んでダウンロード**
- 開発者向けに CLI も同等機能で使えます

## アプリとして使う（いちばん簡単）

1. このページの **Releases** から `yt-member-dl-macos-arm64.zip` をダウンロード
2. zip をダブルクリックして解凍
3. 「YT Member Downloader.app」を Applications フォルダにドラッグして開く
4. YouTube の URL を貼り付けて「読み込み」→ 動画にチェック →「ダウンロード開始」

> 初めて開くときに「開発元を確認できません」と出たら: アプリを **右クリック → 開く** を選んでください（このアプリは個人配布で Apple の有料公証を受けていないため、初回だけこの確認が出ます。2回目以降は普通のダブルクリックで開きます）。

保存された動画は既定で `~/Downloads/yt-member-dl` フォルダに入ります。保存先はアプリ内の「保存先」ボタンで変えられます。

対応: Apple Silicon の macOS（M1 以降）。Intel Mac / Windows はまだ未対応です。

## CLI で使う（開発者向け）

ソースから:

```bash
git clone https://github.com/tomonop551/yt-member-dl && cd yt-member-dl
uv sync
uv run yt-member-dl "https://www.youtube.com/watch?v=xxxx"          # 単一動画（認証は自動検出）
uv run yt-member-dl "https://www.youtube.com/@channel/videos"       # チャンネルから選んでDL
uv run yt-member-dl "https://www.youtube.com/@channel/videos" -s 1,3-5
uv run yt-member-dl-gui                                              # Tkinter GUI（開発モード）
```

## Requirements（CLI / 開発時）

- [uv](https://docs.astral.sh/uv/) と Python 3.13
- Node.js など JSランタイムと ffmpeg は**アプリ版には同梱済み**。CLI 開発時のみ必要（`brew install ffmpeg` など）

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

# .app 配布物をビルド（macOS arm64）
bash scripts/fetch_vendor.sh   # ffmpeg / deno を vendor/ に取得
bash scripts/build_app.sh      # dist/YT Member Downloader.app と zip を生成
```

- `runtime_paths.py` が同梱モード（PyInstaller）と開発モードのパス差を吸収する。ダウンロード層はどちらから呼ばれても同じように動く
- 同梱する ffmpeg / deno は Git に載せない（fetch_vendor.sh で再取得）

## 注意事項

- **自分がメンバー登録している、または権利を保有している動画のバックアップ用途に限り使用してください。** 再配布や権利侵害に当たる利用を目的としたものではありません
- このツールは YouTube のログイン処理を行わず、ブラウザが保持しているセッションを利用します。取得した認証情報の保存・送信はしません（`cookies*.txt` は .gitignore 済み）
- yt-dlp は YouTube の頻繁な仕様変更の影響を受けます。不調時は `uv sync --upgrade-package yt-dlp` を試してください

## License

MIT
