"""
JAKSO - Automated Distribution Builder
Builds:
1. Standard distribution (--onedir) in dist/Jakso
2. Standalone portable executable (--onefile) in portable/Jakso.exe
"""

import os
import shutil
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIST_DIR = os.path.join(BASE_DIR, "dist")
BUILD_DIR = os.path.join(BASE_DIR, "build")
PORTABLE_DIR = os.path.join(BASE_DIR, "portable")
ICON_PATH = os.path.join(BASE_DIR, "assets", "logo", "jakso.ico")
REPAIR_SCRIPT_PATH = os.path.join(BASE_DIR, "app", "maintenance", "repair_script.ps1")
MAIN_SCRIPT = os.path.join(BASE_DIR, "main.py")


def _common_pyinstaller_args() -> list[str]:
    """Return shared PyInstaller arguments for both onedir and onefile builds."""
    args = [
        "--name=Jakso",
        "--windowed",
        "--add-data=assets;assets",
        "--hidden-import=psutil",
        "--hidden-import=PySide6.QtSvg",
        "--hidden-import=PySide6.QtCore",
        "--hidden-import=PySide6.QtGui",
        "--hidden-import=PySide6.QtWidgets",
        "--uac-admin",
        "--clean",
        "--noconfirm",
    ]
    if os.path.isfile(REPAIR_SCRIPT_PATH):
        args.append(f"--add-data={REPAIR_SCRIPT_PATH};app/maintenance")
    if os.path.isfile(ICON_PATH):
        args.append(f"--icon={ICON_PATH}")
    return args


def _clean_temp_build_files():
    """Remove intermediate build/ directory and temporary spec files."""
    if os.path.isdir(BUILD_DIR):
        shutil.rmtree(BUILD_DIR, ignore_errors=True)


def build_onedir() -> bool:
    """Step 1: Build standard distribution in dist/Jakso."""
    print("=" * 60)
    print("[1/2] Iniciando compilación estándar (--onedir) en dist/Jakso...")
    print("=" * 60)

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onedir",
        *_common_pyinstaller_args(),
        MAIN_SCRIPT,
    ]

    print("Comando:", " ".join(cmd))
    res = subprocess.run(cmd, cwd=BASE_DIR)
    if res.returncode != 0:
        print("\n[ERROR] Falló la compilación estándar (--onedir) de PyInstaller.")
        return False

    print(f"\n[OK] Distribución estándar generada en: {os.path.join(DIST_DIR, 'Jakso')}")
    return True


def build_portable_onefile() -> bool:
    """Step 2: Clean portable/ and build standalone Jakso.exe (--onefile)."""
    print("\n" + "=" * 60)
    print("[2/2] Generando ejecutable portable (--onefile) en portable/Jakso.exe...")
    print("=" * 60)

    # Clean/recreate portable/ to avoid stale DLLs or previous artifacts
    if os.path.isdir(PORTABLE_DIR):
        print(f"Limpiando carpeta existente: {PORTABLE_DIR}")
        shutil.rmtree(PORTABLE_DIR, ignore_errors=True)
    os.makedirs(PORTABLE_DIR, exist_ok=True)

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        f"--distpath={PORTABLE_DIR}",
        *_common_pyinstaller_args(),
        MAIN_SCRIPT,
    ]

    print("Comando:", " ".join(cmd))
    res = subprocess.run(cmd, cwd=BASE_DIR)
    if res.returncode != 0:
        print("\n[ERROR] Falló la compilación portable (--onefile) de PyInstaller.")
        return False

    exe_path = os.path.join(PORTABLE_DIR, "Jakso.exe")
    if not os.path.isfile(exe_path):
        print(f"\n[ERROR] No se encontró el ejecutable esperado en: {exe_path}")
        return False

    size_mb = os.path.getsize(exe_path) / (1024 * 1024)
    print("\n" + "-" * 60)
    print("[OK] Ejecutable portable generado exitosamente:")
    print(f"     Ruta:   {exe_path}")
    print(f"     Tamaño: {size_mb:.2f} MB")
    print("-" * 60)
    return True


def build_all() -> int:
    """Run full build pipeline and clean temporary artifacts."""
    if not build_onedir():
        _clean_temp_build_files()
        return 1

    if not build_portable_onefile():
        _clean_temp_build_files()
        return 1

    print("\nLimpiando archivos temporales de compilación (build/)...")
    _clean_temp_build_files()
    print("\n[COMPLETADO] Proceso de compilación finalizado sin errores.")
    return 0


if __name__ == "__main__":
    sys.exit(build_all())
