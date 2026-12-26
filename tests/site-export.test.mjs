import test from "node:test";
import assert from "node:assert/strict";
import { exportSettings, sameSettings, encodeToTarget } from "../site/export-settings.js";

const webp = (size) => ({ size, type: "image/webp" });

test("resizing uses the oriented dimensions, preserves proportions and never enlarges", () => {
  assert.deepEqual(exportSettings(1600, 1200, 80, "720", "150"),
    { width: 720, height: 540, quality: 80, targetBytes: 150000 });
  assert.deepEqual(exportSettings(1200, 1600, 75, "720", ""),
    { width: 540, height: 720, quality: 75, targetBytes: 0 });
  const full = exportSettings(800, 600, 85, "", "");
  assert.ok(sameSettings(full, exportSettings(800, 600, 85, "1920", "")));
  assert.equal(exportSettings(1, 8192, 80, "1", "").width, 1);
  for (const key of ["width", "height", "targetBytes", "quality"])
    assert.ok(!sameSettings(full, { ...full, [key]: full[key] + 1 }));
  assert.equal(sameSettings(null, full), false);
});

test("typed limits reject invalid values instead of silently exporting a full-size image", () => {
  for (const edge of ["0", "-10", "1.5", "8193", "abc", NaN])
    assert.throws(() => exportSettings(100, 80, 50, edge, ""), /最长边/);
  for (const size of ["0", "-10", ".7", "1.5", "x", "1e30", NaN])
    assert.throws(() => exportSettings(100, 80, 50, "", size), /目标体积/);
});

test("a regular export or an already small image uses a single encode", async () => {
  for (const targetBytes of [0, 5000, 8000]) {
    const calls = [];
    const result = await encodeToTarget({ quality: 80, targetBytes }, (q) => {
      calls.push(q);
      return webp(5000);
    });
    assert.deepEqual(calls, [80]);
    assert.equal(result.quality, 80);
  }
});

test("a target finds the highest fitting quality on a monotone curve in at most eight tries", async () => {
  for (const ceiling of [1, 2, 50, 80, 100]) {
    for (let fit = 1; fit <= ceiling; fit++) {
      const calls = [];
      const result = await encodeToTarget({ quality: ceiling, targetBytes: fit * 1000 },
        async (q) => { calls.push(q); return webp(q * 1000); });
      assert.equal(result.quality, fit);
      assert.ok(calls.length <= 8);
      assert.ok(calls.every((q) => q >= 1 && q <= ceiling));
      assert.equal(new Set(calls).size, calls.length);
    }
  }
});

test("impossible targets retain the smallest sampled result even when sizes fluctuate", async () => {
  const result = await encodeToTarget({ quality: 8, targetBytes: 1000 },
    async (q) => webp(q === 2 ? 1400 : 1500 + q * 100));
  assert.equal(result.blob.size, 1400);
  assert.equal(result.quality, 2);
});

test("obsolete exports stop after the current encode and invalid browser output is rejected", async () => {
  let calls = 0;
  const settings = { quality: 80, targetBytes: 1000 };
  const stale = await encodeToTarget(settings,
    () => { calls++; return webp(2000); }, () => calls === 0);
  assert.equal(calls, 1);
  assert.equal(stale, null);
  for (const blob of [null, webp(0), { type: "image/png", size: 123 }])
    await assert.rejects(encodeToTarget(settings, () => blob), /不支持 WebP/);
});
