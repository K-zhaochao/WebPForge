[**在线转换**](https://webp.royi.net/#playground) · [中文文档](https://github.com/K-zhaochao/WebPForge/blob/@@TAG@@/README.md) · [English guide](https://github.com/K-zhaochao/WebPForge/blob/@@TAG@@/README.en.md)

### 本版更新

- **网页压缩**　可同时设置最长边和目标 KB。浏览器按实际编码大小调整画质，保留比例，达不到目标时会说明原因并保留本轮最小结果。图片在本机处理。
- **桌面批量转换**　缩小大幅 JPEG 时减少解码内存，批量处理同名文件时减少重复的路径检查。预览改为后台加载，可切换原图和输出，双击列表项可查看文件详情。
- **速度和隐私**　新增 WebP 编码速度选项和移除 EXIF、GPS、XMP 的开关。命令行对应 `--webp-method 0–6` 和 `--strip-metadata`，后者保留 ICC 色彩配置。
- **转换修复**　保留 PNG 透明色和半透明边缘，排除 APNG 独立封面。重试或继续任务时保护列表中的其他原图和已完成输出。Windows 批处理启动器支持直接重定向 JSON。
- **离线使用**　精简预缓存，支持安装更新前先保存当前结果。手机端可从 Android 浏览器菜单或 Safari「分享 → 添加到主屏幕」安装。

### 选择下载包

| 平台 | 下载 | 解压后 |
| --- | --- | --- |
| Windows 10 / 11 x64 | [WebPForge-@@VERSION@@-Windows-x64.zip](https://github.com/K-zhaochao/WebPForge/releases/download/@@TAG@@/WebPForge-@@VERSION@@-Windows-x64.zip) | 运行 `WebPForge.exe` |
| Apple 芯片 Mac | [WebPForge-@@VERSION@@-macOS-ARM64.zip](https://github.com/K-zhaochao/WebPForge/releases/download/@@TAG@@/WebPForge-@@VERSION@@-macOS-ARM64.zip) | 打开 `WebPForge.app` |
| Intel Mac | [WebPForge-@@VERSION@@-macOS-Intel.zip](https://github.com/K-zhaochao/WebPForge/releases/download/@@TAG@@/WebPForge-@@VERSION@@-macOS-Intel.zip) | 打开 `WebPForge.app` |
| 自行托管网页版 | [WebPForge-@@VERSION@@-Web.zip](https://github.com/K-zhaochao/WebPForge/releases/download/@@TAG@@/WebPForge-@@VERSION@@-Web.zip) | 参阅 `START-HERE.txt`，使用 HTTP 服务 |

桌面版无需安装 Python。Windows 程序没有发布者签名，Mac 应用未经过 Apple 公证。建议打开前核对 [SHA256SUMS.txt](https://github.com/K-zhaochao/WebPForge/releases/download/@@TAG@@/SHA256SUMS.txt)。[release-manifest.json](https://github.com/K-zhaochao/WebPForge/releases/download/@@TAG@@/release-manifest.json) 提供版本、下载链接和实际字节数。

### English summary

Resize photos and set a target file size in the browser. The desktop app uses less memory for JPEG thumbnails, handles duplicate names more efficiently, and previews saved files. You can adjust WebP encoding speed and strip photo metadata while retaining ICC profiles. This version also fixes transparency, APNG timing and retry handling. The desktop UI is in Chinese. The web app supports English and Chinese.
