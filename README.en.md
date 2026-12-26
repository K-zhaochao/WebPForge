<div align="center">

# WebPForge

**Compress one image in your browser or convert a whole folder on your desktop. Your pictures stay on your device.**

[![Tests](https://github.com/K-zhaochao/WebPForge/actions/workflows/test.yml/badge.svg)](https://github.com/K-zhaochao/WebPForge/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/K-zhaochao/WebPForge?color=48702e)](https://github.com/K-zhaochao/WebPForge/releases/latest)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[**Convert online**](https://webp.royi.net/#playground) · [**Download the desktop app**](https://github.com/K-zhaochao/WebPForge/releases/latest) · [Changelog](CHANGELOG.md) · [中文](README.md)

</div>

## Choose a version

| Task | How to get started |
| --- | --- |
| Resize a photo or fit a file size limit | [Open the web converter](https://webp.royi.net/#playground). Select **EN** in the header. Choose, drop or paste an image to generate a downloadable WebP. |
| Work offline on your phone | On Android, install from your browser menu. On iPhone or iPad, use Safari → Share → Add to Home Screen. Stay online until the app says offline resources are ready. |
| Process folders, animations or lossless images | Download and unzip the Windows or macOS app. Python is bundled. The desktop interface is in Chinese. |
| Automate conversions | Use the packaged command line with `--json` or [run from source](#run-from-source). |

### Fit a file size limit in the browser

1. Choose a still JPEG, PNG or WebP, or try one of the sample photos.
2. Set **Longest edge** to `1600` pixels and **Target size** to `200` KB, for example. Both fields are optional. Resizing preserves the aspect ratio and never upscales.
3. The quality slider sets a ceiling. The browser tries several quality levels and reports the actual quality, dimensions and size. If every attempt is too large, it keeps the smallest measured result and shows a warning. Try reducing the longest edge.
4. Drag the divider to inspect detail, then download your WebP.

The web app handles one file at a time, up to 20 MB, 16 megapixels and 8,192 pixels per side. A KB is 1,000 bytes. Quality 100 still uses lossy browser encoding.
The web app supports English and Chinese, light and dark themes, and offline conversion. It caches public resources and sample photos only. Save your result before refreshing.

## Downloads

Choose the archive for your platform from [GitHub Releases](https://github.com/K-zhaochao/WebPForge/releases/latest).

| Platform | Archive | After extracting |
| --- | --- | --- |
| Windows 10 / 11 x64 | `WebPForge-<version>-Windows-x64.zip` | Run `WebPForge.exe` |
| Mac with Apple silicon | `WebPForge-<version>-macOS-ARM64.zip` | Open `WebPForge.app` |
| Intel Mac | `WebPForge-<version>-macOS-Intel.zip` | Open `WebPForge.app` |
| Self-hosted web app | `WebPForge-<version>-Web.zip` | Follow `START-HERE.txt` to serve the files over HTTP |

The Windows executable lacks a publisher signature. The Mac app has no Apple notarization. Before opening a download, compare its SHA-256 digest with `SHA256SUMS.txt` from the same release. Use `Get-FileHash -Algorithm SHA256` in PowerShell or `shasum -a 256` on macOS. Investigate any mismatch or security warning before proceeding.

## Desktop workflow

![WebPForge desktop batch results with a photo preview](docs/desktop.png)

1. Select **添加图片** to add pictures or **添加文件夹** for a folder. Windows also supports drag and drop. Recursive scans ignore duplicates.
2. Under **设置** (Settings), choose the format, output folder and quality. For an album, try a separate output directory and **保留子文件夹结构** to preserve subfolders.
3. Click **开始转换** (Start). Select a row to preview the original. After conversion, check **预览输出** to view the saved file. Double-click a row or press Enter to inspect paths and error details.
4. **停止** (Stop) waits for active encoders to clean up. Start again to resume failed and cancelled tasks. **重试失败** retries only failed files. Once everything has finished, the app asks before processing the entire list again.

| Shortcut | Action |
| --- | --- |
| `Ctrl+O` or `⌘O` on Mac | Add images |
| `Ctrl+A` / `Ctrl+C` or `⌘A` / `⌘C` | Select all / copy the selected source paths in the queue |
| `Delete` or Mac Backspace | Remove selected rows from the queue without deleting files |
| `F5` / `Esc` | Start or resume / stop |
| `Ctrl+U` | Open About and the project link |

### Conversion settings and file safety

- **Formats**. The app reads JPEG, PNG, GIF, BMP, TIFF, WebP, ICO and other Pillow-supported files. Outputs include WebP, PNG, JPEG and AVIF. AVIF depends on the installed Pillow codecs. HEIC and some RAW formats require extra plugins.
- **Speed and quality**. Start with quality 80 for web photos. Fast, Balanced and High compression map to WebP encoding methods 2, 4 and 6. The default is 6.
- **Lossless and transparency**. WebP and PNG support lossless encoding. With lossless disabled and quality below 100, PNG can reduce the palette. It keeps RGBA if quantization would change alpha. JPEG fills transparent areas with the selected background colour, white by default.
- **Animation**. WebP output preserves frame timing and loops from GIF, APNG and animated WebP. A separate APNG poster stays out of the animation timeline. Static output formats save only the first frame and report that in the result.
- **Photo privacy**. The app applies EXIF orientation first. Enable metadata removal to strip EXIF, GPS and XMP while keeping the ICC profile. Check the file name and visible image content separately before sharing.
- **Smart mode**. The GUI saves only smaller results by default. Turn it off when every image needs an output. The CLI enables it with `--smaller-only`.
- **Name collisions**. The app normally adds `(1)`, `(2)`, and so on. Overwrite mode still protects queued inputs and other batch results. Later folder scans exclude a nested output directory.

## Command line

The examples use the Python source. For a packaged download, replace `python webp_converter.py` with `.\WebPForge.exe` on Windows or `./WebPForge.app/Contents/MacOS/WebPForge` on macOS.

```bash
# Process a folder tree and cap the longest edge at 1920 pixels
python webp_converter.py --cli -i ./photos -o ./out --keep --max-edge 1920 -q 80

# Strip photo metadata, encode faster and emit JSON
python webp_converter.py --cli -i ./album -o ./share --strip-metadata --webp-method 2 --json

# Convert two images to lossless WebP
python webp_converter.py --cli -i logo.png icon.png -o ./lossless --lossless
```

Windows also provides `convert.bat "D:\Photos" -o "D:\Output" --json`. The launcher forwards the exit code and supports UTF-8 output redirection.

| Option | Behaviour |
| --- | --- |
| `--cli` | Use the command line. Launching with no arguments opens the GUI. |
| `-i, --input` | One or more files, folders or glob patterns |
| `-o, --outdir` | Save beside the originals when omitted. `-o .` selects the current directory. |
| `-f, --format` | `webp` (default), `png`, `jpeg` / `jpg` or `avif` |
| `-q, --quality` | Quality from 1–100, default 80 |
| `--webp-method` | WebP encoding method from 0 (fastest) to 6 (default) |
| `--lossless` | Lossless WebP or PNG. Explicit resizing and flattening still apply. |
| `--strip-metadata` | Remove EXIF, GPS and XMP while retaining ICC |
| `--max-edge` | Limit the longest edge in pixels. Zero keeps the input dimensions. |
| `--flatten` / `--bg` | Fill transparency / choose the background colour, e.g. `"#ffffff"` |
| `--keep` / `--no-recursive` | Preserve folders / scan only the top level |
| `--overwrite` / `--smaller-only` | Replace existing outputs / save only smaller results |
| `-j, --workers` | Number of parallel jobs. The default `0` selects up to eight automatically. |
| `--json` | Print totals and per-file status, paths, sizes and errors |
| `--selftest [REPORT]` | Run environment and conversion checks with an optional report path |
| `-h, --help` / `-v, --version` | Show help / version |

Each JSON entry in `items` has a status of `ok`, `skipped`, `failed` or `cancelled`. The `output` field is `null` if no file was created.
Press `Ctrl+C` to stop. Exit codes are `0` for success or smart skips, `1` for missing inputs or environment errors, `2` for invalid arguments, `3` for file failures and `130` for cancellation.

## Run from source

Use Python 3.8 or later with Tk and Pillow. A maintained Python version is recommended. On Linux, the Tk package is usually called `python3-tk`.

```bash
git clone https://github.com/K-zhaochao/WebPForge.git
cd WebPForge
python -m pip install pillow
python webp_converter.py
python webp_converter.py --selftest
```

## Build and test

- In Windows PowerShell, run `.\build_windows.ps1` to produce `dist\WebPForge.exe` and `release\WebPForge-Windows.zip`.
- On macOS, run `bash build_macos.sh` to create `dist/WebPForge.app` and an optional DMG.
- The web build uses the Python standard library. Preview the result at <http://127.0.0.1:4173/>.

```bash
python tools/build_site.py
python -m http.server 4173 --bind 127.0.0.1 --directory _site
```

```bash
python -X utf8 -m unittest discover -s tests -v
node --test tests/site-*.test.mjs
python tools/stress_test.py _stress
```

For headless Linux GUI tests, prefix the Python test command with `xvfb-run -a`. The stress test generates 72 colliding file names in a new or empty directory.
For a full browser check, install Pillow and Playwright, build the site, then run `python tools/test_browser.py`. It uses installed Chrome, Chromium or the Playwright browser. See the [website](docs/website.md) and [release](docs/releases.md) guides in Chinese.

## License

[MIT License](LICENSE). See the [asset credits and licenses](https://github.com/K-zhaochao/WebPForge/blob/main/site/assets/NOTICE.md) for the example photography and web fonts.
