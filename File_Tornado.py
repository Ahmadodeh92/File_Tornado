#!/usr/bin/env python3
"""
Backup & Restore Utility
(Standalone version – stripped from multi-app suite)
"""

import threading
import shutil
import time
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from datetime import timedelta
import math


# -------------------
# Helpers
# -------------------
def ensure_unique_path(dst_dir: Path, filename: str) -> Path:
    """Ensure no overwrite occurs by adding _1, _2, etc. if needed."""
    candidate = dst_dir / filename
    if not candidate.exists():
        return candidate
    stem, suffix = Path(filename).stem, Path(filename).suffix
    i = 1
    while True:
        candidate = dst_dir / f"{stem}_{i}{suffix}"
        if not candidate.exists():
            return candidate
        i += 1


def format_seconds(seconds: float) -> str:
    """Format ETA seconds as HH:MM:SS."""
    if seconds is None or seconds < 0 or math.isinf(seconds):
        return "N/A"
    return str(timedelta(seconds=int(seconds)))


# -------------------
# Collapsible panel
# -------------------
class Collapsible(tk.Frame):
    def __init__(self, parent, text=""):
        super().__init__(parent, bg="#ffffff", bd=1, relief="flat")
        self._open = tk.BooleanVar(value=False)
        
        self.header = tk.Frame(self, bg="#f8f9fa", height=32)
        self.header.pack(fill=tk.X)
        self.header.pack_propagate(False)

        self.toggle_btn = tk.Button(
            self.header, text="▶", font=("Segoe UI", 10),
            command=self._toggle, relief="flat", bg="#f8f9fa", 
            activebackground="#e9ecef", fg="#495057", width=2
        )
        self.toggle_btn.pack(side=tk.LEFT, padx=2)
        
        tk.Label(
            self.header, text=text, font=("Segoe UI", 9, "bold"), 
            bg="#f8f9fa", fg="#212529"
        ).pack(side=tk.LEFT, padx=5)
        
        self.container = tk.Frame(self, bg="#ffffff")

    def _toggle(self):
        if self._open.get():
            self.container.forget()
            self._open.set(False)
            self.toggle_btn.config(text="▶")
        else:
            self.container.pack(fill=tk.X, padx=10, pady=5)
            self._open.set(True)
            self.toggle_btn.config(text="▼")


# -------------------
# Backup / Restore Frame
# -------------------
class BackupRestoreApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("File Tornado - Backup & Restore")
        self.geometry("1100x750")
        self.minsize(1000, 700)
        self.configure(bg="#f5f6f7")
        
        self._setup_styles()
        self._build_ui()

    def _setup_styles(self):
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        # Configure colors
        bg_color = "#f5f6f7"
        primary_color = "#0078d4"
        
        self.style.configure("TFrame", background=bg_color)
        self.style.configure("TLabel", background=bg_color, font=("Segoe UI", 10))
        self.style.configure("Header.TLabel", font=("Segoe UI", 18, "bold"), foreground="#201f1e")
        
        self.style.configure("Action.TButton", font=("Segoe UI", 10, "bold"), padding=10)
        self.style.configure("TCheckbutton", background=bg_color, font=("Segoe UI", 10))
        
        self.style.configure("Card.TLabelframe", background="#ffffff", relief="flat", borderwidth=1)
        self.style.configure("Card.TLabelframe.Label", font=("Segoe UI", 10, "bold"), foreground="#444")

    def _build_ui(self):
        # Header
        header_frame = tk.Frame(self, bg="#ffffff", height=70, bd=0, highlightthickness=1, highlightbackground="#e1e1e1")
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)
        
        tk.Label(
            header_frame, text="File Tornado", font=("Segoe UI", 20, "bold"),
            bg="#ffffff", fg="#0078d4"
        ).pack(side=tk.LEFT, padx=25, pady=10)
        
        tk.Label(
            header_frame, text="Backup & Restore Utility", font=("Segoe UI", 10),
            bg="#ffffff", fg="#605e5c"
        ).pack(side=tk.LEFT, pady=(18, 10))

        main_content = tk.Frame(self, bg="#f5f6f7")
        main_content.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Left Column
        left_col = tk.Frame(main_content, bg="#f5f6f7")
        left_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Variables
        self.src_var = tk.StringVar()
        self.dst_var = tk.StringVar()
        self.mode_var = tk.StringVar(value="copy")
        self.full_backup_var = tk.BooleanVar(value=False)
        self.progress_pct_var = tk.StringVar(value="0%")
        self.eta_var = tk.StringVar(value="ETA: N/A")
        self.current_file_var = tk.StringVar(value="Ready")

        # Configuration Card
        config_card = ttk.LabelFrame(left_col, text=" Configuration ", style="Card.TLabelframe")
        config_card.pack(fill=tk.X, pady=(0, 15))
        
        inner_config = tk.Frame(config_card, bg="#ffffff", padx=15, pady=15)
        inner_config.pack(fill=tk.X)

        # Source
        src_row = tk.Frame(inner_config, bg="#ffffff")
        src_row.pack(fill=tk.X, pady=5)
        tk.Label(src_row, text="Source Folder", bg="#ffffff", font=("Segoe UI", 9, "bold"), fg="#605e5c").pack(anchor="w")
        
        src_input_row = tk.Frame(src_row, bg="#ffffff")
        src_input_row.pack(fill=tk.X)
        ttk.Entry(src_input_row, textvariable=self.src_var).pack(side=tk.LEFT, fill=tk.X, expand=True, pady=5)
        ttk.Button(src_input_row, text="Browse", width=10, command=self._select_source).pack(side=tk.LEFT, padx=(5, 0))

        # Destination
        dst_row = tk.Frame(inner_config, bg="#ffffff")
        dst_row.pack(fill=tk.X, pady=10)
        tk.Label(dst_row, text="Destination Folder", bg="#ffffff", font=("Segoe UI", 9, "bold"), fg="#605e5c").pack(anchor="w")
        
        dst_input_row = tk.Frame(dst_row, bg="#ffffff")
        dst_input_row.pack(fill=tk.X)
        ttk.Entry(dst_input_row, textvariable=self.dst_var).pack(side=tk.LEFT, fill=tk.X, expand=True, pady=5)
        ttk.Button(dst_input_row, text="Browse", width=10, command=self._select_dest).pack(side=tk.LEFT, padx=(5, 0))

        # Options
        opt_row = tk.Frame(inner_config, bg="#ffffff")
        opt_row.pack(fill=tk.X, pady=(10, 0))
        ttk.Checkbutton(
            opt_row, text="Full Backup (Include all file types)", 
            variable=self.full_backup_var
        ).pack(side=tk.LEFT)

        # Progress Card
        progress_card = ttk.LabelFrame(left_col, text=" Progress ", style="Card.TLabelframe")
        progress_card.pack(fill=tk.X, pady=(0, 15))
        
        inner_prog = tk.Frame(progress_card, bg="#ffffff", padx=15, pady=15)
        inner_prog.pack(fill=tk.X)

        status_row = tk.Frame(inner_prog, bg="#ffffff")
        status_row.pack(fill=tk.X, pady=(0, 5))
        tk.Label(status_row, textvariable=self.current_file_var, bg="#ffffff", font=("Segoe UI", 9), fg="#605e5c").pack(side=tk.LEFT)
        tk.Label(status_row, textvariable=self.progress_pct_var, bg="#ffffff", font=("Segoe UI", 10, "bold"), fg="#0078d4").pack(side=tk.RIGHT)

        self.progress = ttk.Progressbar(inner_prog, orient=tk.HORIZONTAL, mode="determinate")
        self.progress.pack(fill=tk.X, pady=5)
        
        tk.Label(inner_prog, textvariable=self.eta_var, bg="#ffffff", font=("Segoe UI", 9), fg="#605e5c").pack(anchor="e")

        # Log Card
        log_card = ttk.LabelFrame(left_col, text=" Activity Log ", style="Card.TLabelframe")
        log_card.pack(fill=tk.BOTH, expand=True)
        
        log_inner = tk.Frame(log_card, bg="#ffffff", padx=2, pady=2)
        log_inner.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = tk.Text(
            log_inner, height=10, wrap=tk.NONE, state=tk.DISABLED, 
            font=("Consolas", 9), bg="#fafafa", fg="#333", borderwidth=0
        )
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        vscroll = ttk.Scrollbar(log_inner, orient=tk.VERTICAL, command=self.log_text.yview)
        vscroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=vscroll.set)

        # Right Column (Extensions)
        right_col = tk.Frame(main_content, bg="#f5f6f7", width=300)
        right_col.pack(side=tk.RIGHT, fill=tk.Y, padx=(20, 0))
        right_col.pack_propagate(False)

        ext_card = ttk.LabelFrame(right_col, text=" File Types ", style="Card.TLabelframe")
        ext_card.pack(fill=tk.BOTH, expand=True)

        self.right_canvas = tk.Canvas(ext_card, bg="#ffffff", highlightthickness=0)
        self.right_scroll = ttk.Scrollbar(ext_card, orient=tk.VERTICAL, command=self.right_canvas.yview)
        self.right_canvas.configure(yscrollcommand=self.right_scroll.set)
        
        self.right_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.right_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.ext_frame = tk.Frame(self.right_canvas, bg="#ffffff")
        self.right_canvas.create_window((0, 0), window=self.ext_frame, anchor="nw", width=280)
        
        self.ext_frame.bind("<Configure>", lambda e: self.right_canvas.configure(scrollregion=self.right_canvas.bbox("all")))

        # Controls Footer
        footer = tk.Frame(self, bg="#ffffff", height=80, bd=0, highlightthickness=1, highlightbackground="#e1e1e1")
        footer.pack(fill=tk.X, side=tk.BOTTOM)
        footer.pack_propagate(False)
        
        btn_container = tk.Frame(footer, bg="#ffffff")
        btn_container.pack(expand=True)

        self.start_btn = tk.Button(
            btn_container, text="START BACKUP", font=("Segoe UI", 10, "bold"),
            bg="#0078d4", fg="white", activebackground="#005a9e", activeforeground="white",
            relief="flat", width=20, pady=10, command=self._start
        )
        self.start_btn.pack(side=tk.LEFT, padx=10)
        
        self.pause_btn = tk.Button(
            btn_container, text="PAUSE", font=("Segoe UI", 10, "bold"),
            bg="#f3f2f1", fg="#323130", activebackground="#edebe9",
            relief="flat", width=15, pady=10, state=tk.DISABLED, command=self._toggle_pause
        )
        self.pause_btn.pack(side=tk.LEFT, padx=10)
        
        self.stop_btn = tk.Button(
            btn_container, text="STOP", font=("Segoe UI", 10, "bold"),
            bg="#f3f2f1", fg="#a4262c", activebackground="#fde7e9",
            relief="flat", width=15, pady=10, state=tk.DISABLED, command=self._stop
        )
        self.stop_btn.pack(side=tk.LEFT, padx=10)

        # File categories data
        self.categories = {
            "Documents": [".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".rtf", ".odt", ".md", ".csv"],
            "Audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma"],
            "Video": [".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm", ".m4v"],
            "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".svg", ".heic", ".heif"],
            "Compressed": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"],
            "Executables": [".exe", ".msi", ".apk", ".jar"],
        }

        self.ext_vars = {cat: {ext: tk.BooleanVar(value=False) for ext in exts} for cat, exts in self.categories.items()}
        self.cat_all_vars = {cat: tk.BooleanVar(value=False) for cat in self.categories.keys()}

        for cat in self.categories:
            cframe = Collapsible(self.ext_frame, text=cat)
            cframe.pack(fill=tk.X, pady=1)
            
            tk.Checkbutton(
                cframe.container, text="Select All", variable=self.cat_all_vars[cat],
                command=lambda c=cat: self._on_cat_select(c), bg="#ffffff",
                font=("Segoe UI", 9, "italic"), fg="#0078d4", activebackground="#ffffff"
            ).grid(row=0, column=0, sticky="w", pady=(0, 5))
            
            for i, ext in enumerate(self.categories[cat], start=1):
                tk.Checkbutton(
                    cframe.container, text=ext, variable=self.ext_vars[cat][ext],
                    command=self._on_individual_toggle, bg="#ffffff",
                    activebackground="#ffffff", font=("Segoe UI", 9)
                ).grid(row=(i - 1) // 3 + 1, column=(i - 1) % 3, sticky="w", padx=2, pady=1)

    # -------------------
    # Handlers
    # -------------------
    def _on_cat_select(self, cat):
        val = self.cat_all_vars[cat].get()
        for ext, var in self.ext_vars[cat].items():
            var.set(val)

    def _on_individual_toggle(self):
        pass

    def _log_append(self, text):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, text + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def get_selected_exts(self):
        sels = set()
        for cat, exts in self.ext_vars.items():
            for ext, var in exts.items():
                if var.get():
                    sels.add(ext.lower())
        return sels

    def _select_source(self):
        folder = filedialog.askdirectory(title="Select Source Folder")
        if folder:
            self.src_var.set(folder)

    def _select_dest(self):
        folder = filedialog.askdirectory(title="Select Destination Folder")
        if folder:
            self.dst_var.set(folder)

    def _start(self):
        src = self.src_var.get()
        dst = self.dst_var.get()
        if not src or not dst:
            messagebox.showerror("Error", "Select source and destination")
            return
        self.start_btn.config(state=tk.DISABLED)
        self.pause_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.NORMAL)
        self.stop_event = threading.Event()
        self.pause_flag = threading.Event()
        self.worker_thread = threading.Thread(
            target=self._worker, args=(src, dst), daemon=True
        )
        self.worker_thread.start()

    def _toggle_pause(self):
        if self.pause_flag.is_set():
            self.pause_flag.clear()
            self.pause_btn.config(text="Pause")
        else:
            self.pause_flag.set()
            self.pause_btn.config(text="Resume")

    def _stop(self):
        if hasattr(self, "stop_event") and self.stop_event:
            self.stop_event.set()
        self.start_btn.config(state=tk.NORMAL)
        self.pause_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.DISABLED)

    def _worker(self, src, dst):
        src_path = Path(src)
        dst_path = Path(dst)
        exts = self.get_selected_exts() if not self.full_backup_var.get() else None
        all_files = [
            f
            for f in src_path.rglob("*")
            if f.is_file() and (exts is None or f.suffix.lower() in exts)
        ]
        total = len(all_files)
        start = time.time()
        for i, f in enumerate(all_files, 1):
            if hasattr(self, "stop_event") and self.stop_event.is_set():
                break
            while hasattr(self, "pause_flag") and self.pause_flag.is_set():
                time.sleep(0.2)
            dst_file = ensure_unique_path(dst_path, f.name)
            try:
                if self.mode_var.get() == "copy":
                    shutil.copy2(f, dst_file)
                else:
                    shutil.move(f, dst_file)
            except Exception as e:
                self._log_append(f"Error copying {f}: {e}")
                continue
            self._log_append(f"{f} → {dst_file}")
            pct = int(i / total * 100)
            self.progress["value"] = pct
            self.progress_pct_var.set(f"{pct}%")
            elapsed = time.time() - start
            remaining = (elapsed / i) * (total - i)
            self.eta_var.set(format_seconds(remaining))
        self._log_append("Operation Completed")
        self.start_btn.config(state=tk.NORMAL)
        self.pause_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.DISABLED)


# -------------------
# Run
# -------------------
if __name__ == "__main__":
    app = BackupRestoreApp()
    app.mainloop()
