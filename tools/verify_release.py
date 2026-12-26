"""Verify download integrity, executable architectures, bundle versions and the web build."""
import argparse
import json
from pathlib import Path
import plistlib
import re
import struct
import zipfile

if __package__:
    from .release_assets import MANIFEST, asset_names, release_from_directory, validate_release, verify_checksums
else:
    from release_assets import MANIFEST, asset_names, release_from_directory, validate_release, verify_checksums


def verify_zip(package):
    names = package.namelist()
    if len(names) != len(set(names)):
        raise ValueError(f"Duplicate archive entries in {package.filename}")
    bad = package.testzip()
    if bad is not None:
        raise ValueError(f"Invalid archive entry: {bad}")


def verify_mac(archive, architecture, version):
    with zipfile.ZipFile(archive) as package:
        verify_zip(package)
        entry = package.getinfo("WebPForge.app/Contents/MacOS/WebPForge")
        with package.open(entry) as stream:
            header = stream.read(8)
        if len(header) != 8 or header[:4] != b"\xcf\xfa\xed\xfe":
            raise ValueError("Expected a 64-bit little-endian Mach-O application")
        expected = {"ARM64": 0x100000C, "Intel": 0x1000007}[architecture]
        if struct.unpack("<I", header[4:8])[0] != expected:
            raise ValueError(f"Incorrect {architecture} Mach-O architecture")
        if not (entry.external_attr >> 16) & 0o111:
            raise ValueError(f"{architecture} executable permission is missing")
        info = plistlib.loads(package.read("WebPForge.app/Contents/Info.plist"))
        if info["CFBundleShortVersionString"] != version or info["CFBundleVersion"] != version:
            raise ValueError("macOS bundle version does not match release")


def verify_windows(archive):
    with zipfile.ZipFile(archive) as package:
        verify_zip(package)
        with package.open("WebPForge.exe") as stream:
            binary = stream.read(64)
            if len(binary) != 64 or binary[:2] != b"MZ":
                raise ValueError("Missing Windows executable")
            offset = struct.unpack_from("<I", binary, 60)[0]
            stream.seek(offset)
            if stream.read(6) != b"PE\0\0\x64\x86":
                raise ValueError("Expected a Windows x64 PE executable")


def verify_web(archive, manifest):
    desktop = {key: value for key, value in manifest.items() if key != "web"}
    with zipfile.ZipFile(archive) as package:
        verify_zip(package)
        for name in ("START-HERE.txt", "manifest.webmanifest", "release.json", "index.html", "sw.js"):
            if not package.getinfo(name).file_size:
                raise ValueError(f"Empty web file: {name}")
        html = package.read("index.html").decode("utf-8")
        worker = package.read("sw.js").decode("utf-8")
        if "@@" in worker or "@@" in html:
            raise ValueError("Unrendered web release")
        embedded = json.loads(package.read("release.json"))
        validate_release(embedded, include_web=False)
        if embedded != desktop or any(desktop[key]["url"] not in html for key in ("windows", "macos", "intel")):
            raise ValueError("Web download links or embedded sizes do not match desktop assets")
        worker_url = re.search(r'name="webpforge-worker" content="\./([^"]+)"', html)
        if worker_url and package.read(worker_url[1]) != worker.encode("utf-8"):
            raise ValueError("Versioned service worker differs from sw.js")
        precache = re.search(r"const PRECACHE = (.*);", worker)
        if not precache:
            raise ValueError("Missing offline cache list")
        urls = json.loads(precache[1])
        files = set(package.namelist())
        if "./" not in urls or any(not url.startswith("./") or url[2:] not in files
                                   for url in urls if url != "./"):
            raise ValueError("Incomplete offline cache")


def verify_release(directory, tag):
    directory = Path(directory)
    names = asset_names(tag)
    verify_checksums(directory, tag)
    manifest = json.loads((directory / MANIFEST).read_text(encoding="utf-8"))
    validate_release(manifest)
    if manifest != release_from_directory(directory, tag, include_web=True):
        raise ValueError("Release manifest does not match actual files or tag")
    verify_mac(directory / names["macos"], "ARM64", tag[1:])
    verify_mac(directory / names["intel"], "Intel", tag[1:])
    verify_windows(directory / names["windows"])
    verify_web(directory / names["web"], manifest)
    print(f"Verified {tag}: Windows x64, Mac ARM64/Intel permissions and versions, Web, manifest, SHA256.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("tag")
    args = parser.parse_args()
    verify_release(args.directory, args.tag)
