"""Package the rendered website and publish SHA-256 checksums for all assets."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import zipfile

from build_site import ROOT
from release_assets import CHECKSUMS, MANIFEST, asset_names, release_from_directory, sha256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("tag")
    args = parser.parse_args()
    names = asset_names(args.tag)
    expected = {*names.values(), MANIFEST, CHECKSUMS}
    for path in args.directory.iterdir():
        if path.name not in expected or path.is_symlink() or not path.is_file():
            parser.error(f"Unexpected release file: {path.name}")
    subprocess.run([sys.executable, str(ROOT / "tools/build_site.py"),
                    "--release-dir", str(args.directory), "--release-tag", args.tag], check=True)
    target = args.directory / names["web"]
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted((ROOT / "_site").rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(ROOT / "_site"))
        archive.writestr("START-HERE.txt", "WebPForge web edition\nOfficial: https://webp.royi.net/\n"
                         "Do not open index.html using file://. Serve this folder over HTTP:\n"
                         "python -m http.server 4173 --bind 127.0.0.1\n"
                         "Open http://127.0.0.1:4173/ (no image uploads).\n"
                         "PWA installation requires HTTPS or localhost.\n")
    release = release_from_directory(args.directory, args.tag, include_web=True)
    (args.directory / MANIFEST).write_text(json.dumps(release, indent=2) + "\n", encoding="utf-8")
    assets = sorted(names.values()) + [MANIFEST]
    checksums = "".join(f"{sha256(args.directory / name)}  {name}\n" for name in assets)
    (args.directory / CHECKSUMS).write_text(checksums, encoding="utf-8")
    print(checksums, end="")


if __name__ == "__main__":
    main()
