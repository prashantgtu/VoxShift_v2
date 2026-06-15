"""
VoxShift Video — Main Application Window
=========================================
Workflow:
  1. User drops / browses to a video file
  2. Picks a voice preset (8 options)
  3. Fine-tunes pitch, reverb, volume
  4. Clicks "Process Video"
  5. Progress bar → output file saved alongside original
  6. One-click to open the output folder

Supports: MP4, MOV, AVI, MKV, WebM — any format ffmpeg handles.
"""

from __future__ import annotations

import os
import sys
import threading
import tkinter as tk
import tempfile
from pathlib import Path
from typing import Optional

import customtkinter as ctk

# ── Ensure project root is on path ────────────────────────────────────────
ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.presets    import ALL_PRESETS, get_preset, VoicePreset
from src.settings   import settings
from src.processor  import VideoProcessor, make_preview
from src.ffmpeg_helper import get_video_info, extract_thumbnail, check_ffmpeg


# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
BG       = "#0F0F14"
PANEL    = "#16161E"
CARD     = "#1E1E28"
CARD_ON  = "#26263A"
ACCENT   = "#7C4DFF"
ACCENT2  = "#5C35CC"
OK       = "#4CAF50"
WARN     = "#FFC107"
ERR      = "#F44336"
TXT      = "#E8E8F0"
DIM      = "#7878A0"
BORDER   = "#2C2C40"

F_HEAD   = ("Segoe UI", 20, "bold")
F_TITLE  = ("Segoe UI", 13, "bold")
F_BODY   = ("Segoe UI", 12)
F_SMALL  = ("Segoe UI", 10)
F_MONO   = ("Consolas", 11)


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

class VoxShiftVideoApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("VoxShift Video — Voice Changer for Creators")
        self.geometry("900x640")
        self.minsize(820, 580)
        self.configure(fg_color=BG)

        self._video_path: Optional[str] = None
        self._processor  = VideoProcessor()
        self._processing = False
        self._thumb_tmp  = tempfile.mktemp(suffix=".jpg")

        # Active preset
        self._active_preset_id: str = settings.get("active_preset", "deep_male")
        self._preset_btns: dict     = {}

        self._build_ui()
        self._try_enable_dnd()

        # Deferred ffmpeg check
        self.after(600, self._check_ffmpeg)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ══════════════════════════════════════════════════════════════════════
    # UI Construction
    # ══════════════════════════════════════════════════════════════════════

    def _build_ui(self):
        # ── Header ────────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color=PANEL, height=54, corner_radius=0)
        hdr.pack(fill="x", side="top")
        hdr.pack_propagate(False)

        ctk.CTkLabel(
            hdr, text="🎬  VoxShift Video",
            font=F_HEAD, text_color=ACCENT, anchor="w",
        ).pack(side="left", padx=16, pady=10)

        ctk.CTkLabel(
            hdr, text="Voice Changer for Instagram & YouTube",
            font=F_SMALL, text_color=DIM,
        ).pack(side="left", padx=(0, 24))

        ctk.CTkButton(
            hdr, text="❓  How it works", width=120, height=30,
            fg_color=CARD, hover_color=CARD_ON, text_color=DIM, font=F_SMALL,
            command=self._show_help,
        ).pack(side="right", padx=12, pady=10)

        # ── Body (left + right) ───────────────────────────────────────────
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=(8, 0))
        body.columnconfigure(0, weight=3, minsize=270)
        body.columnconfigure(1, weight=5)
        body.rowconfigure(0, weight=1)

        left  = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=10)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        right = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=10)
        right.grid(row=0, column=1, sticky="nsew")

        self._build_left(left)
        self._build_right(right)

        # ── Footer / status bar ───────────────────────────────────────────
        self._build_footer()

    # ------------------------------------------------------------------
    # LEFT — file drop + info
    # ------------------------------------------------------------------

    def _build_left(self, parent):
        PAD = 14

        ctk.CTkLabel(
            parent, text="Input Video", font=F_TITLE,
            text_color=TXT, anchor="w",
        ).pack(fill="x", padx=PAD, pady=(14, 2))
        ctk.CTkFrame(parent, height=1, fg_color=BORDER).pack(fill="x", padx=PAD, pady=(0, 10))

        # ── Drop zone ────────────────────────────────────────────────────
        self._drop_frame = ctk.CTkFrame(
            parent,
            fg_color=CARD, corner_radius=12,
            border_width=2, border_color=BORDER,
            height=160,
        )
        self._drop_frame.pack(fill="x", padx=PAD, pady=(0, 10))
        self._drop_frame.pack_propagate(False)

        # Thumbnail image label (hidden until file loaded)
        self._thumb_lbl = ctk.CTkLabel(
            self._drop_frame, text="", image=None,
        )
        self._thumb_lbl.pack(expand=True, fill="both")

        # Drop zone text (shown when no file loaded)
        self._drop_inner = ctk.CTkFrame(self._drop_frame, fg_color="transparent")
        self._drop_inner.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            self._drop_inner,
            text="🎬",
            font=("Segoe UI", 36),
        ).pack()

        self._drop_lbl = ctk.CTkLabel(
            self._drop_inner,
            text="Drop video file here\nor click Browse",
            font=F_SMALL, text_color=DIM,
            justify="center",
        )
        self._drop_lbl.pack()

        ctk.CTkButton(
            parent,
            text="📂  Browse Video File",
            font=F_BODY, fg_color=ACCENT, hover_color=ACCENT2,
            height=36,
            command=self._browse_file,
        ).pack(fill="x", padx=PAD, pady=(0, 10))

        # ── File info panel ────────────────────────────────────────────
        ctk.CTkFrame(parent, height=1, fg_color=BORDER).pack(fill="x", padx=PAD, pady=(0, 8))

        self._info_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self._info_frame.pack(fill="x", padx=PAD)

        self._info_labels: dict[str, ctk.CTkLabel] = {}
        rows = [
            ("file",   "📁  File",       "—"),
            ("res",    "📐  Resolution", "—"),
            ("dur",    "🕐  Duration",   "—"),
            ("size",   "💾  Size",       "—"),
            ("audio",  "🔊  Audio",      "—"),
        ]
        for key, label, val in rows:
            row = ctk.CTkFrame(self._info_frame, fg_color="transparent")
            row.pack(fill="x", pady=1)
            ctk.CTkLabel(row, text=label, font=F_SMALL, text_color=DIM,
                         width=105, anchor="w").pack(side="left")
            lbl = ctk.CTkLabel(row, text=val, font=F_SMALL, text_color=TXT, anchor="w")
            lbl.pack(side="left")
            self._info_labels[key] = lbl

        # ── Output folder ─────────────────────────────────────────────
        ctk.CTkFrame(parent, height=1, fg_color=BORDER).pack(fill="x", padx=PAD, pady=(10, 8))

        ctk.CTkLabel(parent, text="💾  Save Output To",
                     font=F_SMALL, text_color=DIM, anchor="w",
                     ).pack(fill="x", padx=PAD)

        self._out_var = tk.StringVar(value="Same folder as video")
        self._out_menu = ctk.CTkOptionMenu(
            parent, variable=self._out_var,
            values=["Same folder as video", "Choose folder…"],
            fg_color=CARD, button_color=ACCENT2, button_hover_color=ACCENT,
            command=self._on_output_folder_change,
        )
        self._out_menu.pack(fill="x", padx=PAD, pady=(2, 14))

    # ------------------------------------------------------------------
    # RIGHT — presets + fine tuning
    # ------------------------------------------------------------------

    def _build_right(self, parent):
        PAD = 14

        ctk.CTkLabel(
            parent, text="Voice Preset", font=F_TITLE,
            text_color=TXT, anchor="w",
        ).pack(fill="x", padx=PAD, pady=(14, 2))
        ctk.CTkLabel(
            parent,
            text="Choose a voice style — works great with Hindi speech too",
            font=F_SMALL, text_color=DIM, anchor="w",
        ).pack(fill="x", padx=PAD, pady=(0, 4))
        ctk.CTkFrame(parent, height=1, fg_color=BORDER).pack(fill="x", padx=PAD, pady=(0, 8))

        # 4 columns × 2 rows of preset cards
        grid = ctk.CTkFrame(parent, fg_color="transparent")
        grid.pack(fill="x", padx=PAD, pady=(0, 8))
        for c in range(4):
            grid.columnconfigure(c, weight=1, uniform="col")

        for idx, preset in enumerate(ALL_PRESETS):
            r, c = divmod(idx, 4)
            btn  = self._make_preset_card(grid, preset)
            btn.grid(row=r, column=c, padx=3, pady=3, sticky="nsew")
            grid.rowconfigure(r, weight=1)

        # ── Fine tuning ───────────────────────────────────────────────
        ctk.CTkFrame(parent, height=1, fg_color=BORDER).pack(fill="x", padx=PAD, pady=(0, 10))

        ctk.CTkLabel(parent, text="Fine Tuning", font=F_TITLE,
                     text_color=TXT, anchor="w",
                     ).pack(fill="x", padx=PAD, pady=(0, 6))

        # Extra pitch slider
        self._pitch_var = tk.IntVar(value=settings.get("extra_pitch", 0))
        self._add_slider(
            parent, PAD,
            label="🎵  Extra Pitch",
            variable=self._pitch_var,
            from_=-12, to=12, steps=24,
            fmt=lambda v: f"{int(v):+d} st",
            tooltip="Additional semitone shift on top of the preset",
        )

        # Reverb mix slider
        self._reverb_var = tk.DoubleVar(value=max(0.0, settings.get("reverb_mix", 0.15)))
        self._add_slider(
            parent, PAD,
            label="🏛️  Reverb Mix",
            variable=self._reverb_var,
            from_=0.0, to=0.6, steps=60,
            fmt=lambda v: f"{int(v*100)}%",
            tooltip="How much reverb / room sound to add",
        )

        # Output volume slider
        self._vol_var = tk.DoubleVar(value=settings.get("output_volume_db", 0.0))
        self._add_slider(
            parent, PAD,
            label="🔊  Output Volume",
            variable=self._vol_var,
            from_=-12.0, to=+12.0, steps=24,
            fmt=lambda v: f"{v:+.0f} dB",
            tooltip="Boost or reduce the final volume",
        )

        # Reset fine tuning
        ctk.CTkButton(
            parent, text="↺  Reset to Defaults",
            fg_color=CARD, hover_color=CARD_ON, text_color=DIM,
            height=28, font=F_SMALL,
            command=self._reset_tuning,
        ).pack(padx=PAD, pady=(4, 14), anchor="e")

    def _make_preset_card(self, parent, preset: VoicePreset) -> ctk.CTkButton:
        btn = ctk.CTkButton(
            parent,
            text=f"{preset.icon}\n{preset.name}",
            font=("Segoe UI", 11, "bold"),
            fg_color=CARD,
            hover_color=CARD_ON,
            corner_radius=8,
            border_width=2,
            border_color=BORDER,
            text_color=TXT,
            height=70,
            command=lambda p=preset: self._select_preset(p.id),
        )
        self._preset_btns[preset.id] = btn
        return btn

    def _add_slider(self, parent, pad, label, variable, from_, to,
                    steps, fmt, tooltip=""):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=pad, pady=(0, 6))

        ctk.CTkLabel(row, text=label, font=F_SMALL, text_color=DIM,
                     width=130, anchor="w").pack(side="left")

        val_lbl = ctk.CTkLabel(row, text=fmt(variable.get()),
                               font=F_MONO, text_color=ACCENT, width=60)
        val_lbl.pack(side="right")

        def _update(v):
            val_lbl.configure(text=fmt(float(v)))

        slider = ctk.CTkSlider(
            row, variable=variable,
            from_=from_, to=to,
            number_of_steps=steps,
            button_color=ACCENT, button_hover_color=ACCENT2,
            command=_update,
        )
        slider.pack(side="left", fill="x", expand=True, padx=8)

    # ------------------------------------------------------------------
    # FOOTER
    # ------------------------------------------------------------------

    def _build_footer(self):
        footer = ctk.CTkFrame(self, fg_color=PANEL, height=100, corner_radius=0)
        footer.pack(fill="x", side="bottom", pady=(6, 0))
        footer.pack_propagate(False)

        # Top row: Preview + Process buttons
        btn_row = ctk.CTkFrame(footer, fg_color="transparent")
        btn_row.pack(fill="x", padx=14, pady=(10, 4))

        self._preview_btn = ctk.CTkButton(
            btn_row,
            text="▶  Preview (5 sec)",
            font=F_BODY, width=170, height=38,
            fg_color=CARD, hover_color=CARD_ON,
            text_color=TXT,
            command=self._run_preview,
        )
        self._preview_btn.pack(side="left", padx=(0, 10))

        self._process_btn = ctk.CTkButton(
            btn_row,
            text="⚡  Process Full Video",
            font=ctk.CTkFont(size=13, weight="bold"),
            width=220, height=38,
            fg_color=ACCENT, hover_color=ACCENT2,
            command=self._run_process,
        )
        self._process_btn.pack(side="left")

        self._cancel_btn = ctk.CTkButton(
            btn_row,
            text="✕  Cancel",
            font=F_BODY, width=90, height=38,
            fg_color="#444", hover_color="#555",
            command=self._cancel_processing,
            state="disabled",
        )
        self._cancel_btn.pack(side="left", padx=(8, 0))

        # Output path label
        self._output_lbl = ctk.CTkLabel(
            btn_row, text="", font=F_SMALL, text_color=DIM,
        )
        self._output_lbl.pack(side="left", padx=16)

        self._open_folder_btn = ctk.CTkButton(
            btn_row, text="📂  Open Folder",
            font=F_SMALL, width=110, height=30,
            fg_color=CARD, hover_color=CARD_ON, text_color=DIM,
            command=self._open_output_folder,
            state="disabled",
        )
        self._open_folder_btn.pack(side="right", padx=(0, 0))

        # Progress bar + status
        self._progress_var = tk.DoubleVar(value=0.0)
        self._progress_bar = ctk.CTkProgressBar(
            footer, variable=self._progress_var,
            progress_color=ACCENT,
            height=8, corner_radius=4,
        )
        self._progress_bar.pack(fill="x", padx=14, pady=(0, 4))
        self._progress_bar.set(0)

        self._status_lbl = ctk.CTkLabel(
            footer, text="Select a video file to get started",
            font=F_SMALL, text_color=DIM, anchor="w",
        )
        self._status_lbl.pack(fill="x", padx=14)

    # ══════════════════════════════════════════════════════════════════════
    # Preset selection
    # ══════════════════════════════════════════════════════════════════════

    def _select_preset(self, preset_id: str):
        self._active_preset_id = preset_id
        preset = get_preset(preset_id)

        # Update pitch slider to preset's natural default
        if preset.default_pitch_offset != 0:
            self._pitch_var.set(0)   # extra pitch on top is 0 (preset handles it)

        for pid, btn in self._preset_btns.items():
            if pid == preset_id:
                btn.configure(fg_color=CARD_ON, border_color=preset.color)
            else:
                btn.configure(fg_color=CARD, border_color=BORDER)

        settings.set("active_preset", preset_id)
        self._set_status(f"Preset: {preset.icon} {preset.name}")

    # ══════════════════════════════════════════════════════════════════════
    # File handling
    # ══════════════════════════════════════════════════════════════════════

    def _browse_file(self):
        from tkinter import filedialog
        last = settings.get("last_folder", "")
        path = filedialog.askopenfilename(
            title="Select Video File",
            initialdir=last or os.path.expanduser("~"),
            filetypes=[
                ("Video Files", "*.mp4 *.mov *.avi *.mkv *.webm *.flv *.wmv *.m4v"),
                ("All Files",   "*.*"),
            ],
        )
        if path:
            self._load_video(path)

    def _load_video(self, path: str):
        path = path.strip().strip("{}")   # tkinterdnd2 wraps paths in {}
        if not os.path.isfile(path):
            self._set_status(f"File not found: {path}", error=True)
            return

        self._video_path = path
        settings.set("last_folder", str(Path(path).parent))
        self._set_status("Reading video info…")
        self._output_lbl.configure(text="")
        self._open_folder_btn.configure(state="disabled")

        # Update drop zone label
        self._drop_lbl.configure(text=Path(path).name[:30], text_color=TXT)

        # Load info in background
        threading.Thread(target=self._load_info_async, args=(path,), daemon=True).start()

    def _load_info_async(self, path: str):
        info = get_video_info(path)

        # Extract thumbnail
        ok = extract_thumbnail(path, self._thumb_tmp, time_s=0.5, max_size=260)

        self.after(0, lambda: self._update_info_ui(info, ok))

    def _update_info_ui(self, info, has_thumb: bool):
        name = Path(info.path).name
        self._info_labels["file"].configure(text=name[:30] + ("…" if len(name)>30 else ""))
        self._info_labels["res"].configure(text=info.resolution_str or "—")
        self._info_labels["dur"].configure(text=info.duration_str or "—")
        self._info_labels["size"].configure(text=f"{info.size_mb:.1f} MB")
        self._info_labels["audio"].configure(
            text=f"{info.audio_sample_rate} Hz · {info.audio_channels}ch"
            if info.has_audio else "⚠ No audio track",
            text_color=ERR if not info.has_audio else TXT,
        )

        # Thumbnail
        if has_thumb and os.path.exists(self._thumb_tmp):
            try:
                from PIL import Image
                from customtkinter import CTkImage
                img = Image.open(self._thumb_tmp)
                w, h = img.size
                max_w, max_h = 240, 140
                scale = min(max_w/w, max_h/h)
                nw, nh = int(w*scale), int(h*scale)
                img = img.resize((nw, nh), Image.LANCZOS)
                ctk_img = CTkImage(light_image=img, dark_image=img, size=(nw, nh))
                self._thumb_lbl.configure(image=ctk_img)
                self._drop_inner.place_forget()   # hide drop text
            except Exception:
                pass

        if not info.has_audio:
            self._set_status("⚠ This video has no audio — nothing to process", error=True)
        else:
            self._set_status(f"Ready — {info.duration_str}  {info.resolution_str}")

    # ══════════════════════════════════════════════════════════════════════
    # Preview
    # ══════════════════════════════════════════════════════════════════════

    def _run_preview(self):
        if not self._video_path:
            self._set_status("Please select a video file first", error=True)
            return
        if self._processing:
            return

        preset = get_preset(self._active_preset_id)
        self._set_status("Generating preview…")
        self._preview_btn.configure(state="disabled", text="⏳  Generating…")

        def _worker():
            audio = make_preview(
                self._video_path, preset,
                preview_seconds=5.0,
                extra_pitch=self._pitch_var.get(),
                reverb_mix=self._reverb_var.get() if self._reverb_var.get() > 0 else -1.0,
                output_volume_db=self._vol_var.get(),
            )
            self.after(0, lambda: self._play_preview(audio))

        threading.Thread(target=_worker, daemon=True).start()

    def _play_preview(self, audio):
        self._preview_btn.configure(state="normal", text="▶  Preview (5 sec)")
        if audio is None:
            self._set_status("Preview failed — check ffmpeg is installed", error=True)
            return

        try:
            import sounddevice as sd
            info = get_video_info(self._video_path)
            sr = info.audio_sample_rate or 44100
            # audio shape: (channels, samples) → sounddevice wants (samples, channels)
            sd.play(audio.T, samplerate=sr)
            self._set_status("🔊 Playing preview… (5 seconds)")
        except ImportError:
            self._set_status("sounddevice not installed — cannot play preview", error=True)
        except Exception as exc:
            self._set_status(f"Playback error: {exc}", error=True)

    # ══════════════════════════════════════════════════════════════════════
    # Process full video
    # ══════════════════════════════════════════════════════════════════════

    def _run_process(self):
        if not self._video_path:
            self._set_status("Please select a video file first", error=True)
            return
        if self._processing:
            return

        output_path = self._build_output_path()
        if not output_path:
            return

        preset = get_preset(self._active_preset_id)

        self._processing = True
        self._process_btn.configure(state="disabled", text="⏳  Processing…")
        self._preview_btn.configure(state="disabled")
        self._cancel_btn.configure(state="normal")
        self._progress_bar.set(0)

        def _worker():
            self._processor.process(
                video_path=self._video_path,
                preset=preset,
                output_path=output_path,
                extra_pitch=self._pitch_var.get(),
                reverb_mix=self._reverb_var.get() if self._reverb_var.get() > 0 else -1.0,
                output_volume_db=self._vol_var.get(),
                on_progress=lambda frac, msg: self.after(
                    0, lambda f=frac, m=msg: self._on_progress(f, m)
                ),
                on_done=lambda r: self.after(
                    0, lambda res=r: self._on_done(res, output_path)
                ),
            )

        threading.Thread(target=_worker, daemon=True).start()

    def _build_output_path(self) -> Optional[str]:
        preset = get_preset(self._active_preset_id)
        src   = Path(self._video_path)
        stem  = src.stem
        suffix = f"_{preset.id}" if settings.get("suffix_preset_name", True) else "_voxshift"

        out_folder_setting = self._out_var.get()
        if out_folder_setting == "Same folder as video":
            folder = src.parent
        else:
            folder = Path(settings.get("output_folder", str(src.parent)))

        # Always output as MP4 (compatible with Instagram + YouTube)
        out_path = folder / f"{stem}{suffix}.mp4"

        # If output == input, add a number
        if str(out_path) == str(src):
            out_path = folder / f"{stem}{suffix}_1.mp4"

        return str(out_path)

    def _on_progress(self, frac: float, msg: str):
        self._progress_bar.set(frac)
        self._set_status(msg)

    def _on_done(self, result, output_path: str):
        self._processing = False
        self._process_btn.configure(state="normal", text="⚡  Process Full Video")
        self._preview_btn.configure(state="normal")
        self._cancel_btn.configure(state="disabled")

        if result.success:
            self._progress_bar.set(1.0)
            fname = Path(output_path).name
            t     = f"{result.elapsed_s:.1f}s"
            self._set_status(f"✔  Done in {t}  →  {fname}", ok=True)
            self._output_lbl.configure(
                text=f"✔ {fname}", text_color=OK,
            )
            self._open_folder_btn.configure(state="normal")
            self._last_output = output_path
        else:
            self._progress_bar.set(0)
            self._set_status(f"✗  {result.error}", error=True)

    def _cancel_processing(self):
        self._processor.cancel()
        self._cancel_btn.configure(state="disabled")
        self._set_status("Cancelling…")

    # ══════════════════════════════════════════════════════════════════════
    # Output folder
    # ══════════════════════════════════════════════════════════════════════

    def _on_output_folder_change(self, choice: str):
        if choice == "Choose folder…":
            from tkinter import filedialog
            folder = filedialog.askdirectory(title="Choose Output Folder")
            if folder:
                settings.set("output_folder", folder)
                label = Path(folder).name or folder
                if "Choose folder…" in self._out_menu.cget("values"):
                    vals = list(self._out_menu.cget("values"))
                    vals[-1] = folder
                    self._out_menu.configure(values=vals)
                self._out_var.set(folder)
            else:
                self._out_var.set("Same folder as video")

    def _open_output_folder(self):
        path = getattr(self, "_last_output", None)
        if path:
            folder = str(Path(path).parent)
            if os.name == "nt":
                os.startfile(folder)

    # ══════════════════════════════════════════════════════════════════════
    # DnD support
    # ══════════════════════════════════════════════════════════════════════

    def _try_enable_dnd(self):
        try:
            self._drop_frame.drop_target_register("DND_Files")    # type: ignore
            self._drop_frame.dnd_bind("<<Drop>>", self._on_drop)  # type: ignore
            self._drop_lbl.configure(text="Drop video here\nor click Browse")
        except Exception:
            # tkinterdnd2 not installed — show plain browse-only mode
            pass

    def _on_drop(self, event):
        path = event.data
        self._load_video(path)

    # ══════════════════════════════════════════════════════════════════════
    # Helpers
    # ══════════════════════════════════════════════════════════════════════

    def _reset_tuning(self):
        self._pitch_var.set(0)
        self._reverb_var.set(0.0)
        self._vol_var.set(0.0)

    def _set_status(self, msg: str, error: bool = False, ok: bool = False):
        color = ERR if error else (OK if ok else DIM)
        self._status_lbl.configure(text=msg, text_color=color)

    def _check_ffmpeg(self):
        ok, info = check_ffmpeg()
        if ok:
            self._set_status("Ready — ffmpeg found. Select a video file to start.")
        else:
            self._set_status(
                "⚠ ffmpeg not found — run install.bat first", error=True
            )

    def _show_help(self):
        win = ctk.CTkToplevel(self)
        win.title("How it works")
        win.geometry("480x380")
        win.lift()
        win.focus_force()

        ctk.CTkTextbox(win, width=440, height=320, font=F_BODY, wrap="word").pack(
            padx=20, pady=20, fill="both", expand=True
        )
        tb = win.winfo_children()[0]
        tb.insert("end", """HOW TO USE VoxShift Video
━━━━━━━━━━━━━━━━━━━━━━━━

1️⃣  RECORD your video as usual
    • Phone camera, screen recording, OBS — anything works
    • Speak normally in Hindi or any language

2️⃣  SELECT the video file
    • Click "Browse Video File"
    • Or drag-and-drop the video onto the drop zone

3️⃣  CHOOSE a voice preset
    • Deep Male — lower, authoritative voice
    • Soft Male — warm narrator voice
    • Female — higher pitched
    • Robot — sci-fi mechanical
    • Anime — cute, high-pitched
    • Radio/Phone — retro telephone effect
    • Villain/Dark — deep, dramatic

4️⃣  FINE TUNE (optional)
    • Extra Pitch: shift further up/down
    • Reverb Mix: add room echo
    • Output Volume: make louder/quieter

5️⃣  PROCESS
    • Click "⚡ Process Full Video"
    • Wait for the progress bar to complete
    • Output file saved alongside your original

6️⃣  UPLOAD
    • The output .mp4 is ready for
      Instagram Reels, YouTube, YouTube Shorts

TIP: Click "▶ Preview (5 sec)" first to hear
how your voice will sound before processing
the full video!
""")
        tb.configure(state="disabled")

    def _on_close(self):
        settings.set("active_preset",    self._active_preset_id)
        settings.set("extra_pitch",      self._pitch_var.get())
        settings.set("reverb_mix",       self._reverb_var.get())
        settings.set("output_volume_db", self._vol_var.get())
        settings.set("window_geometry",  self.geometry())
        settings.save()
        self.destroy()
