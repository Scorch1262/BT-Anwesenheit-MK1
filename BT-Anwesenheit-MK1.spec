# -*- mode: python -*-
# PyInstaller: Windows = eine einzelne exe, macOS = .app
import sys

from PyInstaller.utils.hooks import collect_submodules

sys.path.insert(0, SPECPATH)
from anwesenheit import APP_NAME, APP_VERSION

versteckt = collect_submodules("bleak")
if sys.platform == "win32":
    versteckt += collect_submodules("winrt")
elif sys.platform == "darwin":
    versteckt += ["IOBluetooth"]

a = Analysis(["app.py"], hiddenimports=versteckt, datas=[("icon.png", ".")], excludes=["tkinter"])
pyz = PYZ(a.pure)

if sys.platform == "darwin":
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name=APP_NAME, console=False)
    coll = COLLECT(exe, a.binaries, a.datas, name=APP_NAME)
    app = BUNDLE(coll, name=APP_NAME + ".app", icon="icon.icns", bundle_identifier="de.anwesenheit.mk1",
                 version=APP_VERSION, info_plist={
                     "NSBluetoothAlwaysUsageDescription":
                         "Erkennt die eingetragenen Geräte für die Anwesenheit im Smarthome.",
                     "LSUIElement": True,  # läuft ohne Dock-Symbol, Bedienung im Browser
                     "LSAppNapIsDisabled": True,
                 })
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name=APP_NAME, console=True, icon="icon.ico", upx=False)
