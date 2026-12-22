"""Transfer statistik Lab ke foreground sebelum kedua metode blending."""
import csv
import argparse
import cv2 as cv
import numpy as np

from blending import ROOT, blend, read, save


def lab(bgr):
    # Float OpenCV memakai L* 0–100 dan a*, b* berpusat di nol.
    return cv.cvtColor(bgr.astype(np.float32) / 255, cv.COLOR_BGR2LAB)


def stats(image, mask=None):
    return np.stack([x.ravel() for x in cv.meanStdDev(image, mask=mask)])


def harmonize(fg, bg, threshold=128, strength=1.0):
    if not 0 <= strength <= 1 or not 1 <= threshold <= 255:
        raise ValueError("Gunakan strength 0–1 dan threshold 1–255.")
    if fg.ndim != 3 or fg.shape[2] != 4:
        raise ValueError("Foreground harus memiliki kanal alpha.")
    mask = cv.inRange(fg[:, :, 3], threshold, 255)
    if not cv.countNonZero(mask):
        raise ValueError("Tidak ada piksel foreground pada ambang ini.")
    source = lab(fg[:, :, :3])
    before = stats(source, mask)
    target = stats(lab(bg))
    # Kanal konstan hanya digeser rata-ratanya.
    ratio = np.divide(target[1], before[1], out=np.ones(3), where=before[1] > 1e-6)
    matched = (source - before[0]) * ratio + target[0]
    adjusted = source + strength * (matched - source)
    out = fg.copy()
    if strength:
        bgr = cv.cvtColor(adjusted.astype(np.float32), cv.COLOR_LAB2BGR)
        out[:, :, :3] = np.rint(255 * bgr.clip(0, 1)).astype(np.uint8)
    # Ukur ulang warna aktual setelah konversi dan pembulatan ke PNG 8-bit.
    after = stats(lab(out[:, :, :3]), mask)
    return out, before, after, target


def panel(images, label):
    tile = np.full((325, 900, 3), (45, 33, 19), np.uint8)
    titles = ["Alpha / sebelum", "Alpha / sesudah", "Poisson / sebelum", "Poisson / sesudah"]
    for i, (img, title) in enumerate(zip(images, titles)):
        x = 6 + 224*i
        cv.putText(tile, title, (x, 22), cv.FONT_HERSHEY_SIMPLEX, .57,
                   (255, 255, 255) if i % 2 == 0 else (170, 239, 130), 1, cv.LINE_AA)
        tile[31:319, x:x+216] = cv.resize(img, (216, 288), interpolation=cv.INTER_AREA)
    cv.rectangle(tile, (6, 31), (129, 54), (45, 33, 19), -1)
    cv.putText(tile, label, (10, 48), cv.FONT_HERSHEY_SIMPLEX, .46, (255, 255, 255), 1, cv.LINE_AA)
    return tile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strength", type=float, default=1.0)
    args = parser.parse_args()
    base = ROOT / "results/composite"
    dest = ROOT / "results/harmonization"
    if args.strength != 1:
        dest = dest / f"strength_{args.strength}"
    panels, rows = [], []
    with (base / "settings.csv").open(encoding="utf8") as file:
        settings = list(csv.DictReader(file))
    for cfg in settings:
        name = cfg["pair"]
        _, f, _, b = name.split("_")
        fg = read(ROOT/f"results/alpha/foreground_{f}.png", cv.IMREAD_UNCHANGED)
        bg = read(ROOT/f"data/raw/background/bg_{b}.jpg", cv.IMREAD_COLOR)
        old = [read(base/f"{name}_{mode}.png", cv.IMREAD_COLOR) for mode in ("alpha", "mixed")]
        bg = cv.resize(bg, old[0].shape[1::-1], interpolation=cv.INTER_AREA)
        params = (float(cfg["x"]), float(cfg["bottom"]), float(cfg["height"]),
                  int(cfg["kernel"]), int(cfg["threshold"]))
        new_fg, before, after, target = harmonize(fg, bg, params[-1], args.strength)
        alpha, mixed = blend(new_fg, bg, *params)
        save(dest/f"{name}_alpha.png", alpha)
        save(dest/f"{name}_mixed.png", mixed)
        panels.append(panel([old[0], alpha, old[1], mixed], f"FG {f} / BG {b}"))
        for j, metric in enumerate(("mean", "std")):
            for k, channel in enumerate(("L*", "a*", "b*")):
                a, z, t = before[j,k], after[j,k], target[j,k]
                rows.append([name, args.strength, metric, channel, a, z, t, abs(a-t), abs(z-t)])
    save(dest/"comparison.jpg", np.vstack(panels))
    with (dest/"lab_stats.csv").open("w", newline="", encoding="utf8") as file:
        writer = csv.writer(file)
        writer.writerow(["pair","strength","metric","channel","fg_before","fg_after",
                         "bg","gap_before","gap_after"])
        writer.writerows(rows)
    print(dest)


if __name__ == "__main__":
    main()
