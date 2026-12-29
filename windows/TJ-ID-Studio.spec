# PyInstaller onedir. No data directory or operator fonts in the bundle.
from pathlib import Path
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

root = Path(SPECPATH).parent
assets = [
    (str(root / path), str(Path(path).parent))
    for path in [
        "tools/schema.sql", "sample-data/Master_Karyawan.xlsx", "renderer/mapping.json",
        "renderer/Templates/IDCard_Front.pdf", "renderer/Templates/IDCard_Back.pdf",
        "renderer/Templates/IDBoard.pdf", "renderer/Templates/IDBoard-v11.pdf", "renderer/board-v11.json", "renderer/Templates/Fonts/Oswald/OFL.txt",
        "renderer/Templates/Fonts/Oswald/Oswald_700Bold.ttf", "renderer/Templates/Fonts/Poppins/OFL.txt",
        "renderer/Templates/Fonts/Poppins/Poppins_400Regular.ttf",
        "renderer/Templates/Fonts/Poppins/Poppins_700Bold.ttf",
    ]
]
assets += [(str(root/"frontend/dist"), "frontend/dist"), (str(root/"build/guides"), "guides")]
assets += collect_data_files("cv2", includes=["data/haarcascade_frontalface_default.xml"])
hidden = collect_submodules("uvicorn") + collect_submodules("fontTools.ttLib.tables")
if sys.platform == "win32":
    hidden += ["webview.platforms.winforms","webview.platforms.edgechromium","clr"]
    assets += collect_data_files("webview", includes=["lib/**","js/**"])
a = Analysis([str(root/"app/main.py")],pathex=[str(root)],binaries=[],datas=assets,
             hiddenimports=hidden,excludes=["pytest","tkinter","matplotlib","IPython","PyQt5","PyQt6","PySide6"],noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz,a.scripts,[],exclude_binaries=True,name="TJ-ID-Studio",
          version=str(root/"windows/version.txt"), icon=str(root/"build/studio.ico"),debug=False,strip=False,upx=False,console=False,
          disable_windowed_traceback=True)
coll = COLLECT(exe,a.binaries,a.datas,strip=False,upx=False,name="TJ-ID-Studio")
