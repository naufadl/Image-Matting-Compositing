"""Evaluasi komposit, statistik Lab, dan alpha pada crop beranotasi manual."""
import csv
from pathlib import Path

import lpips
import numpy as np
import torch
from PIL import Image, ImageOps, ImageDraw
from skimage.metrics import peak_signal_noise_ratio, structural_similarity

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RESULTS = ROOT / "results"
OUT = RESULTS / "metrics"
NEAREST = Image.Resampling.NEAREST
CROPS = [("02", 240, 80), ("03", 130, 570)]  # x,y pada resolusi hasil matting


def read(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def write(name, columns, rows):
    with (OUT/name).open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(columns.split())
        writer.writerows(rows)


def tensor(rgb):
    return torch.from_numpy(rgb.copy()).permute(2, 0, 1)[None].float()/127.5 - 1


@torch.inference_mode()
def scores(ref, pred, model):
    if ref.shape != pred.shape:
        raise ValueError("Dimensi komposit dan acuan berbeda.")
    psnr = peak_signal_noise_ratio(ref, pred, data_range=255)
    ssim = structural_similarity(ref, pred, channel_axis=2, data_range=255,
                                 gaussian_weights=True, sigma=1.5, use_sample_covariance=False)
    distance = model(tensor(ref), tensor(pred)).item()
    return float(psnr), float(ssim), distance


def composites():
    torch.set_num_threads(min(4, torch.get_num_threads()))
    model = lpips.LPIPS(net="squeeze", version="0.1", verbose=False).eval()
    rows, skipped = [], []
    for cfg in read(RESULTS/"composite/settings.csv"):
        pair = cfg["pair"]
        _, f, _, b = pair.split("_")
        gt = DATA/f"raw/ground_truth/gt_{f}.jpg"
        if f != b or not gt.exists():
            skipped.append([pair, "Tidak ada GT pasangan ini"])
            continue
        size = Image.open(RESULTS/f"composite/{pair}_alpha.png").size
        ref = ImageOps.exif_transpose(Image.open(gt)).convert("RGB").resize(size, Image.Resampling.LANCZOS)
        panels = [("GT "+f, ref)]
        for method in ("alpha", "mixed"):
            for folder, strength in [("composite", 0), ("harmonization", 1)]:
                pred = Image.open(RESULTS/f"{folder}/{pair}_{method}.png").convert("RGB")
                values = scores(np.asarray(ref), np.asarray(pred), model)
                rows.append([pair, method, strength, *values])
                panels.append((method.title()+(" + Lab" if strength else ""), pred))
                print(pair, method, strength, *values, flush=True)
        grid = Image.new("RGB", (1100, 316), "#142132")
        for j, (label, frame) in enumerate(panels):
            ImageDraw.Draw(grid).text((220*j+6, 6), label, fill="white")
            grid.paste(ImageOps.contain(frame, (216, 288)), (j*220+2, 24))
        grid.save(OUT/f"{pair}.jpg", quality=95)
    write("composite.csv", "pair method lab psnr_db ssim lpips_squeeze_v01", rows)
    write("no_reference.csv", "pair reason", skipped)


def alpha_scores(pred, gt, trimap):
    unknown = trimap == 128
    if not unknown.any():
        raise ValueError("Crop tidak memuat wilayah unknown.")
    delta = (pred[unknown].astype(float) - gt[unknown])/255
    return np.abs(delta).sum(), np.mean(delta**2)


def alpha_crops():
    folder = DATA/"alpha_gt"
    folder.mkdir(exist_ok=True)
    sources = {r["image"]: ROOT/r["trimap"] for r in read(RESULTS/"alpha/matting.csv")}
    rows = []
    for key, x, y in CROPS:
        matte = Image.open(RESULTS/f"alpha/alpha_{key}.png")
        if matte.size != (960, 1280):
            raise ValueError("Crop manual ditentukan untuk resolusi 960 x 1280.")
        box = (x, y, x+200, y+200)
        photo = ImageOps.exif_transpose(Image.open(DATA/f"raw/foreground/fg_{key}.jpg"))
        photo.thumbnail(matte.size, Image.Resampling.LANCZOS)
        photo.crop(box).save(OUT/f"crop_{key}.png")
        tri = Image.open(sources[f"fg_{key}.jpg"]).resize(matte.size, NEAREST).crop(box)
        tri.save(OUT/f"trimap_crop_{key}.png")
        count = int((np.asarray(tri)==128).sum())
        gt = folder/f"alpha_gt_{key}.png"
        values = ["", ""]
        status = "Perlu anotasi"
        if gt.exists():
            annotation = Image.open(gt)
            if annotation.mode != "L" or annotation.size != (200, 200):
                raise ValueError(f"{gt} harus PNG grayscale 8-bit 200 x 200.")
            values = alpha_scores(np.asarray(matte.crop(box)), np.asarray(annotation), np.asarray(tri))
            status = "OK"
            suggestion = folder/"suggestions"/f"suggestion_{key}.png"
            if suggestion.exists() and np.array_equal(np.asarray(annotation), np.asarray(Image.open(suggestion))):
                status = "Identik dengan suggestion otomatis"
        rows.append([key, x, y, count, gt.name, status, *values])
    write("alpha.csv", "fg x y unknown_pixels reference status sad_raw mse", rows)


def lab_summary():
    stats = read(RESULTS/"harmonization/lab_stats.csv")
    rows = []
    for metric in ("mean", "std"):
        for channel in ("L*", "a*", "b*"):
            group = [r for r in stats if r["channel"]==channel and r["metric"]==metric]
            rows.append([metric, channel, len(group), *[
                np.mean([float(r[k]) for r in group]) for k in ("gap_before", "gap_after")]])
    write("lab_summary.csv", "metric channel pairs gap_before gap_after", rows)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    alpha_crops()
    lab_summary()
    composites()
