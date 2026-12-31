# -*- mode: python ; coding: utf-8 -*-

import os
extras = [('updater_config.json', '.')] if os.path.exists('updater_config.json') else []

a = Analysis(
    ['script.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('data/*.json',        'data'),       # JSONs de dados
        ('assets/*',           'assets'),     # imagens e ícone
        ('assets/images/*',    'assets/images'),
        ('version.json',       '.' ),
    ] + extras,
    hiddenimports=['_socket', 'socket', 'multiprocessing', 'multiprocessing.pool', 'multiprocessing.util'],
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
    [],
    exclude_binaries=True,
    name='script',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets\\lk_optimized.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='script',
)