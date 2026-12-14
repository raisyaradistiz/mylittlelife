from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parent
STATIC_SOURCE = ROOT / "app" / "static"
STATIC_PUBLIC = ROOT / "public" / "static"

for asset_dir in ("css", "js"):
    source = STATIC_SOURCE / asset_dir
    target = STATIC_PUBLIC / asset_dir
    if source.exists():
        shutil.copytree(source, target, dirs_exist_ok=True)
