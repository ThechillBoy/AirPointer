# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_dynamic_libs
import os
from pathlib import Path

a = Analysis(
    ["main.py"],
    binaries=collect_dynamic_libs("mediapipe"),
    datas=[("assets/hand_landmarker.task", "assets")],
    hiddenimports=["mediapipe.tasks.c", "PySide6.QtSvg"],
    hooksconfig={"matplotlib": {"backends": ["Agg"]}},
    excludes=["tkinter", "IPython", "pytest", "mediapipe.tasks.python.test"],
)
# Plotting examples include unrelated photographs. Only runtime data belongs here.
a.datas = [entry for entry in a.datas
           if "sample_data" not in Path(entry[0]).parts]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="AirPointer",
          console=False, icon="assets/AirPointer.ico", upx=False)
coll = COLLECT(exe, a.binaries, a.datas, name="AirPointer", upx=False)

# Keep the folder build for replaceable DLLs and offer a self-contained download.
notices = Path(os.environ["AIRPOINTER_NOTICES"])
extra = [(str(p.relative_to(notices)), str(p), "DATA")
         for p in notices.rglob("*") if p.is_file()]
portable = EXE(pyz, a.scripts, a.binaries, a.datas, extra, name="AirPointer-Windows-x64",
               console=False, icon="assets/AirPointer.ico", upx=False)
