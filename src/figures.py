"""Kolase data dan detail dengan koordinat identik untuk setiap metode."""
import csv
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT/"results"
OUT = RESULTS/"comparison"
RAW = ROOT/"data/raw"
INK = "#173047"


def font(size):
    for name in ("arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def dataset():
    paths = sorted(p for p in RAW.glob("*/*.jpg") if p.parent.name != "nrp")
    sheet = Image.new("RGB", (1750, 620), "white")
    draw = ImageDraw.Draw(sheet)
    for i, path in enumerate(paths):
        x, y = 350*(i % 5), 310*(i // 5)
        draw.text((x+12, y+8), path.stem.upper(), font=font(24), fill=INK)
        for j, p in enumerate([path, RAW/"nrp"/(path.stem+"_NRP.jpg")]):
            with Image.open(p) as original:
                thumb = ImageOps.exif_transpose(original)
                thumb.thumbnail((170, 230))
                sheet.paste(thumb, (x+4+172*j, y+44))
                draw.text((x+4+172*j, y+282), ["Foto", "Pendamping"][j], font=font(18), fill=INK)
    sheet.save(OUT/"dataset.jpg", quality=94)


def detail(pair, x, y):
    sheet = Image.new("RGB", (1280, 742), "white")
    draw = ImageDraw.Draw(sheet)
    configs = [("composite","alpha","Alpha"), ("harmonization","alpha","Alpha + Lab"),
               ("composite","mixed","MIXED_CLONE"), ("harmonization","mixed","MIXED_CLONE + Lab")]
    for j, (folder, mode, label) in enumerate(configs):
        left = 320*j+10
        img = Image.open(RESULTS/folder/f"{pair}_{mode}.png")
        draw.text((left, 7), label, fill=INK, font=font(22))
        sheet.paste(img.resize((300,400), Image.Resampling.LANCZOS), (left,34))
        draw.rectangle((left+x*300/960,34+y*300/960,left+(x+180)*300/960,
                        34+(y+180)*300/960), outline="#ffb400", width=3)
        sheet.paste(img.crop((x,y,x+180,y+180)).resize((300,300)),(left,440))
    sheet.save(OUT/f"{pair}.jpg", quality=96)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    dataset()
    with (RESULTS/"composite/settings.csv").open() as f:
        for row in csv.DictReader(f):
            x, y = {"01":(250,760), "02":(230,704), "03":(707,495),
                    "04":(128,971), "05":(392,648)}[row["pair"][-2:]]
            detail(row["pair"], x, y)
