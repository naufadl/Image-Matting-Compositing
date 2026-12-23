"""Perbandingan alpha feathering dan Poisson MIXED_CLONE sebelum harmonisasi."""
import argparse
import csv
from pathlib import Path

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
# FG, BG, pusat x, posisi dasar y, tinggi objek (fraksi ukuran latar).
# Gajah sengaja melewati batas frame mengikuti komposisi GT 03.
SCENES = [
    ("01", "01", .35, .946, .34),
    ("02", "02", .405, .963, .423),
    ("03", "03", .50, 1.054, .757),
    ("01", "04", .23, .938, .168),
    ("04", "05", .52, .958, .430),
    ("02", "04", .23, .945, .205),
]


def read(path, flags):
    img = cv.imread(str(path), flags)
    if img is None:
        raise ValueError(f"Tidak bisa membaca {path}")
    return img


def blend(fg, bg, x, bottom, height, kernel=3, threshold=128, original=None):
    if fg.ndim != 3 or fg.shape[2] != 4:
        raise ValueError("Foreground harus PNG dengan kanal alpha.")
    if kernel < 1 or kernel % 2 == 0 or not 1 <= threshold <= 255:
        raise ValueError("Kernel harus ganjil positif dan ambang harus 1–255.")
    h, w = bg.shape[:2]
    u, v, fw, fh = cv.boundingRect(fg[:, :, 3])
    if not fh or not 0 < height <= 2:
        raise ValueError("Periksa alpha atau tinggi objek.")
    nh = round(height * h)
    nw = round(fw * nh / fh)
    left, top = round(x * w) - nw // 2, round(bottom * h) - nh
    if min(nh, nw) < 4 or left >= w or top >= h or left+nw <= 0 or top+nh <= 0:
        raise ValueError("Objek terlalu kecil atau di luar gambar.")
    # Skala dan posisi objek sama untuk kedua metode.
    obj = cv.resize(fg[v:v+fh, u:u+fw], (nw, nh),
                    interpolation=cv.INTER_AREA if nh < fh else cv.INTER_LINEAR)
    # Margin melindungi tepi mask dari pemotongan internal seamlessClone.
    pad = max(kernel // 2 + 4, 12)
    src = cv.copyMakeBorder(obj[:, :, :3], pad, pad, pad, pad, cv.BORDER_REPLICATE)
    alpha = cv.copyMakeBorder(obj[:, :, 3], pad, pad, pad, pad, cv.BORDER_CONSTANT)
    dx, dy = left - pad, top - pad
    border = max(0, -dx, -dy, dx + src.shape[1] - w, dy + src.shape[0] - h) + 2
    canvas = cv.copyMakeBorder(bg, border, border, border, border, cv.BORDER_REFLECT_101)
    dx, dy = dx + border, dy + border

    # MIXED_CLONE memakai mask biner. Pusat mengikuti bounding box mask aktif.
    mask = cv.inRange(alpha, threshold, 255)
    clone_src = src
    if original is not None:
        # Foto asli mempertahankan kontras di kedua sisi kontur.
        original = cv.resize(original, (fg.shape[1], fg.shape[0]), interpolation=cv.INTER_AREA)
        sx, sy = nw/fw, nh/fh
        transform = np.float32([[sx, 0, pad-u*sx+(sx-1)/2],
                                [0, sy, pad-v*sy+(sy-1)/2]])
        clone_src = cv.warpAffine(original, transform, (src.shape[1], src.shape[0]),
                                  borderMode=cv.BORDER_REPLICATE)
        mask = cv.dilate(mask, cv.getStructuringElement(cv.MORPH_ELLIPSE, (17, 17)))
    mx, my, mw, mh = cv.boundingRect(mask)
    if min(mw, mh) < 4:
        raise ValueError("Mask terlalu kecil. Turunkan threshold.")
    center = (dx + mx + mw//2, dy + my + mh//2)
    mixed = cv.seamlessClone(clone_src, canvas, mask, center, cv.MIXED_CLONE)

    # Alpha blending dengan feathering Gaussian di sekitar batas.
    weight = cv.GaussianBlur(alpha.astype(np.float32)/255, (kernel, kernel), 0)[:, :, None]
    roi = canvas[dy:dy+src.shape[0], dx:dx+src.shape[1]]
    roi[:] = np.rint(weight * src + (1-weight) * roi).clip(0, 255).astype(np.uint8)
    crop = np.s_[border:border+h, border:border+w]
    return canvas[crop].copy(), mixed[crop].copy()


def save(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not cv.imwrite(str(path), image):
        raise OSError(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernel", type=int, default=3)
    parser.add_argument("--threshold", type=int, default=128)
    parser.add_argument("--fg", type=Path, help="PNG RGBA hasil matting")
    parser.add_argument("--bg", type=Path)
    parser.add_argument("--x", type=float, default=.5)
    parser.add_argument("--bottom", type=float, default=.92)
    parser.add_argument("--height", type=float, default=.45)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--context", action="store_true", help="Uji mask diperluas 8 px dari foto asli")
    args = parser.parse_args()
    if bool(args.fg) != bool(args.bg):
        parser.error("--fg dan --bg harus diberikan bersama.")
    if args.context and args.fg:
        parser.error("--context hanya tersedia untuk dataset proyek.")
    dest = args.output or ROOT/"results"/("demo_blending" if args.fg else
                                         "composite_context" if args.context else "composite")
    scenes = [("custom", "custom", args.x, args.bottom, args.height)] if args.fg else SCENES
    rows, records = [], []
    for f, b, x, bottom, height in scenes:
        fg = read(args.fg or ROOT/f"results/alpha/foreground_{f}.png", cv.IMREAD_UNCHANGED)
        bg = read(args.bg or ROOT/f"data/raw/background/bg_{b}.jpg", cv.IMREAD_COLOR)
        scale = min(1, 1280 / max(bg.shape[:2]))
        bg = cv.resize(bg, None, fx=scale, fy=scale, interpolation=cv.INTER_AREA)
        original = read(ROOT/f"data/raw/foreground/fg_{f}.jpg", cv.IMREAD_COLOR) if args.context else None
        alpha, mixed = blend(fg, bg, x, bottom, height, args.kernel, args.threshold, original)
        name = f"fg_{f}_bg_{b}"
        save(dest/f"{name}_alpha.png", alpha)
        save(dest/f"{name}_mixed.png", mixed)
        records.append([name, x, bottom, height, args.kernel, args.threshold])
        tiles = []
        for label, img in [(f"FG {f} / BG {b}", bg), ("Alpha blending", alpha),
                           ("Poisson MIXED_CLONE", mixed)]:
            tile = np.full((395, 280, 3), (46, 32, 20), np.uint8)
            cv.putText(tile, label, (9, 23), cv.FONT_HERSHEY_SIMPLEX, .62, (255, 255, 255), 1, cv.LINE_AA)
            k = min(270/img.shape[1], 360/img.shape[0])
            small = cv.resize(img, None, fx=k, fy=k, interpolation=cv.INTER_AREA)
            sh, sw = small.shape[:2]
            tile[30:30+sh, 5:5+sw] = small
            tiles.append(tile)
        rows.append(np.hstack(tiles))
    save(dest/"comparison.jpg", np.vstack(rows))
    with (dest/"settings.csv").open("w", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["pair", "x", "bottom", "height", "kernel", "threshold"])
        writer.writerows(records)
    print(dest)


if __name__ == "__main__":
    main()
