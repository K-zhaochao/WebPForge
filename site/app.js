import { t, setText, setAttributeText } from "./interface.js";
import { bindImageIngress } from "./image-input.js";
import { encodeToTarget, exportSettings, sameSettings } from "./export-settings.js";
import {
  ImageInputError,
  MAX_FILE_BYTES,
  inspectImage,
  validateDimensions,
  formatBytes,
  getSavings,
  outputFilename,
} from "./image-codec.js";
import "./pwa.js";

document.documentElement.classList.add("js");
const $ = (selector) => document.querySelector(selector);
const header = $(".site-header");
const menu = $(".menu-toggle");
const navigation = $("#primary-nav");
const setMenu = (open) => {
  header.classList.toggle("is-open", open);
  menu.setAttribute("aria-expanded", String(open));
  setAttributeText(menu, "aria-label", open ? "关闭导航菜单" : "打开导航菜单");
};
menu.addEventListener("click", () =>
  setMenu(menu.getAttribute("aria-expanded") !== "true"),
);
navigation.addEventListener("click", (event) => {
  if (event.target.closest("a")) setMenu(false);
});
document.addEventListener("click", (event) => {
  if (!header.contains(event.target)) setMenu(false);
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && menu.getAttribute("aria-expanded") === "true") {
    setMenu(false);
    menu.focus();
  }
});
const mobileQuery = matchMedia("(max-width: 1040px)");
mobileQuery.addEventListener("change", () => setMenu(false));

const comparison = $("#comparison");
const compareRange = $("#compare-range");
const beforeImage = $("#before-image");
const afterImage = $("#after-image");
const qualityRange = $("#quality-range");
const qualityValue = $("#quality-value");
const maxEdge = $("#max-edge");
const targetSize = $("#target-size");
const feedback = $("#export-feedback");
const status = $("#conversion-status");
const indicator = $("#result-indicator");
const download = $("#download-result");
const fileInput = $("#file-input");
const sampleButtons = [...document.querySelectorAll("[data-sample]")];
const tool = $("#converter-tool");
const dropzone = $("#upload-dropzone");
const resultPanel = $("#conversion-lab");
const stepItems = [...document.querySelectorAll("[data-step]")];

const state = {
  source: null,
  output: null,
  sourceVersion: 0,
  encodeVersion: 0,
  loading: false,
  timer: null,
  readController: null,
  encodeChain: Promise.resolve(),
  samples: new Map(),
  selectionVersion: 0,
  stage: "select",
};

function syncWorkbench() {
  const hasSource = Boolean(state.source);
  tool.classList.toggle("has-image", hasSource);
  dropzone.classList.toggle("is-compact", hasSource);
  $("#drop-guide").hidden = hasSource;
  $("#source-summary").hidden = !hasSource;
  $("#reset-converter").hidden = !hasSource && !state.loading;
  $("#sample-notice").hidden = !state.source?.sampleId;
  resultPanel.hidden = !hasSource;
  setText($("#upload-label"), hasSource ? "更换图片" : "选择图片");
  if (hasSource) {
    $("#current-source-name").textContent = state.source.file.name;
    $("#current-source-name").title = state.source.file.name;
    setText($("#source-kind"), state.source.sampleId ? "示例图片" : "你的图片");
  }
  const active = state.stage === "select" ? 0 : state.stage === "download" ? 2 : 1;
  stepItems.forEach((item, index) => {
    item.classList.toggle("is-complete", index < active);
    if (index === active) item.setAttribute("aria-current", "step");
    else item.removeAttribute("aria-current");
  });
  resultPanel.setAttribute("aria-busy", String(state.loading || state.stage === "convert"));
}

function setStatus(message, error = false) {
  setText(status, message);
  status.classList.toggle("is-error", error);
  syncWorkbench();
}

function reportInputError(message) {
  setStatus(message, true);
  // A picker opened from the homepage can fail far above this status line.
  const bounds = status.getBoundingClientRect();
  if (bounds.top < header.offsetHeight || bounds.bottom > window.innerHeight)
    status.scrollIntoView({ block: "center" });
}

function disableSettings(disabled) {
  for (const input of [qualityRange, maxEdge, targetSize]) input.disabled = disabled;
}

function readSettings() {
  const image = state.source.image;
  return exportSettings(image.naturalWidth, image.naturalHeight, Number(qualityRange.value),
    maxEdge.validity.badInput ? NaN : maxEdge.value,
    targetSize.validity.badInput ? NaN : targetSize.value);
}

function currentOutput() {
  if (!state.output || state.output.source !== state.source) return false;
  try { return sameSettings(state.output.settings, readSettings()); }
  catch { return false; }
}

function setFeedback(message, values = {}, warning = false) {
  setText(feedback, message, values);
  feedback.classList.toggle("is-warning", warning);
}

function syncDownload() {
  const ready = !state.loading && state.stage === "download" && currentOutput();
  download.setAttribute("aria-disabled", String(!ready));
  download.tabIndex = ready ? 0 : -1;
  if (ready) {
    download.href = state.output.url;
    download.download = outputFilename(state.source.file.name);
  } else {
    download.removeAttribute("href");
    download.removeAttribute("download");
  }
  return ready;
}

function showPending(message) {
  state.stage = "convert";
  setText(indicator, "转换中");
  $("#saving-number").textContent = "…";
  setText($("#saving-label"), "正在计算真实体积");
  $("#converted-size").textContent = "—";
  $("#original-size-bar").style.width = "100%";
  $("#output-size-bar").style.width = "0%";
  setFeedback(message);
  setStatus(message);
  syncDownload();
}

function renderResult(output) {
  state.stage = "download";
  const savings = getSavings(output.source.file.size, output.blob.size);
  const number = $("#saving-number");
  number.textContent = savings.number;
  const unit = document.createElement("small");
  unit.textContent = savings.unit;
  number.append(unit);
  number.style.fontSize =
    savings.number.length > 5 ? "clamp(30px, 4vw, 52px)" : "";
  setText($("#saving-label"), savings.label);
  $("#original-size").textContent = formatBytes(output.source.file.size);
  $("#converted-size").textContent = formatBytes(output.blob.size);
  const largest = Math.max(output.source.file.size, output.blob.size);
  $("#original-size-bar").style.width = `${100 * output.source.file.size / largest}%`;
  $("#output-size-bar").style.width = `${100 * output.blob.size / largest}%`;
  const { width, height, targetBytes } = output.settings;
  const missed = targetBytes > 0 && output.blob.size > targetBytes;
  const details = ["{width} × {height} px · 画质 {quality}"];
  if (targetBytes) details.push("·", missed
    ? "超出目标，已保留本轮最小结果。可缩短最长边再试。"
    : "已达到体积目标。");
  setFeedback(details, { width, height, quality: output.quality }, missed);
  setText(indicator, "真实转换");
  afterImage.src = output.url;
  setAttributeText(afterImage, "alt", "{name}，质量 {quality} 的 WebP 转换结果", {name: sourceLabel(output.source), quality: output.quality});
  setStatus(
    savings.smaller
      ? "转换完成。图片没有离开你的设备。"
      : "转换完成。如实保留结果，也如实显示大小。",
  );
  syncDownload();
}

function updateQualityLabel() {
  const quality = Number(qualityRange.value);
  qualityValue.value = String(quality);
  const position = ((quality - 1) / 99) * 100;
  qualityRange.style.background = `linear-gradient(to right, var(--lime) ${position}%, #515b45 ${position}%)`;
  setText($("#quality-label"), targetSize.value ? "画质上限" : "转换画质");
  setText($("#quality-help"),
    targetSize.value ? "在上限内自动调整画质，尽量达到目标体积。"
    : quality === 100
      ? "100 仍为有损编码。需要无损？请用桌面版。"
      : quality < 50
        ? "体积更小了，也请留意纹理与边缘的细节。"
        : quality > 85
          ? "为细节多留一点空间，文件也会相应增大。"
          : quality === 80
            ? "80，适合大多数网页图片的起点。"
            : "让体积与细节，找到适合这张图片的平衡。");
}

function queueEncoding(immediate = false, recoveryNotice = null) {
  clearTimeout(state.timer);
  const version = ++state.encodeVersion;
  if (!state.source || state.loading) return;
  const source = state.source;
  for (const input of [maxEdge, targetSize])
    input.setAttribute("aria-invalid", String(!input.validity.valid));
  let settings;
  try {
    settings = readSettings();
  } catch (error) {
    state.stage = "error";
    setText(indicator, "未完成");
    $("#saving-number").textContent = "—";
    $("#converted-size").textContent = "—";
    $("#output-size-bar").style.width = "0%";
    setText($("#saving-label"), "请检查导出设置");
    setFeedback(error.message, {}, true);
    setStatus(error.message, true);
    syncDownload();
    return;
  }
  if (currentOutput()) {
    renderResult(state.output);
    if (recoveryNotice) reportInputError(recoveryNotice);
    return;
  }
  const isCurrent = () => version === state.encodeVersion && source === state.source && !state.loading;
  showPending(settings.targetBytes ? "正在尝试不同画质…" : "正在本地生成 WebP…");
  if (recoveryNotice) reportInputError(recoveryNotice);
  state.timer = setTimeout(
    () => {
      // Serial encoding keeps memory bounded. Obsolete queued requests are skipped;
      // in-flight callbacks may finish, but cannot replace a newer image or result.
      state.encodeChain = state.encodeChain.then(async () => {
        if (!isCurrent()) return;
        const canvas = document.createElement("canvas");
        let url;
        try {
          canvas.width = settings.width;
          canvas.height = settings.height;
          const context = canvas.getContext("2d");
          if (!context)
            throw new ImageInputError(
              "浏览器无法创建图片画布，请换用较新的浏览器，或下载桌面版。",
            );
          context.imageSmoothingQuality = "high";
          context.drawImage(source.image, 0, 0, settings.width, settings.height);
          const result = await encodeToTarget(settings, (quality) =>
            new Promise((resolve) => canvas.toBlob(resolve, "image/webp", quality / 100)),
            isCurrent);
          if (!result || !isCurrent()) return;
          const { blob, quality } = result;
          // Release the pixel buffer before allocating a decoder for the result.
          canvas.width = canvas.height = 0;
          url = URL.createObjectURL(blob);
          const check = new Image();
          check.src = url;
          await check.decode();
          if (!isCurrent()) return;
          if (check.naturalWidth !== settings.width || check.naturalHeight !== settings.height)
            throw new Error("Unexpected output dimensions");
          const previous = state.output;
          state.output = { source, settings, quality, blob, url };
          url = null;
          renderResult(state.output);
          if (recoveryNotice) setStatus(recoveryNotice, true);
          if (previous) URL.revokeObjectURL(previous.url);
        } catch (error) {
          if (version !== state.encodeVersion) return;
          state.stage = "error";
          setText(indicator, "未完成");
          $("#saving-number").textContent = "—";
          setText($("#saving-label"), "换个设置，或使用桌面版");
          const message = error instanceof ImageInputError ? error.message
            : "转换没有完成。请重选图片，或使用桌面版再试一次。";
          setFeedback(message, {}, true);
          setStatus(message, true);
          // A previous output can remain visible, but must never be downloadable
          // as if it belonged to this failed request.
          if (state.output) URL.revokeObjectURL(state.output.url);
          state.output = null;
          afterImage.src = source.url;
          syncDownload();
        } finally {
          if (url) URL.revokeObjectURL(url);
          canvas.width = 0;
          canvas.height = 0;
        }
      });
    },
    immediate ? 0 : 160,
  );
}

async function loadSource(getFile, label, sampleId = null) {
  ++state.selectionVersion; // Cancels sample clicks waiting for their manifest.
  const version = ++state.sourceVersion;
  ++state.encodeVersion;
  clearTimeout(state.timer);
  state.readController?.abort();
  state.readController = new AbortController();
  state.loading = true;
  state.stage = "convert";
  disableSettings(true);
  setText(indicator, "读取中");
  setStatus("正在读取图片，准备本地转换…");
  syncDownload();
  let url;
  try {
    const file = await getFile(state.readController.signal);
    if (version !== state.sourceVersion) return;
    if (file.size > MAX_FILE_BYTES)
      throw new ImageInputError("图片超过 20 MB，请使用桌面版处理这个文件。");
    const metadata = inspectImage(await file.arrayBuffer());
    if (version !== state.sourceVersion) return;
    url = URL.createObjectURL(file.slice(0, file.size, metadata.mime));
    const image = new Image();
    image.src = url;
    await image.decode();
    if (version !== state.sourceVersion) return;
    validateDimensions(image.naturalWidth, image.naturalHeight);
    const previousSource = state.source;
    const previousOutput = state.output;
    state.source = {
      file,
      label: label || file.name,
      sampleId,
      image,
      url,
      metadata,
    };
    url = null;
    state.output = null;
    state.loading = false;
    beforeImage.src = state.source.url;
    afterImage.src = state.source.url;
    setAttributeText(beforeImage, "alt", "{name}原图", {name: sourceLabel(state.source)});
    setAttributeText(afterImage, "alt", "{name}，正在生成 WebP", {name: sourceLabel(state.source)});
    $("#before-format").textContent = metadata.label;
    $("#image-name").textContent = sampleId
      ? `${sourceLabel(state.source)} · ${file.name}`
      : file.name;
    $("#image-name").title = file.name;
    $("#image-dimensions").textContent =
      `${image.naturalWidth} × ${image.naturalHeight} PX`;
    $("#original-size").textContent = formatBytes(file.size);
    sampleButtons.forEach((button) => {
      const selected = button.dataset.sample === sampleId;
      button.classList.toggle("is-active", selected);
      button.setAttribute("aria-pressed", String(selected));
    });
    disableSettings(false);
    if (previousSource) URL.revokeObjectURL(previousSource.url);
    if (previousOutput) URL.revokeObjectURL(previousOutput.url);
    queueEncoding(true);
    resultPanel.focus({ preventScroll: true });
    resultPanel.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth", block: "start" });
  } catch (error) {
    if (version !== state.sourceVersion) return;
    state.loading = false;
    state.stage = state.source ? "error" : "select";
    disableSettings(!state.source);
    const message =
      error instanceof ImageInputError
        ? error.message
        : "图片读取失败，请换一张图片，或重新选择示例。";
    if (currentOutput()) {
      renderResult(state.output);
    } else if (state.source) {
      // Invalid input must not strand a pending quality change. Resume the last
      // valid image with the current setting, keeping the input error visible.
      queueEncoding(true, [message, "已保留上一张图片继续处理。"]);
      return;
    } else {
      setText(indicator, "未完成");
      $("#saving-number").textContent = "—";
      setText($("#saving-label"), "选择一张静态图片，再试一次");
    }
    reportInputError(message);
    syncDownload();
  } finally {
    if (url) URL.revokeObjectURL(url);
  }
}

async function selectSample(id) {
  const selection = ++state.selectionVersion;
  await sampleManifest;
  if (selection !== state.selectionVersion) return;
  const sample = state.samples.get(id);
  if (!sample) {
    setStatus("示例暂时无法读取，你仍可以选择自己的图片。", true);
    return;
  }
  loadSource(
    async (signal) => {
      const response = await fetch(sample.source, { signal });
      if (!response.ok)
        throw new ImageInputError(
          "示例图片暂时无法载入，请稍后重试，或换成你的图片。",
        );
      return new File([await response.blob()], `${sample.id}.jpg`, {
        type: "image/jpeg",
      });
    },
    sample.label,
    id,
  );
}

function updateComparison() {
  const position = Number(compareRange.value);
  comparison.style.setProperty("--compare", `${position}%`);
  setAttributeText(compareRange, "aria-valuetext", "原图占左侧 {left}%，WebP 占右侧 {right}%", {left: position, right: 100 - position});
}
compareRange.addEventListener("input", updateComparison);
for (const input of [qualityRange, maxEdge, targetSize]) {
  input.addEventListener("input", () => {
    updateQualityLabel();
    queueEncoding();
  });
}
sampleButtons.forEach((button) =>
  button.addEventListener("click", () => selectSample(button.dataset.sample)),
);
document.querySelectorAll("[data-select-image]").forEach((button) => {
  button.addEventListener("click", (event) => { event.preventDefault(); fileInput.click(); });
});
const ingress = bindImageIngress({
  document,
  target: tool,
  onFile: (file) => loadSource(async () => file, file.name),
  onError: (error) => reportInputError(error.message),
  onDrag: (active) => dropzone.classList.toggle("is-drag-over", active),
});
fileInput.addEventListener("change", () => {
  ingress.accept(fileInput.files);
  fileInput.value = "";
});
$("#reset-converter").addEventListener("click", () => {
  ++state.selectionVersion;
  ++state.sourceVersion;
  ++state.encodeVersion;
  state.readController?.abort();
  clearTimeout(state.timer);
  if (state.source) URL.revokeObjectURL(state.source.url);
  if (state.output) URL.revokeObjectURL(state.output.url);
  state.source = state.output = null;
  state.loading = false;
  state.stage = "select";
  qualityRange.value = "80";
  disableSettings(true);
  for (const input of [maxEdge, targetSize]) {
    input.value = "";
    input.removeAttribute("aria-invalid");
  }
  setFeedback("");
  compareRange.value = "50";
  updateQualityLabel();
  updateComparison();
  beforeImage.removeAttribute("src");
  afterImage.removeAttribute("src");
  setAttributeText(beforeImage, "alt", "原图");
  setAttributeText(afterImage, "alt", "转换结果");
  for (const id of ["#image-name", "#current-source-name", "#image-dimensions"]) {
    $(id).textContent = "";
    $(id).removeAttribute("title");
  }
  for (const id of ["#saving-number", "#original-size", "#converted-size"]) $(id).textContent = "—";
  setText(indicator, "准备中");
  setText($("#saving-label"), "正在准备真实转换");
  $("#output-size-bar").style.width = "0%";
  $("#original-size-bar").style.width = "100%";
  sampleButtons.forEach((button) => { button.classList.remove("is-active"); button.setAttribute("aria-pressed", "false"); });
  setStatus("等待选择图片，选好后自动转换。");
  syncDownload();
  ingress.resetDrag();
  $("#upload-button").focus({ preventScroll: true });
  dropzone.scrollIntoView({ block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth" });
});
download.addEventListener("click", (event) => {
  if (!syncDownload()) event.preventDefault();
});

window.addEventListener("pagehide", (event) => {
  if (event.persisted) return;
  ++state.selectionVersion;
  ++state.sourceVersion;
  ++state.encodeVersion;
  state.readController?.abort();
  clearTimeout(state.timer);
  if (state.source) URL.revokeObjectURL(state.source.url);
  if (state.output) URL.revokeObjectURL(state.output.url);
});

function sourceLabel(source) { return source.sampleId ? t(source.label) : source.label; }
function refreshImageLabels() {
  if (!state.source) return;
  const name = sourceLabel(state.source);
  setAttributeText(beforeImage, "alt", "{name}原图", {name});
  setAttributeText(afterImage, "alt", state.output ? "{name}，质量 {quality} 的 WebP 转换结果" : "{name}，正在生成 WebP", {name, quality: state.output?.quality});
  $("#image-name").textContent = state.source.sampleId ? `${name} · ${state.source.file.name}` : state.source.file.name;
}
window.addEventListener("languagechange", () => { refreshImageLabels(); syncWorkbench(); });
updateQualityLabel();
updateComparison();
syncWorkbench();
const sampleManifest = fetch("assets/samples.json").then(async (response) => {
  if (!response.ok) throw new Error("Sample manifest unavailable.");
  const samples = await response.json();
  state.samples = new Map(samples.map((sample) => [sample.id, sample]));
}).catch(() => { /* Samples are optional; choosing a local image still works. */ });
