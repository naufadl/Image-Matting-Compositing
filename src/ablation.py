"""Uji ukuran kernel Gaussian pada alpha blending FG 03 dan BG 03."""
import csv
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parents[1]/".cache/mpl"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import cv2 as cv
import lpips
import numpy as np
import torch
from PIL import Image, ImageOps

import blending
from evaluation import DATA, RESULTS, read, scores

KERNELS = (3, 7, 15, 31)
PAIR = "fg_03_bg_03"
OUT = RESULTS/"ablation"
INK = "#153047"


def comparison(images):
    fig, axes = plt.subplots(2, 5, figsize=(12, 5.5), height_ratios=[4, 3])
    fig.subplots_adjust(left=.015, right=.985, top=.91, bottom=.065, wspace=.04, hspace=.05)
    titles = ["GT 03"] + [f"{k} × {k}" for k in KERNELS]
    x, y, side = 735, 502, 140
    for j, (image, title) in enumerate(zip(images, titles)):
        top, bottom = axes[:, j]
        top.imshow(image)
        top.add_patch(Rectangle((x, y), side, side, fill=False, lw=1.4, edgecolor="#ffb526"))
        top.set_title(title, color=INK, weight="bold")
        bottom.imshow(image[y:y+side, x:x+side], interpolation="nearest")
        top.axis("off")
        bottom.axis("off")
    fig.text(.5, .017, "Detail tepi telinga  •  crop 140 × 140 piksel pada koordinat yang sama",
             ha="center", color=INK)
    fig.savefig(OUT/"comparison.png", dpi=155)
    plt.close(fig)


def graph(rows):
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.2))
    fig.subplots_adjust(left=.073, right=.97, bottom=.21, top=.72, wspace=.43)
    fig.text(.018, .9, "Pengaruh ukuran kernel Gaussian", fontsize=17, weight="bold", color=INK)
    fig.text(.018, .825, "FG 03 + BG 03   /   Alpha blending tanpa harmonisasi   /   Acuan GT 03",
             fontsize=10, color="#476177")
    for col, (ax, title, color) in enumerate(zip(axes,
            ["PSNR (dB) ↑", "SSIM ↑", "LPIPS ↓"], ["#12659a", "#008275", "#a54a27"]), 1):
        values = np.array([row[col] for row in rows])
        ax.plot(KERNELS, values, "o-", color=color, lw=2, markersize=6)
        ax.margins(x=.13, y=.28)
        ax.set_xticks(KERNELS)
        ax.set_title(title, color=color, weight="bold")
        ax.set_xlabel("Sisi kernel (piksel)", color=INK)
        ax.ticklabel_format(useOffset=False, style="plain", axis="y")
        ax.tick_params(labelsize=8, colors=INK, length=0, pad=5)
        ax.grid(axis="y", color="#dce5eb")
        ax.spines[:].set_visible(False)
        for k, v in zip(KERNELS, values):
            offset = {3: (-3, 16), 7: (10, -16), 15: (0, 11), 31: (0, 11)}[k]
            ax.annotate(f"{v:.5f}", (k,v), xytext=offset, textcoords="offset points",
                        ha="left" if k == 7 else "center", color=color, fontsize=8)
    fig.savefig(OUT/"metrics.png", dpi=155)
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(min(4, torch.get_num_threads()))
    cfg = next(r for r in read(RESULTS/"composite/settings.csv") if r["pair"] == PAIR)
    fg = blending.read(RESULTS/"alpha/foreground_03.png", cv.IMREAD_UNCHANGED)
    bg = blending.read(DATA/"raw/background/bg_03.jpg", cv.IMREAD_COLOR)
    bg = cv.resize(bg, (960, 1280), interpolation=cv.INTER_AREA)
    gt = ImageOps.exif_transpose(Image.open(DATA/"raw/ground_truth/gt_03.jpg")).convert("RGB")
    ref = np.asarray(gt.resize((960, 1280), Image.Resampling.LANCZOS))
    model = lpips.LPIPS(net="squeeze", version="0.1", verbose=False).eval()
    images, rows = [ref], []
    for k in KERNELS:
        # Hanya kanal alpha yang diberi GaussianBlur. Keluaran Poisson tidak dinilai.
        result, _ = blending.blend(fg, bg, float(cfg["x"]), float(cfg["bottom"]),
                                   float(cfg["height"]), k, int(cfg["threshold"]))
        if k == int(cfg["kernel"]):
            baseline = blending.read(RESULTS/f"composite/{PAIR}_alpha.png", cv.IMREAD_COLOR)
            if not np.array_equal(result, baseline):
                raise ValueError("Komposit baseline berubah. Jalankan ulang blending.py.")
        rgb = cv.cvtColor(result, cv.COLOR_BGR2RGB)
        rows.append((k, *scores(ref, rgb, model)))
        images.append(rgb)
        blending.save(OUT/f"{PAIR}_k{k:02}.png", result)
        print(rows[-1], flush=True)
    with (OUT/"metrics.csv").open("w", newline="", encoding="utf8") as file:
        writer = csv.writer(file)
        writer.writerow(["kernel", "psnr_db", "ssim", "lpips_squeeze_v01"])
        writer.writerows(rows)
    comparison(images)
    graph(rows)


if __name__ == "__main__":
    main()
