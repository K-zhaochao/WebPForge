# 构建与发布

[官网](https://webp.royi.net/)通过 GitHub Pages 部署。[正式发布](https://github.com/K-zhaochao/WebPForge/releases/latest)包含 Windows x64、Mac ARM64、Mac Intel、网页版四个 ZIP，以及 `SHA256SUMS.txt` 和 `release-manifest.json`。

## 仅更新官网

修改 `site/` 后运行以下命令。提交并推送 `main` 后，[官网工作流](https://github.com/K-zhaochao/WebPForge/actions/workflows/pages.yml)会自动部署，无需新建软件标签。

```bash
node --test tests/site-*.test.mjs
python -X utf8 -m unittest discover -s tests -v
python tools/build_site.py --refresh-release
```

部署时按完整文件名和版本核对所有下载项，缺失、重复或仍在上传时停止构建。旧版官网继续提供服务。预览与浏览器测试见[官网维护说明](website.md)。

## 发行新版本

以下以新版本 `v1.2.1` 为例。请先确认该标签尚未使用。

1. 修改 `webp_converter.py` 的 `APP_VERSION`、`version_info.txt` 的数字和字符串版本、`CHANGELOG.md` 与 `.github/RELEASE_BODY.md`。保留模板中的 `@@TAG@@` 和 `@@VERSION@@` 占位符。
2. 运行上述测试，并在候选分支手动触发 [Build & Release](https://github.com/K-zhaochao/WebPForge/actions/workflows/build.yml)。手动运行会组装和检查全部文件，保存 `WebPForge-verified` 临时产物，跳过正式发布。
3. 将通过检查的代码合入 `main`。确认 Tests 成功后，在要发布的主分支提交上打标签。

```bash
git fetch origin main --tags
git tag -a v1.2.1 origin/main -m "WebPForge v1.2.1"
git push origin refs/tags/v1.2.1
```

4. 标签推送后，GitHub 在 Windows 和两种 Mac 上分别打包并运行自检。Windows 还检查版本资源、中文路径、四种实际输出和批处理 JSON。汇总作业校验 Mac 应用权限、架构、版本、网页离线资源和所有文件的 SHA-256。
5. 仅标签推送触发的发布作业拥有写入 Release 的权限。下载并再次校验已组装文件后，GitHub CLI 校对标签并发布六个资源。官网工作流在发布完成后获取最新下载信息，覆盖 `GITHUB_TOKEN` 创建 Release 时不会触发后续发布事件的情况。
6. 下载正式文件，校验后把 `release-manifest.json` 原样保存为 `site/release.json`。下面的 `gh` 命令需要 GitHub CLI，下载目录应保持为空。

```bash
gh release download v1.2.1 --dir release/v1.2.1
python tools/verify_release.py release/v1.2.1 v1.2.1
cp release/v1.2.1/release-manifest.json site/release.json
python tools/build_site.py
git add site/release.json
git commit -m "Sync v1.2.1 release downloads"
git push origin main
```

7. 检查 Pages 部署结果和正式域名。部署作业会尝试从官网获取首页与本次构建对应的 Service Worker。若出现警告，检查 CDN 缓存、域名和 HTTPS。验证官网上的版本、各平台链接、示例转换和离线加载。

## 下载校验

请对照同一个 Release 的 `SHA256SUMS.txt` 校验下载的 ZIP。若哈希不同，请先勿运行，重新从官方仓库下载。以下使用 v1.2.0 的文件名。

**Windows PowerShell**

```powershell
Get-FileHash .\WebPForge-1.2.0-Windows-x64.zip -Algorithm SHA256
```

**macOS 或 Linux**

```bash
shasum -a 256 WebPForge-1.2.0-macOS-ARM64.zip
# 已下载完整发布文件时可在同一目录运行
shasum -a 256 -c SHA256SUMS.txt
```

`release-manifest.json` 记录四个包的真实文件名、链接和字节数。网页 ZIP 内部的 `release.json` 只列出三个桌面包，避免把自身最终大小写回归档。网页包通过 HTTP 服务使用，见包内 `START-HERE.txt`。

## 失败与回滚

- 构建失败时检查失败平台的日志。修复后先在分支上手动预构建。保持已发布标签不变，为修复版使用新版本号。
- 官网构建失败时，核对最新正式 Release 的六个资源是否完整。可在修复后手动运行官网工作流。
- 需要回滚网页时，使用 `git revert` 撤销有问题的提交并推送主分支。桌面用户可从历史 Release 下载对应系统的版本。
- 域名来自 `site/CNAME`，Pages 来源为 GitHub Actions。安装 PWA 依赖 HTTPS，发布流程不更改 DNS 或证书配置。
