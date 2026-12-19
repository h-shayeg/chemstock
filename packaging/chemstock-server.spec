# PyInstaller recipe for the bundled server (see packaging/README.md).
# Run from the repository root, after "pip install ." in the same Python:
#
#   pyinstaller packaging/chemstock-server.spec --noconfirm \
#       --distpath packaging/build --workpath packaging/build/work
#
# Result: packaging/build/server/chemstock-server(.exe) plus its _internal folder.
# A folder ("onedir") rather than one big file: it starts faster and antivirus
# programs flag it less often.

from pathlib import Path

from PyInstaller.utils.hooks import (
    collect_all,
    collect_data_files,
    collect_dynamic_libs,
    collect_submodules,
    copy_metadata,
)

ROOT = Path(SPECPATH).parent  # SPECPATH is set by PyInstaller

# Files the program reads at run time: the migrations, and the web pages'
# templates, style sheet and font.
datas = [(str(ROOT / "migrations"), "migrations")]
datas += collect_data_files("chemstock")
datas += copy_metadata("chemstock")  # the version number the API reports
binaries = []

# Modules imported by name at run time, which PyInstaller cannot see.
hiddenimports = (
    collect_submodules("chemstock")
    + collect_submodules("uvicorn")
    + collect_submodules("alembic", filter=lambda name: ".testing" not in name)
    + ["sqlalchemy.dialects.postgresql.psycopg"]
)
# Packages with compiled parts: the database driver and password hashing.
for package in ("psycopg", "argon2", "_argon2_cffi_bindings"):
    package_datas, package_binaries, package_hiddenimports = collect_all(package)
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_hiddenimports
# psycopg's fast compiled driver. psycopg_binary refuses to be imported on its
# own, so its parts are named here. If it still fails to load, psycopg falls
# back to its pure-Python driver with the bundled PostgreSQL's libpq; the
# server log says which one runs.
hiddenimports += ["psycopg_binary", "psycopg_binary.pq", "psycopg_binary._psycopg"]
binaries += collect_dynamic_libs("psycopg_binary")

a = Analysis(
    [str(ROOT / "packaging" / "server_entry.py")],
    pathex=[str(ROOT / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "pytest", "IPython"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="chemstock-server",
    console=True,  # the Windows shell hides the window (CREATE_NO_WINDOW)
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="server", upx=False)
