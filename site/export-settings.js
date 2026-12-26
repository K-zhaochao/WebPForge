import { ImageInputError, MAX_EDGE, validateDimensions } from "./image-codec.js";

// Keep the original aspect ratio. A limit larger than the input never upscales.
export function exportSettings(width, height, quality, edge, kilobytes) {
  validateDimensions(width, height);
  const maxEdge = edge === "" ? 0 : Number(edge);
  const targetBytes = kilobytes === "" ? 0 : Number(kilobytes) * 1000;
  if (edge !== "" && (!Number.isInteger(maxEdge) || maxEdge < 1 || maxEdge > MAX_EDGE))
    throw new ImageInputError("最长边请填 1 到 8192 的整数，留空保留原尺寸。");
  if (kilobytes !== "" && (!Number.isSafeInteger(targetBytes)
      || targetBytes < 1000 || targetBytes % 1000 !== 0))
    throw new ImageInputError("目标体积请填正整数，留空不限制体积。");
  const scale = maxEdge ? Math.min(1, maxEdge / Math.max(width, height)) : 1;
  return {
    width: Math.max(1, Math.round(width * scale)),
    height: Math.max(1, Math.round(height * scale)),
    quality,
    targetBytes,
  };
}

export function sameSettings(left, right) {
  return Boolean(left && right) && left.quality === right.quality
    && left.width === right.width && left.height === right.height
    && left.targetBytes === right.targetBytes;
}

/** Try the chosen quality first, then search below that ceiling. Encoded sizes
 * are not strictly monotone. Keep a measured result and report any overshoot.
 * With quality 1..100 this needs at most eight sequential canvas encodes. */
export async function encodeToTarget(settings, encode, isCurrent = () => true) {
  const { quality, targetBytes } = settings;
  let low = 1, high = quality, probe = quality;
  let best = null, smallest = null;
  while (low <= high) {
    if (!isCurrent()) return null;
    const blob = await encode(probe);
    if (!isCurrent()) return null;
    if (!blob || !blob.size || blob.type !== "image/webp")
      throw new ImageInputError(
        "当前浏览器不支持 WebP 编码，请使用新版 Chrome、Edge、Firefox，或下载桌面版。",
      );
    const candidate = { blob, quality: probe };
    if (!targetBytes) return candidate;
    if (blob.size <= targetBytes) {
      best = candidate;
      low = probe + 1;
    } else {
      if (!smallest || blob.size < smallest.blob.size) smallest = candidate;
      high = probe - 1;
    }
    probe = Math.floor((low + high) / 2);
  }
  return best || smallest;
}
