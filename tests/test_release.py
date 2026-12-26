"""Regression tests for download links, integrity, versions and executable modes."""
import copy
import json
from pathlib import Path
import plistlib
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile

from tools.release_assets import (
    CHECKSUMS, MANIFEST, asset_names, release_from_directory, release_from_github,
    sha256, validate_release, verify_checksums,
)
from tools.verify_release import verify_mac, verify_windows

ROOT = Path(__file__).resolve().parents[1]


class ManifestTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.tag = "v1.2.3"
        self.names = asset_names(self.tag)
        for name in self.names.values():
            (self.directory / name).write_bytes(name.encode())
        self.release = release_from_directory(self.directory, self.tag, include_web=True)
        (self.directory / MANIFEST).write_text(json.dumps(self.release))
        self.lines = [f"{sha256(self.directory / name)}  {name}\n"
                      for name in [*self.names.values(), MANIFEST]]
        self.checksums = self.directory / CHECKSUMS
        self.checksums.write_text("".join(self.lines))

    def test_version_metadata_matches_application(self):
        from webp_converter import APP_VERSION
        version_info = (ROOT / "version_info.txt").read_text(encoding="utf-8")
        digits = tuple(map(int, APP_VERSION.split("."))) + (0,)
        self.assertIn(f"filevers={digits}", version_info)
        self.assertIn(f"prodvers={digits}", version_info)
        for key in ("FileVersion", "ProductVersion"):
            self.assertIn(f"StringStruct('{key}', '{APP_VERSION}')", version_info)

    def test_links_require_consistent_tag_package_and_size(self):
        validate_release(self.release)
        for tag in (None, "1.2.3", "v1.2.3/../other", "v1.2.3-rc.1", "v1.2.3\n"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                validate_release(dict(self.release, tag=tag))
        for name in self.names:
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate_release({k: v for k, v in self.release.items() if k != name})
            for value in (True, 0, -1, "123"):
                invalid = copy.deepcopy(self.release)
                invalid[name]["bytes"] = value
                with self.assertRaises(ValueError):
                    validate_release(invalid)
        invalid = copy.deepcopy(self.release)
        invalid["web"]["url"] = invalid["web"]["url"].replace("v1.2.3", "v1.2.2")
        with self.assertRaises(ValueError):
            validate_release(invalid)

    def test_partial_or_ambiguous_github_upload_cannot_go_live(self):
        assets = [{"name": name, "size": self.release[key]["bytes"], "state": "uploaded",
                   "browser_download_url": self.release[key]["url"]} for key, name in self.names.items()]
        assets.extend({"name": name, "state": "uploaded", "size": 1} for name in (MANIFEST, CHECKSUMS))
        data = {"tag_name": self.tag, "html_url": self.release["url"], "assets": assets}
        self.assertEqual(release_from_github(data), self.release)
        for index in range(len(assets)):
            with self.subTest(index=index), self.assertRaises(ValueError):
                release_from_github(dict(data, assets=assets[:index] + assets[index + 1:]))
        with self.assertRaises(ValueError):
            release_from_github(dict(data, assets=assets + assets[:1]))
        assets[0]["state"] = "starter"
        with self.assertRaises(ValueError):
            release_from_github(data)

    def test_checksum_coverage_and_tampering(self):
        verify_checksums(self.directory, self.tag)
        for lines in ([], self.lines[:-1], self.lines + self.lines[:1],
                      [self.lines[0].replace("  ", "  ../")] + self.lines[1:]):
            self.checksums.write_text("".join(lines))
            with self.assertRaises(ValueError):
                verify_checksums(self.directory, self.tag)
        self.checksums.write_text("".join(self.lines))
        (self.directory / MANIFEST).write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
            verify_checksums(self.directory, self.tag)

    @unittest.skipUnless(sys.platform != "win32" and all(shutil.which(x) for x in ("bash", "zip", "unzip")),
                         "Desktop assembly runs on Unix with Info-ZIP")
    def test_packaging_keeps_symlinks_and_never_clears_caller_data(self):
        artifacts = self.directory / "artifacts ARM64"
        artifacts.mkdir()
        (artifacts / "WebPForge.exe").write_bytes(b"MZ")
        for arch in ("Intel", "ARM64"):
            dest = artifacts / arch / "WebPForge.app/Contents/MacOS"
            dest.mkdir(parents=True)
            executable = dest / "WebPForge"
            executable.write_text(arch)
            executable.chmod(0o755)
            (dest / "link").symlink_to("WebPForge")
        # Simulate a ditto archive, including the extra metadata directory.
        mac = artifacts / "ARM64"
        (mac / "__MACOSX/WebPForge.app").mkdir(parents=True)
        subprocess.run(["zip", "-qry", "WebPForge.app.zip", "WebPForge.app", "__MACOSX"], cwd=mac, check=True)
        (mac / "WebPForge.app").rename(self.directory / "source")
        (mac / "__MACOSX").rename(self.directory / "metadata")
        out = self.directory / "output files"
        command = ["bash", str(ROOT / "tools/package_release.sh"), str(artifacts), str(out), self.tag[1:]]
        subprocess.run(command, cwd=self.directory, check=True, capture_output=True)
        self.assertEqual({p.name for p in out.iterdir()}, set(asset_names(self.tag, include_web=False).values()))
        for key in ("intel", "macos"):
            with zipfile.ZipFile(out / self.names[key]) as package:
                self.assertIn("docs/desktop.png", package.namelist())
                self.assertIn("CHANGELOG.md", package.namelist())
                link = package.getinfo("WebPForge.app/Contents/MacOS/link")
                self.assertEqual((link.external_attr >> 16) & 0o170000, 0o120000)
                self.assertEqual(package.read(link), b"WebPForge")
                self.assertTrue((package.getinfo("WebPForge.app/Contents/MacOS/WebPForge").external_attr >> 16) & 0o111)
        marker = out / "existing file"
        marker.write_text("keep")
        self.assertNotEqual(subprocess.run(command, cwd=self.directory, capture_output=True).returncode, 0)
        self.assertEqual(marker.read_text(), "keep")


class ReleaseTests(unittest.TestCase):
    def mac_archive(self, directory, mode=0o100755, cpu=0x100000C, version="1.1.1"):
        path = Path(directory) / "mac.zip"
        with zipfile.ZipFile(path, "w") as package:
            entry = zipfile.ZipInfo("WebPForge.app/Contents/MacOS/WebPForge")
            entry.create_system = 3
            entry.external_attr = mode << 16
            package.writestr(entry, b"\xcf\xfa\xed\xfe" + struct.pack("<I", cpu) + b"\0" * 24)
            package.writestr("WebPForge.app/Contents/Info.plist", plistlib.dumps({
                "CFBundleShortVersionString": version, "CFBundleVersion": version}))
        return path

    def test_mac_architecture_and_executable_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            verify_mac(self.mac_archive(directory), "ARM64", "1.1.1")
            verify_mac(self.mac_archive(directory, cpu=0x1000007), "Intel", "1.1.1")

    def test_missing_execute_mode_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "executable permission"):
                verify_mac(self.mac_archive(directory, mode=0o100644), "ARM64", "1.1.1")

    def test_wrong_architecture_and_bundle_version_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "architecture"):
                verify_mac(self.mac_archive(directory, cpu=0x1000007), "ARM64", "1.1.1")
            with self.assertRaisesRegex(ValueError, "bundle version"):
                verify_mac(self.mac_archive(directory, version="1.0.0"), "ARM64", "1.1.1")

    def test_windows_x64_architecture(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "win.zip"
            binary = bytearray(128)
            binary[:2] = b"MZ"
            struct.pack_into("<I", binary, 60, 80)
            binary[80:84] = b"PE\0\0"
            struct.pack_into("<H", binary, 84, 0x8664)
            with zipfile.ZipFile(path, "w") as package:
                package.writestr("WebPForge.exe", binary)
            verify_windows(path)


if __name__ == "__main__":
    unittest.main()
