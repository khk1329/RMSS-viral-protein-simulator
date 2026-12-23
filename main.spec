# -*- mode: python ; coding: utf-8 -*-

# parasail ships compiled DLLs, so they have to be collected by hand when freezing.
# The error is swallowed so the build still works where parasail is not installed.
try:
    from PyInstaller.utils.hooks import collect_all
    parasail_datas, parasail_binaries, parasail_hiddenimports = collect_all('parasail')
except Exception:
    parasail_datas, parasail_binaries, parasail_hiddenimports = [], [], []

# scipy is pulled in indirectly by the tree drawing code, and recent scipy
# versions are only partly picked up by the default hook, which leaves the
# frozen app unable to import its extension modules. Collect it in full.
try:
    from PyInstaller.utils.hooks import collect_all as _collect_all
    scipy_datas, scipy_binaries, scipy_hiddenimports = _collect_all('scipy')
except Exception:
    scipy_datas, scipy_binaries, scipy_hiddenimports = [], [], []

# Biopython reads substitution matrices from data files next to its modules,
# so those files have to travel with the frozen app as well.
try:
    from PyInstaller.utils.hooks import collect_all as _collect_all_bio
    bio_datas, bio_binaries, bio_hiddenimports = _collect_all_bio('Bio')
except Exception:
    bio_datas, bio_binaries, bio_hiddenimports = [], [], []


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=parasail_binaries + scipy_binaries + bio_binaries,
    datas=parasail_datas + scipy_datas + bio_datas,
    hiddenimports=(
        parasail_hiddenimports
        + scipy_hiddenimports
        + bio_hiddenimports
        + ['nj_tree', 'openpyxl']
    ),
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
    name='RMSS_viral_protein_simulator_ver4.0',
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
)
