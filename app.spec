# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
import sys

project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from app.framework.generated_plugin_imports import PLUGIN_HIDDEN_IMPORTS

block_cipher = None

a = Analysis(
    ['app/main.py'],
    pathex=[str(project_root)],
    binaries=[],
    datas=[
        (str(project_root / 'app' / 'resources'), 'app/resources'),
        (str(project_root / 'app' / 'scripts'), 'app/scripts'),
    ],
    hiddenimports=PLUGIN_HIDDEN_IMPORTS + ['app.framework.executor'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='LaunchBox',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
)
