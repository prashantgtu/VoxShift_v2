#!/usr/bin/env python3
"""
VoxShift Video — Voice Changer for Instagram & YouTube
=======================================================
Record your video normally, then run this tool to change
your voice before uploading.

No API keys. No cloud. No subscription. Works 100% offline.

Run:
    python main.py
Or:
    run.bat
"""

import sys
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def _check_python():
    if sys.version_info < (3, 9):
        print(f"ERROR: Python 3.9+ required. You have {sys.version}")
        sys.exit(1)


def _check_imports():
    missing = []
    for pkg in ("customtkinter", "pedalboard", "numpy", "PIL"):
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)
    if missing:
        print("=" * 55)
        print("  VoxShift Video: Missing required packages")
        print("=" * 55)
        print(f"  Missing: {', '.join(missing)}")
        print()
        print("  Fix: run  install.bat")
        print("=" * 55)
        input("\nPress Enter to exit…")
        sys.exit(1)


def main():
    _check_python()
    _check_imports()

    import customtkinter as ctk
    from src.gui.app import VoxShiftVideoApp

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    app = VoxShiftVideoApp()

    icon_path = os.path.join(ROOT, "assets", "icon.ico")
    if os.path.exists(icon_path):
        try:
            app.iconbitmap(icon_path)
        except Exception:
            pass

    app.mainloop()


if __name__ == "__main__":
    main()
