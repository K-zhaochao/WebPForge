"""Run real local conversions against a built site. Requires Pillow + Playwright."""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import tempfile
import threading
from urllib.parse import urlsplit

from PIL import Image
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def serve(directory):
    handler = partial(QuietHandler, directory=str(directory))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def stop():
            if thread.is_alive():
                server.shutdown()
                thread.join()
            server.server_close()

        try:
            yield f"http://127.0.0.1:{server.server_port}/", stop
        finally:
            stop()


def test_site(browser, site, work, screenshots, stop_server):
    errors, requests = [], []
    context = browser.new_context(accept_downloads=True, reduced_motion="reduce",
                                  viewport={"width": 1440, "height": 900}, color_scheme="light")
    page = context.new_page()
    page.set_default_timeout(15000)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.text.startswith("CSP blocked ") else None)
    page.add_init_script("""addEventListener("securitypolicyviolation", event => {
        console.error("CSP blocked " + event.violatedDirective + " " + event.blockedURI);
    });""")
    context.on("request", lambda request: requests.append((request.method, request.url)))
    page.goto(site)
    expect(page.locator("#offline-status")).to_contain_text("离线资源已就绪", timeout=15000)
    page.evaluate("document.fonts.ready")
    link = page.locator("#download-result")
    upload = page.locator("#file-input")
    lab = page.locator("#conversion-lab")
    edge = page.locator("#max-edge")
    target = page.locator("#target-size")
    status = page.locator("#conversion-status")
    feedback = page.locator("#export-feedback")
    reset = page.locator("#reset-converter")

    def ready():
        page.wait_for_selector('#download-result[href][aria-disabled="false"]')
        return link.get_attribute("href")

    def download(expected_size):
        ready()
        with page.expect_download() as info:
            link.click()
        path = work / info.value.suggested_filename
        info.value.save_as(path)
        with Image.open(path) as result:
            result.load()
            assert (result.format, result.size) == ("WEBP", expected_size), (result.format, result.size)
        return path

    def check_layout(state):
        for language in ("zh-CN", "en"):
            page.locator(f'[data-language="{language}"]').click()
            for theme in ("light", "dark"):
                if page.locator("html").get_attribute("data-theme") != theme:
                    page.locator(".theme-toggle").click()
                for width in (320, 360, 390, 540, 700, 768, 900, 1024, 1440):
                    page.set_viewport_size({"width": width, "height": 900})
                    overflow = page.evaluate("""() => {
                        const w = document.documentElement.clientWidth;
                        const boxes = document.querySelectorAll(
                          '.header-inner, .hero-actions, #converter-tool, .export-limits, #download-result, .platform-card, .download-other a');
                        return [document.documentElement.scrollWidth - w, ...Array.from(boxes,
                          el => { const box = el.getBoundingClientRect(); return Math.max(-box.left, box.right - w); })];
                    }""")
                    assert max(overflow) <= 1, (state, language, theme, width, overflow)
                    if screenshots and width in (390, 1440):
                        page.evaluate("window.scrollTo(0, 0)")
                        page.screenshot(path=str(screenshots / f"{state}-{language}-{theme}-{width}.png"),
                                        full_page=True, animations="disabled")
        page.locator('[data-language="zh-CN"]').click()
        page.locator(".theme-toggle").click()

    assert not lab.is_visible()
    check_layout("empty")
    if page.locator("#install-app").inner_text().strip() == "安装到手机 / 电脑":
        page.locator("#install-app").click()
        expect(page.locator("#install-dialog")).to_be_visible()
        page.locator("#install-dialog .button-dark").click()
        expect(page.locator("#install-dialog")).not_to_be_visible()
    expect(page.locator(".download-other a[href$='-Web.zip']")).to_be_visible()
    invalid = {"name": "broken.jpg", "mimeType": "image/jpeg", "buffer": b"not an image"}
    with page.expect_file_chooser() as chooser:
        page.locator(".hero [data-select-image]").click()
    chooser.value.set_files(invalid)
    page.wait_for_selector("#conversion-status.is-error")
    expect(status).to_be_in_viewport()
    assert not lab.is_visible()

    page.locator('[data-sample="alpine"]').click()
    original_url = ready()
    assert page.locator("#sample-notice").is_visible()
    assert download((1600, 1200)).name == "alpine.webp"
    edge.fill("800")
    target.fill("45")
    current = ready()
    assert current != original_url
    result = download((800, 600))
    assert result.stat().st_size <= 45000 and "已达到" in feedback.inner_text()
    check_layout("result")
    assert current == ready() and target.input_value() == "45" and edge.input_value() == "800"
    target.fill("1")
    ready()
    assert "超出目标" in feedback.inner_text() and download((800, 600)).stat().st_size > 1000
    edge.fill("9999")
    assert link.get_attribute("href") is None and edge.get_attribute("aria-invalid") == "true"
    edge.fill("640")
    target.fill("")
    page.locator("#quality-range").press("ArrowRight")
    upload.set_input_files(invalid)
    page.wait_for_selector("#conversion-status.is-error")
    current = ready()
    assert "画质 81" in feedback.inner_text()
    assert download((640, 480)).is_file()
    upload.set_input_files(invalid)
    page.wait_for_selector("#conversion-status.is-error")
    assert ready() == current
    reset.click()
    assert not lab.is_visible() and not link.get_attribute("href")
    assert not edge.input_value() and not target.input_value()
    assert page.locator("#quality-range").input_value() == "80"

    photo = work / "私有 照片.png"
    with Image.new("RGBA", (320, 200), (20, 70, 120, 91)) as im:
        im.save(photo)
    upload.set_input_files(photo)
    result = download((320, 200))
    assert result.name == "私有 照片.webp"
    with Image.open(result) as output:
        assert output.convert("RGBA").getpixel((40, 40))[3] == 91
    edge.fill("160")
    edge.fill("80")
    edge.fill("128")
    assert download((128, 80)).is_file()
    edge.fill("8192")
    rotated = work / "orientation.jpg"
    with Image.new("RGB", (120, 80), "red") as im:
        exif = im.getexif()
        exif[0x0112] = 6
        im.save(rotated, exif=exif)
    upload.set_input_files(rotated)
    assert download((80, 120)).is_file()
    page.locator('[data-sample="forest"]').click()
    expect(page.locator("#current-source-name")).to_have_text("forest.jpg")
    target.fill("50")
    reset.click()
    assert not lab.is_visible()
    cached = page.evaluate("""async () => (await Promise.all((await caches.keys()).map(async key =>
      (await (await caches.open(key)).keys()).map(request => request.url)))).flat()""")
    assert all(url.startswith(site) and "blob:" not in url for url in cached)
    assert all(method == "GET" and (urlsplit(url).scheme in ("blob", "data") or url.startswith(site))
               for method, url in requests), requests
    assert all("orientation" not in url and "%E7%A7%81" not in url for _, url in requests)
    print(f"UI and downloaded WebPs verified, {len(cached)} cached public requests")
    # Stop the actual HTTP server. Emulated offline mode also intercepts
    # service-worker navigation on some WebKit builds.
    stop_server()
    page.reload()
    page.locator('[data-sample="ocean"]').click()
    ready()
    assert download((1600, 1200)).name == "ocean.webp"
    upload.set_input_files(photo)
    edge.fill("80")
    assert download((80, 50)).is_file()
    assert not errors, errors
    print("Offline reload, local photo and sample conversion verified")
    context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=ROOT / "_site", help="Built site directory")
    parser.add_argument("--browser", choices=("chromium", "firefox", "webkit"), default="chromium")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if not (args.site / "index.html").is_file():
        parser.error("Build the site first with python tools/build_site.py")
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp, serve(args.site) as (url, stop), sync_playwright() as pw:
        runtime = getattr(pw, args.browser)
        path = runtime.executable_path
        if args.browser == "chromium":
            path = shutil.which("google-chrome") or shutil.which("chromium") or path
        browser = runtime.launch(executable_path=path, headless=True)
        try:
            test_site(browser, url, Path(temp), args.screenshots, stop)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
