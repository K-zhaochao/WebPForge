<div align="center">

# WebPForge

**在浏览器里压缩一张图片，或在电脑上批量转换整个文件夹。图片始终留在你的设备上。**

[![Tests](https://github.com/K-zhaochao/WebPForge/actions/workflows/test.yml/badge.svg)](https://github.com/K-zhaochao/WebPForge/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/K-zhaochao/WebPForge?color=48702e)](https://github.com/K-zhaochao/WebPForge/releases/latest)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[**在线转 WebP**](https://webp.royi.net/#playground) · [**下载桌面版**](https://github.com/K-zhaochao/WebPForge/releases/latest) · [更新记录](CHANGELOG.md) · [English](README.en.md)

</div>

## 选择使用方式

| 想做什么 | 推荐方式 |
| --- | --- |
| 发一张照片、控制图片尺寸或文件大小 | [网页版](https://webp.royi.net/#playground)支持选图、拖放和粘贴，自动生成可对比、可下载的 WebP |
| 手机离线转换 | Android 从浏览器菜单安装。iPhone 和 iPad 用 Safari 的「分享 → 添加到主屏幕」。首次打开请联网，等页面显示离线资源已就绪 |
| 转换整个相册、保留动画、无损编码 | Windows 或 macOS 桌面版，解压后运行，无需安装 Python |
| 自动化处理、生成逐张结果 | 使用桌面版自带的命令行和 `--json`，也可[从源码运行](#从源码运行) |

### 在线压到指定大小

1. 打开[在线转换](https://webp.royi.net/#playground)，选择一张静态 JPG、PNG 或 WebP，也可点示例试用。
2. 例如把「最长边」设为 `1600` 像素、把「目标体积」设为 `200` KB。尺寸按比例缩小，不会放大原图。两项都可以留空。
3. 画质滑块决定上限。浏览器在该范围内尝试编码，显示实际画质、尺寸和体积。超出目标时会提示并保留本轮最小结果，可以缩短最长边再试。
4. 拖动分隔线查看细节，确认后点「下载 WebP」。

网页每次处理一张图片，输入上限为 20 MB、1,600 万像素、单边 8,192 像素。1 KB 按 1,000 字节计算。浏览器的画质 100 仍是有损编码。
网页支持中英文、浅色和暗色主题。转换使用本机浏览器，离线缓存只保存应用资源和公开样图。刷新前请先保存结果。

## 桌面版下载

从 [GitHub Releases](https://github.com/K-zhaochao/WebPForge/releases/latest) 选择与系统匹配的压缩包。

| 平台 | 压缩包 | 解压后打开 |
| --- | --- | --- |
| Windows 10 / 11 x64 | `WebPForge-<版本>-Windows-x64.zip` | `WebPForge.exe` |
| Apple 芯片 Mac | `WebPForge-<版本>-macOS-ARM64.zip` | `WebPForge.app` |
| Intel Mac | `WebPForge-<版本>-macOS-Intel.zip` | `WebPForge.app` |
| 自行托管网页版 | `WebPForge-<版本>-Web.zip` | 按 `START-HERE.txt` 启动本地 HTTP 服务 |

Windows 程序没有发布者签名，Mac 应用未经过 Apple 公证。首次运行前建议按[校验说明](docs/releases.md#下载校验)核对 `SHA256SUMS.txt`。若系统拦截程序，请先确认来源与校验值，按照系统的安全提示处理。

## 桌面操作

![WebPForge 桌面版的批量转换结果与原图预览](docs/desktop.png)

1. 添加图片或文件夹。Windows 支持把文件或目录直接拖入窗口。默认递归扫描，重复加入的同一文件会自动去重。
2. 在「设置」中选择格式、输出目录和画质。建议批量转换时选择单独的输出目录，开启「保留子文件夹结构」。
3. 点「开始转换」。选中一行可预览原图，完成后勾选「预览输出」查看实际文件。双击该行或按回车查看路径、输出和完整错误信息。
4. 「停止」会等正在编码的文件完成清理。再次开始可继续失败和取消的任务。「重试失败」仅处理失败项。整个列表处理完后再次开始会先询问是否重新转换。

| 快捷键 | 操作 |
| --- | --- |
| `Ctrl+O`，Mac 用 `⌘O` | 添加图片 |
| `Ctrl+A` / `Ctrl+C`，Mac 用 `⌘A` / `⌘C` | 在文件列表中全选 / 复制所选原图路径 |
| `Delete`，Mac 也可用退格键 | 从队列移除所选项，磁盘文件不变 |
| `F5` / `Esc` | 开始或继续 / 停止 |
| `Ctrl+U` | 查看关于信息与项目主页 |

### 转换设置与原图保护

- **格式**　桌面可读取 JPG、PNG、GIF、BMP、TIFF、WebP、ICO 等 Pillow 支持的图片，输出 WebP、PNG、JPEG 或 AVIF。AVIF 取决于 Pillow 的编解码能力。HEIC 和部分 RAW 格式需要额外插件。
- **质量与速度**　网页照片可以先试画质 80。WebP 编码可选快速、均衡、高压缩率，对应 `--webp-method` 的 2、4、6 档，默认 6。
- **无损与透明**　WebP 和 PNG 支持无损。PNG 在非无损且画质低于 100 时尝试减少颜色，若量化会改变透明度，则保留 RGBA。JPEG 输出使用背景色填充透明区域，默认白色。
- **动画**　GIF、APNG 和动态 WebP 转到 WebP 时保留帧时长与循环设置，独立的 APNG 封面不加入动画。输出静态格式只保存首帧，结果栏会提示。
- **位置与隐私**　程序先按 EXIF 校正照片方向。可勾选移除 EXIF、GPS 和 XMP，保留 ICC 色彩配置。分享前仍应检查文件名和画面中是否含有敏感信息。
- **智能模式**　桌面界面默认仅保存体积更小的结果。要让每张图片都生成对应格式，请关闭该选项。命令行通过 `--smaller-only` 开启。
- **同名文件**　默认自动追加 `(1)`、`(2)`。即使允许覆盖，仍保护本批全部输入和其他任务的输出。在输入文件夹下指定输出子目录时，后续扫描会跳过该子目录。

## 命令行

以下命令使用源码运行。使用发布包时，把 `python webp_converter.py` 替换为 Windows 的 `.\WebPForge.exe` 或 macOS 的 `./WebPForge.app/Contents/MacOS/WebPForge`。

```bash
# 递归转换，保留子目录，将最长边限制在 1920 像素
python webp_converter.py --cli -i ./照片 -o ./out --keep --max-edge 1920 -q 80

# 分享前去掉照片元数据，使用更快的 WebP 编码，输出 JSON
python webp_converter.py --cli -i ./相册 -o ./share --strip-metadata --webp-method 2 --json

# 多个输入文件，使用无损 WebP
python webp_converter.py --cli -i logo.png icon.png -o ./lossless --lossless
```

Windows 也可使用 `convert.bat "D:\照片" -o "D:\输出" --json`。脚本直接返回程序退出码，标准输出使用 UTF-8，支持重定向。

| 参数 | 作用 |
| --- | --- |
| `--cli` | 命令行模式。无参数运行程序会打开图形界面 |
| `-i, --input` | 一个或多个文件、目录或通配符 |
| `-o, --outdir` | 输出目录。省略时与原图同目录，`-o .` 表示当前工作目录 |
| `-f, --format` | `webp`（默认）、`png`、`jpeg` / `jpg` 或 `avif` |
| `-q, --quality` | 画质 1–100，默认 80 |
| `--webp-method` | WebP 编码方法 0–6，0 最快，默认 6 |
| `--lossless` | WebP / PNG 无损编码。缩放和透明填充仍按单独设置生效 |
| `--strip-metadata` | 移除 EXIF、GPS、XMP，保留 ICC |
| `--max-edge` | 最长边像素，0 保留原尺寸 |
| `--flatten` / `--bg` | 填充透明区域 / 指定背景色，例如 `"#ffffff"` |
| `--keep` / `--no-recursive` | 保留目录层级 / 仅扫描顶层 |
| `--overwrite` / `--smaller-only` | 覆盖已有输出 / 只保存更小的结果 |
| `-j, --workers` | 并发任务数，0 自动选择，自动模式最多 8 个 |
| `--json` | 输出汇总和逐项的状态、路径、大小及错误 |
| `--selftest [REPORT]` | 运行环境与真实转换自检，可指定报告文件路径 |
| `-h, --help` / `-v, --version` | 显示帮助 / 版本号 |

JSON 的 `items` 中，每项状态为 `ok`、`skipped`、`failed` 或 `cancelled`。没有生成文件时 `output` 为 `null`。
按 `Ctrl+C` 请求停止。退出码 `0` 表示成功或智能跳过，`1` 表示没有输入或运行环境错误，`2` 表示参数错误，`3` 表示部分失败，`130` 表示有取消项。

## 从源码运行

桌面需要 Python 3.8+、Tk 和 Pillow。建议使用受维护的 Python 版本。Linux 的 Tk 包通常为 `python3-tk`。

```bash
git clone https://github.com/K-zhaochao/WebPForge.git
cd WebPForge
python -m pip install pillow
python webp_converter.py
python webp_converter.py --selftest
```

## 构建与验证

- 在 Windows PowerShell 运行 `.\build_windows.ps1`，生成 `dist\WebPForge.exe` 和 `release\WebPForge-Windows.zip`。
- 在 Mac 运行 `bash build_macos.sh`，生成 `dist/WebPForge.app`，系统支持时还会生成 DMG。
- 从源码构建网页仅用 Python 标准库，预览地址为 <http://127.0.0.1:4173/>。

```bash
python tools/build_site.py
python -m http.server 4173 --bind 127.0.0.1 --directory _site
```

```bash
python -X utf8 -m unittest discover -s tests -v
node --test tests/site-*.test.mjs
python tools/stress_test.py _stress
```

Linux 无桌面时，在 Python 测试命令前加 `xvfb-run -a`。压力测试在新的或空的目录中生成 72 个同名冲突文件。
更多内容见[官网开发与浏览器测试](docs/website.md)、[构建、校验与发布](docs/releases.md)和[版本记录](CHANGELOG.md)。

## 许可

软件使用 [MIT License](LICENSE)。截图使用的公开样图和网站字体见[素材来源与许可](https://github.com/K-zhaochao/WebPForge/blob/main/site/assets/NOTICE.md)。
