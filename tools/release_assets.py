"""Shared release contract for GitHub Pages, packaging and offline verification."""
import hashlib
from pathlib import Path
import re

REPOSITORY = "K-zhaochao/WebPForge"
RELEASES = f"https://github.com/{REPOSITORY}/releases"
PLATFORMS = {"windows": "Windows-x64", "macos": "macOS-ARM64", "intel": "macOS-Intel", "web": "Web"}
MANIFEST = "release-manifest.json"
CHECKSUMS = "SHA256SUMS.txt"


def asset_names(tag, *, include_web=True):
    if not isinstance(tag, str) or not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise ValueError("A stable vX.Y.Z release tag is required")
    return {platform: f"WebPForge-{tag[1:]}-{suffix}.zip"
            for platform, suffix in PLATFORMS.items() if include_web or platform != "web"}


def download_url(tag, name):
    return f"{RELEASES}/download/{tag}/{name}"


def validate_release(release, *, include_web=True):
    """Match an exact tag, filename and size for each public download."""
    tag = release.get("tag")
    names = asset_names(tag, include_web=include_web)
    if release.get("url") != f"{RELEASES}/tag/{tag}":
        raise ValueError("Unexpected release URL")
    for platform, name in names.items():
        asset = release.get(platform)
        if not isinstance(asset, dict) or asset.get("url") != download_url(tag, name):
            raise ValueError(f"Unexpected or missing {platform} asset URL")
        if type(asset.get("bytes")) is not int or asset["bytes"] <= 0:
            raise ValueError(f"Invalid {platform} asset size")


def release_from_github(data):
    """Fail closed during partial uploads so the previous Pages deployment stays live."""
    tag = data["tag_name"]
    names = asset_names(tag)
    release = {"tag": tag, "url": data["html_url"]}
    for platform, name in [*names.items(), (None, MANIFEST), (None, CHECKSUMS)]:
        matches = [asset for asset in data["assets"] if asset["name"] == name]
        if len(matches) != 1 or matches[0].get("state") != "uploaded" or matches[0]["size"] <= 0:
            raise ValueError(f"Missing, incomplete or duplicate release asset: {name}")
        if platform:
            release[platform] = {"url": matches[0]["browser_download_url"], "bytes": matches[0]["size"]}
    validate_release(release)
    return release


def release_from_directory(directory, tag, *, include_web=False):
    # The web archive cannot include its own final size. Its embedded snapshot
    # describes only the three desktop files. The published manifest includes all four.
    release = {"tag": tag, "url": f"{RELEASES}/tag/{tag}"}
    for platform, name in asset_names(tag, include_web=include_web).items():
        asset = Path(directory) / name
        if asset.is_symlink() or not asset.is_file():
            raise ValueError(f"Missing or unsafe release asset: {name}")
        release[platform] = {"url": download_url(tag, name), "bytes": asset.stat().st_size}
    validate_release(release, include_web=include_web)
    return release


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_checksums(directory, tag):
    required = set(asset_names(tag).values()) | {MANIFEST}
    sums = directory / CHECKSUMS
    if sums.is_symlink() or not sums.is_file():
        raise ValueError("Missing or unsafe checksum file")
    for line in sums.read_text(encoding="utf-8").splitlines():
        digest, _, name = line.partition("  ")
        if name not in required or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError(f"Invalid or duplicate checksum entry: {name}")
        required.remove(name)
        path = directory / name
        if path.is_symlink() or not path.is_file() or sha256(path) != digest:
            raise ValueError(f"Checksum mismatch: {name}")
    if required:
        raise ValueError(f"Missing checksum entries: {', '.join(sorted(required))}")
