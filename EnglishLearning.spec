# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path

ROOT = Path(SPECPATH)

a = Analysis(
    [str(ROOT / "launcher.py")],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=[
        (str(ROOT / "data" / "curriculum_pack.json"), "data"),
        (str(ROOT / "data" / "vocabulary_pack.json"), "data"),
        (str(ROOT / "assets" / "app_logo.png"), "assets"),
        (str(ROOT / "assets" / "app_icon.ico"), "assets"),
        (str(ROOT / "manifest.json"), "."),
    ],
    hiddenimports=[
        "english_learning",
        "english_learning.ui.main_window",
        "sounddevice",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["torch", "tensorflow", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="EnglishLearning",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=str(ROOT / "assets" / "app_icon.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="EnglishLearning",
)
