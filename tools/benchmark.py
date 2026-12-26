"""Reproducible, offline converter benchmarks. Run with python tools/benchmark.py.

Each case runs in a fresh interpreter so JPEG preparation and previously decoded
images do not contribute to its peak RSS. Only temporary files are written.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
from pathlib import Path
import statistics
import sys
import tempfile
import time

from PIL import Image, __version__ as PILLOW_VERSION

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def prepare(directory):
    for i in range(300):
        folder = directory / "sources" / str(i)
        folder.mkdir(parents=True)
        with Image.new("RGB", (16, 16), (i % 256, 45, 96)) as image:
            image.save(folder / "image.png")
    with Image.open(ROOT / "site/assets/alpine-original.jpg") as sample:
        with sample.resize((6400, 4800)) as large:
            large.save(directory / "photo.jpg", quality=90)


def measure(directory, case, rounds):
    import webp_converter as converter

    durations = []
    if case == "batch":
        items = converter.collect_files([directory / "sources"])
        options = converter.Options(workers=8)
    else:
        items = [converter.Item(directory / "photo.jpg")]
        options = converter.Options(max_edge=800, workers=1)
    for i in range(rounds):
        output = directory / case / str(i)
        start = time.perf_counter()
        result = converter.run_batch(items, options, output)
        durations.append(time.perf_counter() - start)
        if result.ok != len(items) or len({item.dst for item in items}) != result.ok:
            raise RuntimeError(f"Unexpected conversion results: {result}")
        expected = (16, 16) if case == "batch" else (800, 600)
        for item in items:
            with Image.open(item.dst) as image:
                if image.format != "WEBP" or image.size != expected:
                    raise RuntimeError(f"Unexpected output: {item.dst}")
                image.load()
    summary = f"{case} ({len(items)} images): median {statistics.median(durations):.3f} s"
    if sys.platform in ("linux", "darwin"):
        import resource
        divisor = 1024 ** 2 if sys.platform == "darwin" else 1024
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / divisor
        summary += f", peak RSS {peak:.1f} MiB"
    return summary


def run_isolated(function, *args):
    with ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn")) as pool:
        return pool.submit(function, *args).result()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=5)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("--rounds must be positive")
    print(f"Python {sys.version.split()[0]}, Pillow {PILLOW_VERSION}, {args.rounds} runs per case", flush=True)
    with tempfile.TemporaryDirectory(prefix="webpforge_bench_") as temp:
        directory = Path(temp)
        run_isolated(prepare, directory)
        for case in ("batch", "jpeg"):
            print(run_isolated(measure, directory, case, args.rounds), flush=True)


if __name__ == "__main__":
    main()
