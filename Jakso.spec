# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['C:/Users/PROTODEUS/Documents/Programacion/Jakso - Open Code/main.py'],
    pathex=[],
    binaries=[],
    datas=[('assets', 'assets'), ('C:/Users/PROTODEUS/Documents/Programacion/Jakso - Open Code/app/maintenance/repair_script.ps1', 'app/maintenance')],
    hiddenimports=['psutil', 'PySide6.QtSvg', 'PySide6.QtCore', 'PySide6.QtGui', 'PySide6.QtWidgets'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Jakso',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    uac_admin=True,
    icon=['C:/Users/PROTODEUS/Documents/Programacion/Jakso - Open Code/assets/logo/jakso.ico'],
)
