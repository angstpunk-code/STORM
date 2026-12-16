# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['E:/Projects/STORM/src/main.py'],
    pathex=['E:/Projects/STORM/src'],
    binaries=[],
    datas=[],
    hiddenimports=['storm_icon', 'smaug_parser', 'smaug_tables', 'smaug_validator', 'smaug_helpers', 'smaug_dialogs', 'smaug_map', 'smaug_advanced_widgets', 'smaug_affects', 'smaug_combat_widgets', 'smaug_color', 'smaug_extra_selectors', 'smaug_item_values', 'smaug_mud_loader', 'smaug_wheel_guard', 'smaug_reports', 'smaug_populate', 'smaug_walkthrough'],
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
    name='STORM',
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
    icon=['E:/Projects/STORM/src/storm.ico'],
)
