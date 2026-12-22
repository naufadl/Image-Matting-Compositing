"""Closed-form matting untuk satu pasangan foto/trimap atau semua FG."""
import argparse
import csv
import os
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("NUMBA_CACHE_DIR", str(ROOT / ".cache" / "numba"))
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from PIL import Image, ImageOps, ImageDraw
from pymatting import estimate_alpha_cf, estimate_foreground_ml


def extract(photo, mask, limit, epsilon):
    with Image.open(photo) as src:
        image = ImageOps.exif_transpose(src).convert("RGB")
    with Image.open(mask) as src:
        trimap = src.convert("L")
    if image.size != trimap.size:
        raise ValueError(f"Ukuran foto dan trimap berbeda: {photo}, {mask}")
    if set(np.unique(trimap)) != {0, 128, 255}:
        raise ValueError(f"{mask} harus memiliki tiga label 0, 128, 255")
    # Batasi ukuran matriks Laplacian. Nearest menjaga label trimap tetap diskret.
    image.thumbnail((limit, limit), Image.Resampling.LANCZOS)
    trimap = trimap.resize(image.size, Image.Resampling.NEAREST)
    rgb = np.asarray(image, dtype=np.float64) / 255
    labels = np.asarray(trimap)
    if len(np.unique(labels)) != 3:
        raise ValueError("Label hilang setelah resize. Naikkan --max-side.")
    guide = np.where(labels == 128, 0.5, labels / 255.0)
    alpha = estimate_alpha_cf(rgb, guide, laplacian_kwargs={"epsilon": epsilon})
    # Estimasi warna objek di tepi untuk mengurangi warna latar asal.
    fg = estimate_foreground_ml(rgb, alpha)
    if not np.isfinite(alpha).all() or not np.isfinite(fg).all():
        raise ValueError("Estimasi menghasilkan nilai tidak valid")
    matte = Image.fromarray(np.rint(alpha.clip(0, 1) * 255).astype(np.uint8))
    cutout = Image.fromarray(np.rint(fg.clip(0, 1) * 255).astype(np.uint8))
    cutout.putalpha(matte)
    return image, trimap, matte, cutout


def preview(images, name, draft):
    row = Image.new("RGB", (900, 298), "#152535")
    draw = ImageDraw.Draw(row)
    for j, (img, title) in enumerate(zip(images, ["Foto", "Trimap", "Alpha", "Foreground"])):
        x = 14 + j * 222
        if j == 1 and draft:
            title += " (draf)"
        draw.text((x, 7), name + "  /  " + title, fill="white")
        tile = ImageOps.contain(img, (205, 265))
        if img.mode == "RGBA":
            ygrid, xgrid = np.indices((tile.height, tile.width))
            board = Image.fromarray((145 + 50*((xgrid//12 + ygrid//12) % 2)).astype("uint8"))
            row.paste(board.convert("RGB"), (x, 25))
        row.paste(tile, (x, 25), tile if img.mode == "RGBA" else None)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path)
    parser.add_argument("--trimap", type=Path)
    parser.add_argument("--max-side", type=int, default=1280)
    parser.add_argument("--epsilon", type=float, default=1e-7)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if bool(args.image) != bool(args.trimap):
        parser.error("Gunakan --image dan --trimap bersamaan.")
    if args.max_side < 1 or not 0 < args.epsilon < float("inf"):
        parser.error("Ukuran dan epsilon harus positif.")
    output = args.output or ROOT / "results" / ("demo" if args.image else "alpha")
    data = ROOT / "data"
    photos = [args.image] if args.image else sorted((data/"raw/foreground").glob("fg_*.jpg"))
    if not photos:
        parser.error("Foto foreground tidak ditemukan.")
    output.mkdir(parents=True, exist_ok=True)
    rows, records = [], []
    for photo in photos:
        key = photo.stem.removeprefix("fg_")
        mask = args.trimap or data/"trimap"/f"trimap_{key}.png"
        if not mask.is_file():
            raise FileNotFoundError(f"Trimap belum disimpan: {mask}")
        draft = mask.parent.name == "drafts"
        print(photo.name, mask, flush=True)
        start = perf_counter()
        images = extract(photo, mask, args.max_side, args.epsilon)
        elapsed = round(perf_counter()-start, 3)
        images[2].save(output/f"alpha_{key}.png")
        images[3].save(output/f"foreground_{key}.png")
        rows.append(preview(images, photo.stem, draft))
        source = mask.relative_to(ROOT) if mask.is_relative_to(ROOT) else mask
        records.append([photo.name, source.as_posix(), *images[0].size,
                        args.epsilon, elapsed])
        print(f"{elapsed} detik", flush=True)
    grid = Image.new("RGB", (900, 298*len(rows)))
    for i, row in enumerate(rows):
        grid.paste(row, (0, i*298))
    grid.save(output/"preview.jpg", quality=95)
    with (output/"matting.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["image","trimap","width","height","epsilon","seconds"])
        writer.writerows(records)


if __name__ == "__main__":
    main()
