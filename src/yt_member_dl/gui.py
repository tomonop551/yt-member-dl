"""GUI 適配層。標準ライブラリの Tkinter のみ。

アプリ層（make_request / list_channel_videos / download / auto_auth）とは
models.py の値オブジェクトだけでやり取りする。ここ以外の層は GUI を
知らないから、Tkinter の知識は全部このファイルに閉じてある。
"""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .auth_detect import auto_auth
from .catalog import VideoEntry, list_channel_videos
from .downloader import download
from .input_validation import CollectionUrl, InvalidVideoUrl, make_request
from .models import DownloadRequest


def _fmt_duration(seconds: int | None) -> str:
    if not seconds:
        return "--:--"
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("YouTube ダウンローダー")
        self.geometry("760x560")
        self.minsize(600, 420)

        self._jobs: queue.Queue = queue.Queue()
        self._worker: threading.Thread | None = None
        # ttk.Checkbutton だが型スタブの不整合回避のため幅く持たせる
        self._rows: list[tuple[tk.Widget, tk.BooleanVar, VideoEntry]] = []
        self._req: DownloadRequest | None = None

        self._build_ui()
        self.after(100, self._drain_jobs)

    # --- 組み立て -------------------------------------------------------

    def _build_ui(self) -> None:
        pad = {"padx": 12, "pady": 6}
        top = ttk.Frame(self)
        top.pack(fill="x", **pad)

        ttk.Label(top, text="YouTube の URL:").grid(row=0, column=0, sticky="w")
        self.url_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.url_var).grid(
            row=0, column=1, sticky="ew", padx=8
        )
        top.columnconfigure(1, weight=1)
        ttk.Button(top, text="読み込み", command=self._on_load).grid(row=0, column=2)

        ttk.Label(top, text="保存先:").grid(row=1, column=0, sticky="w")
        self.out_var = tk.StringVar(value=str(Path.home() / "Downloads" / "yt-member-dl"))
        ttk.Entry(top, textvariable=self.out_var).grid(row=1, column=1, sticky="ew", padx=8)
        ttk.Button(top, text="選択…", command=self._on_pick_dir).grid(row=1, column=2)

        self.auth_label = ttk.Label(top, text="")
        self.auth_label.grid(row=2, column=0, columnspan=3, sticky="w")
        self._show_auth(auto_auth())

        # 動画一覧（チェックボックス）
        list_frame = ttk.LabelFrame(self, text="動画一覧")
        list_frame.pack(fill="both", expand=True, **pad)
        self._canvas = tk.Canvas(list_frame, highlightthickness=0)
        sb = ttk.Scrollbar(list_frame, orient="vertical", command=self._canvas.yview)
        self._inner = ttk.Frame(self._canvas)
        self._inner.bind(
            "<Configure>",
            lambda e: self._canvas.configure(scrollregion=self._canvas.bbox("all")),
        )
        self._canvas.create_window((0, 0), window=self._inner, anchor="nw")
        self._canvas.configure(yscrollcommand=sb.set)
        self._canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        bottom = ttk.Frame(self)
        bottom.pack(fill="x", **pad)
        self.go_btn = ttk.Button(bottom, text="ダウンロード開始", command=self._on_download)
        self.go_btn.pack(side="left")
        self.progress = ttk.Progressbar(bottom, mode="determinate", length=280)
        self.progress.pack(side="left", padx=12)
        self.status = ttk.Label(bottom, text="URL を入力して「読み込み」を押してください")
        self.status.pack(side="left")

    def _show_auth(self, auth) -> None:
        from .models import AuthMethod

        if auth.method is AuthMethod.BROWSER_COOKIES:
            self.auth_label.configure(
                text=f"認証: {auth.browser} のログイン情報を自動使用（入力不要）"
            )
        else:
            self.auth_label.configure(text="認証: ログイン可能なブラウザが見つかりません（一般公開動画のみ）")

    # --- イベント -------------------------------------------------------

    def _on_pick_dir(self) -> None:
        d = filedialog.askdirectory(initialdir=self.out_var.get() or str(Path.home()))
        if d:
            self.out_var.set(d)

    def _on_load(self) -> None:
        url = self.url_var.get().strip()
        try:
            auth = auto_auth()
            req = make_request(url, auth, self.out_var.get())
        except CollectionUrl:
            req = DownloadRequest(
                url=url, video_id="", auth=auth, output_dir=self.out_var.get()
            )
            self._req = req
            self._set_busy(True, "一覧を取得中…")
            self._spawn(self._list_worker, url, req)
            return
        except InvalidVideoUrl as e:
            messagebox.showerror("入力エラー", str(e))
            return
        # 単一動画URL → そのまま1行表示
        self._req = req
        self._clear_rows()
        self._add_row(VideoEntry(1, req.video_id, f"この動画（{req.video_id}）", req.url, None), checked=True)
        self.status.configure(text="動画を1本読み込みました")

    def _list_worker(self, url: str, req: DownloadRequest) -> None:
        try:
            entries = list_channel_videos(url, req)
            self._jobs.put(("listed", entries))
        except Exception as e:  # noqa: BLE001 (UIへそのまま出す)
            self._jobs.put(("error", f"一覧の取得に失敗: {e}"))

    def _on_download(self) -> None:
        if not self._req:
            messagebox.showinfo("先に読み込み", "URL を読み込んでください")
            return
        selected = [row for _, var, row in self._rows if var.get()]
        if not selected:
            messagebox.showinfo("選択", "ダウンロードする動画にチェックを入れてください")
            return
        Path(self._req.output_dir).mkdir(parents=True, exist_ok=True)
        self._set_busy(True, f"{len(selected)} 本をダウンロード中…")
        self._spawn(self._download_worker, selected)

    def _download_worker(self, entries: list[VideoEntry]) -> None:
        assert self._req
        ok = 0
        total = len(entries)
        for i, entry in enumerate(entries, 1):
            req = DownloadRequest(
                url=entry.url,
                video_id=entry.video_id,
                auth=self._req.auth,
                output_dir=self._req.output_dir,
            )

            def report(s: str, base: int = i - 1) -> None:
                self._jobs.put(("progress", (base + _pct(s)) / total))

            try:
                download(req, on_progress=report)
                ok += 1
            except Exception as err:  # noqa: BLE001 (1本失敗しても続行)
                self._jobs.put(("log", f"失敗 [{entry.video_id}]: {err}"))
        self._jobs.put(("done", f"{ok}/{len(entries)} 本 完了（保存先: {self._req.output_dir}）"))

    def _clear_rows(self) -> None:
        for cb, _, _ in self._rows:
            cb.destroy()
        self._rows.clear()

    def _add_row(self, entry: VideoEntry, checked: bool) -> None:
        var = tk.BooleanVar(value=checked)
        cb = ttk.Checkbutton(
            self._inner,
            variable=var,
            text=f"[{entry.index:>3}] {_fmt_duration(entry.duration)}  {entry.title}",
        )
        cb.pack(anchor="w", padx=6, pady=1)
        self._rows.append((cb, var, entry))

    def _set_busy(self, busy: bool, msg: str) -> None:
        self.go_btn.configure(state="disabled" if busy else "normal")
        self.status.configure(text=msg)

    # --- ワーカー→UI 橋渡し ---------------------------------------------

    def _drain_jobs(self) -> None:
        try:
            while True:
                kind, payload = self._jobs.get_nowait()
                if kind == "listed":
                    self._clear_rows()
                    for e in payload:
                        self._add_row(e, checked=False)
                    self._set_busy(False, f"{len(payload)} 本見つかりました。チェックして開始を押してね")
                elif kind == "progress":
                    self.progress.configure(value=payload * 100)
                elif kind == "done":
                    self.progress.configure(value=100)
                    self._set_busy(False, payload)
                    messagebox.showinfo("完了", payload)
                elif kind == "error":
                    self._set_busy(False, "エラーで停止しました")
                    messagebox.showerror("エラー", payload)
                elif kind == "log":
                    self.status.configure(text=payload)
        except queue.Empty:
            pass
        self.after(100, self._drain_jobs)

    def _spawn(self, fn, *args) -> None:
        self._worker = threading.Thread(target=fn, args=args, daemon=True)
        self._worker.start()


def _pct(progress_text: str) -> float:
    """downloader.on_progress の文言から 0..1 を取り出す（"12.3%" 形式）。"""
    text = progress_text.strip().rstrip("%")
    if "%" in progress_text or "." in text:
        try:
            return min(max(float(text) / 100.0, 0.0), 1.0)
        except ValueError:
            return 0.0
    return 0.0


def main() -> int:
    App().mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
