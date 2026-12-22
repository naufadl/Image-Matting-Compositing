"""Live demo matting, alpha blending, MIXED_CLONE dan harmonisasi Lab."""
import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import cv2 as cv
import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/"src"))
from matting import extract, preview
from blending import blend, save
from harmonization import harmonize


def prepare(path, radius):
    with Image.open(path) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode == "RGBA" and img.getchannel("A").getextrema()[0] < 255:
            img = img.getchannel("A")
        m = np.array(img.convert("L"))
    levels = set(np.unique(m))
    if levels in ({0, 128, 255}, {0, 127, 255}):
        m[m == 127] = 128
        return m
    if levels not in ({0, 255}, {0, 1}):
        raise ValueError("Gunakan mask biner atau trimap 0/128/255 dengan objek putih.")
    binary = np.uint8(m > 0) * 255
    for r in range(radius, 0, -1):
        kernel = cv.getStructuringElement(cv.MORPH_ELLIPSE, (2*r+1, 2*r+1))
        inner, outer = cv.erode(binary, kernel), cv.dilate(binary, kernel)
        if inner.any() and not outer.all():
            print(f"Mask biner menjadi trimap dengan radius {r} piksel.")
            return np.where(inner, 255, np.where(outer, 128, 0)).astype("uint8")
    raise ValueError("Area objek atau latar terlalu tipis. Gunakan trimap manual.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--image", type=Path, default=ROOT/"data/raw/foreground/fg_02.jpg")
    p.add_argument("--mask", "--trimap", type=Path, default=ROOT/"data/trimap/trimap_02.png")
    p.add_argument("--bg", type=Path, default=ROOT/"data/raw/background/bg_02.jpg")
    p.add_argument("--kernel", type=int, default=3)
    p.add_argument("--strength", type=float, default=1)
    p.add_argument("--radius", type=int, default=12)
    p.add_argument("--threshold", type=int, default=128)
    p.add_argument("--x", type=float, default=.405)
    p.add_argument("--bottom", type=float, default=.963)
    p.add_argument("--height", type=float, default=.423)
    p.add_argument("--max-side", type=int, default=960)
    p.add_argument("--output", type=Path, default=ROOT/"results/demo")
    p.add_argument("--show", action="store_true", help="Buka jendela interaktif")
    a = p.parse_args()
    if not 1 <= a.radius <= 100 or not 128 <= a.max_side <= 2048:
        p.error("Radius 1–100 dan max-side 128–2048.")
    if not 0 <= a.x <= 1 or not 0 < a.bottom <= 1.2 or not 0 < a.height <= 1:
        p.error("Periksa x, bottom dan height.")
    if a.kernel not in range(1, 102, 2):
        p.error("Kernel harus ganjil, 1–101.")
    a.output.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"trimap.png"
        Image.fromarray(prepare(a.mask, a.radius)).save(path)
        images = extract(a.image, path, a.max_side, 1e-7)
    for label, im in zip(("input", "trimap", "matte", "foreground"), images):
        im.save(a.output/f"{label}.png")
    preview(images, "Demo", False).save(a.output/"matting.jpg")
    fg = cv.cvtColor(np.asarray(images[3]), cv.COLOR_RGBA2BGRA)
    with Image.open(a.bg) as source:
        background = ImageOps.exif_transpose(source).convert("RGB")
        background.thumbnail((a.max_side, a.max_side), Image.Resampling.LANCZOS)
    bg = cv.cvtColor(np.asarray(background), cv.COLOR_RGB2BGR)
    while True:
        corrected = harmonize(fg, bg, a.threshold, a.strength)[0]
        params = (bg, a.x, a.bottom, a.height, a.kernel, a.threshold)
        results = (*blend(fg, *params), *blend(corrected, *params))
        tiles = []
        for name, img in zip(("Alpha", "Mixed", "Alpha_Lab", "Mixed_Lab"), results):
            save(a.output/f"{name}.png", img)
            tile = np.full((425, 300, 3), (47, 34, 20), np.uint8)
            cv.putText(tile, name, (10, 23), 0, .62, (255,255,255), 1, cv.LINE_AA)
            factor = min(292/img.shape[1], 390/img.shape[0])
            small = cv.resize(img, None, fx=factor, fy=factor, interpolation=cv.INTER_AREA)
            h, w = small.shape[:2]
            tile[31:31+h, (300-w)//2:(300-w)//2+w] = small
            tiles.append(tile)
        board = np.vstack([np.hstack(tiles), np.full((46,1200,3), 36, np.uint8)])
        caption = (f"Kernel {a.kernel}x{a.kernel}   Lab {a.strength:.2f}    |    1/2/3/4: kernel 3/7/15/31"
                   "    +/-: Lab    M: matting    Q: keluar")
        cv.putText(board, caption, (12,455), 0, .59, (255,255,255), 1, cv.LINE_AA)
        save(a.output/"comparison.jpg", board)
        print(caption, flush=True)
        if not a.show:
            break
        title = "Demo CPMK 4"
        cv.namedWindow(title, cv.WINDOW_NORMAL)
        cv.resizeWindow(title, 1100, 432)
        cv.imshow(title, board)
        while True:
            key = cv.waitKey(60) & 255
            if key in (27, ord("q")) or cv.getWindowProperty(title, cv.WND_PROP_VISIBLE) < 1:
                cv.destroyAllWindows()
                return
            if key == ord("m"):
                cv.imshow("Matting", cv.imread(str(a.output/"matting.jpg")))
            if key in b"1234":
                a.kernel = (3,7,15,31)[key-49]
                break
            if key in b"+=-":
                a.strength = min(1, max(0, a.strength + (-.25 if key == 45 else .25)))
                break


if __name__ == "__main__":
    main()
