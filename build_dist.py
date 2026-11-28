"""
JAKSO - Automated Distribution Builder
Builds the portable single-executable and prepares Inno Setup installer assets.
"""

import os
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIST_DIR = os.path.join(BASE_DIR, "dist")
BUILD_DIR = os.path.join(BASE_DIR, "build")
ICON_PATH = os.path.join(BASE_DIR, "assets", "logo", "jakso.ico")


def build_portable():
    print("=" * 60)
    print("Iniciando compilación de JAKSO Portable (PyInstaller)...")
    print("=" * 60)

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=Jakso",
        "--onedir",
        "--windowed",
        f"--icon={ICON_PATH}",
        "--add-data=assets;assets",
        "--hidden-import=psutil",
        "--hidden-import=PySide6.QtSvg",
        "--hidden-import=PySide6.QtCore",
        "--hidden-import=PySide6.QtGui",
        "--hidden-import=PySide6.QtWidgets",
        "--uac-admin",
        "--clean",
        "--noconfirm",
        os.path.join(BASE_DIR, "main.py")
    ]

    print("Comando de compilación:")
    print(" ".join(cmd))
    res = subprocess.run(cmd, cwd=BASE_DIR)
    if res.returncode == 0:
        print("\n[OK] Compilación finalizada exitosamente.")
        print(f"Directorio portable generado en: {os.path.join(DIST_DIR, 'Jakso')}")
        return True
    else:
        print("\n[ERROR] Falló la compilación de PyInstaller.")
        return False


if __name__ == "__main__":
    build_portable()

