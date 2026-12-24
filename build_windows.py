"""在 64 位 Windows 上用 PyInstaller 构建独立的图形版。"""

import os
import platform
import sys
from pathlib import Path

import PyInstaller.__main__


def build():
    if sys.platform != "win32" or platform.machine() != "AMD64" or sys.maxsize <= 2**32:
        raise SystemExit("请使用 Windows x64 和 64 位 Python 构建。")
    os.chdir(Path(__file__).resolve().parent)
    # 只收录实际使用的资源，避免把原画、试稿、棋谱或用户设置带入安装包。
    assets = (
        "dusk", "night", "evening", "wisteria", "maple", "glint", "lit", "shade",
        "small-lit", "small-shade", "kitten", "puppy", "cat-stone", "dog-stone",
        "select", "victory",
    )
    options = [
        "--name=SixStones-Windows-x64",
        "--onefile",
        "--windowed",
        "--noupx",
        "--specpath=build",
        "--icon=" + str(Path("themes/default/cat.ico").resolve()),
    ]
    theme = Path("themes/default")
    for path in [theme / "theme.json", *(theme / "assets" / f"{name}.png" for name in assets)]:
        options.append(f"--add-data={path.resolve()}:{path.parent}")
    PyInstaller.__main__.run([*options, "main.py"])


if __name__ == "__main__":
    build()
