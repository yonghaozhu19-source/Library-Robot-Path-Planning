"""在 Windows 构建独立运行的 ZIP 包。"""

import subprocess
import sys
from importlib.metadata import distribution
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parents[1]
base = Path(sys.base_prefix)
if sys.platform != "win32":
    raise SystemExit("请在 Windows 上构建")
subprocess.run(
    [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--noupx",
        "--onefile",
        "--windowed",
        "--name",
        "LibraryRobot",
        "--icon",
        str(root / "docs/robot.ico"),
        "--specpath",
        "build",
        "src/lab.py",
    ],
    cwd=root,
    check=True,
)
archive = root / "dist/LibraryRobot-v1.0.0-Windows-x64.zip"
with ZipFile(archive, "w", ZIP_DEFLATED) as z:
    z.write(root / "dist/LibraryRobot.exe", "LibraryRobot.exe")
    z.write(root / "docs/Windows.txt", "Windows.txt")
    z.write(base / "LICENSE.txt", "licenses/Python.txt")
    for path in (base / "tcl").glob("*/license.terms"):
        z.write(path, "licenses/" + path.parent.name + ".txt")
    for pkg in ["pillow", "pyinstaller"]:
        for path in distribution(pkg).files or []:
            if path.name.lower().startswith(("license", "copying")):
                z.write(path.locate(), "licenses/" + pkg + "-" + path.stem + ".txt")
print(archive)
