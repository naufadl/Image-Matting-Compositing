"""Pembuatan gambar uji buta dan rekap suara A–D dari votes.csv."""
import argparse
import csv
import random
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RESULTS = Path(__file__).resolve().parents[1] / "results"
OUT = RESULTS / "qualitative" / "forms"
ADMIN = OUT / "admin"
LABELS = "ABCD"
METHODS = ("Alpha", "Alpha + Lab", "MIXED_CLONE", "MIXED_CLONE + Lab")

SEED = 5054241021


def write(path, header, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream))


def font(size, bold=False):
    for name in (("arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else ("arial.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def design(pairs):
    rng = random.Random(SEED)
    methods = rng.sample(METHODS, 4)
    positions = rng.sample(range(4), 4)
    shifts = rng.sample(range(4), 4)
    orders = [[methods[(j+i) % 4] for j in positions] for i in shifts]
    while len(orders) < len(pairs):
        order = rng.sample(METHODS, 4)
        if order != orders[-1] and order not in orders[:4]:
            orders.append(order)
    return [[f"Q{i:02}", pair, *order] for i, (pair, order) in enumerate(zip(pairs, orders), 1)]


def render(pair, order, path):
    board = Image.new("RGB", (1300, 1820), "#182536")
    draw = ImageDraw.Draw(board)
    for i, method in enumerate(order):
        folder = "harmonization" if "+ Lab" in method else "composite"
        mode = "alpha" if method.startswith("Alpha") else "mixed"
        x, y = 14 + 646*(i%2), 906*(i//2)
        draw.text((x+313, y+37), LABELS[i], anchor="mm", font=font(56, True), fill="white")
        with Image.open(RESULTS/folder/f"{pair}_{mode}.png") as img:
            board.paste(img.resize((624,832),Image.Resampling.LANCZOS), (x,y+68))
    board.save(path, quality=95, subsampling=0)


def import_answers(path, questions):
    """Impor respons tanpa menyimpan inisial atau email."""
    with path.open(encoding="utf-8-sig",newline="") as stream:
        header = stream.readline()
        stream.seek(0)
        reader = csv.DictReader(stream, delimiter=max(",;\t", key=header.count))
        columns = []
        for question in questions:
            matches = [k for k in reader.fieldnames if k.strip().startswith(question)]
            if len(matches) != 1:
                raise ValueError(f"Kolom {question} tidak ditemukan atau ganda")
            columns.append(matches[0])
        return [[f"R{i:03}", *[(row[k] or "").strip().upper() for k in columns]]
                for i, row in enumerate(reader, 1)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forms", type=Path, help="Ekspor lengkap respons Google Forms")
    args = parser.parse_args()
    ADMIN.mkdir(parents=True, exist_ok=True)
    pairs = [r[0] for r in read(RESULTS/"composite/settings.csv")[1:]]
    rows = design(pairs)
    questions = [r[0] for r in rows]
    key = ADMIN/"key.csv"
    previous = read(key)[1:] if key.exists() else []
    votes = ADMIN/"votes.csv"
    if previous and previous != rows and (previous != rows[:len(previous)] or
                                          (votes.exists() and read(votes)[1:])):
        raise ValueError("Kunci berbeda dari survei yang sudah disiapkan.")
    write(key, ["skenario","pasangan",*LABELS],rows)
    old = read(votes)[1:] if votes.exists() else []
    answers = import_answers(args.forms,questions) if args.forms else old
    if args.forms and answers[:len(old)] != old:
        raise ValueError("Gunakan ekspor lengkap sesuai urutan awal agar respons lama tidak hilang.")
    counts = Counter()
    for row in answers:
        if len(row)!=len(rows)+1 or any(v not in list(LABELS) for v in row[1:]):
            raise ValueError(f"Jawaban belum lengkap atau tidak valid pada {row[0]}")
        for (q,_,*order),v in zip(rows,row[1:]):
            counts[q,order[LABELS.index(v)]] += 1
    if args.forms or not old:
        write(votes,["responden",*questions],answers)
    table = []
    for q,pair,*order in rows:
        path = OUT/f"{q}.jpg"
        if not path.exists():
            render(pair,order,path)
        table.append([q,pair,*[counts[q,m] for m in METHODS],len(answers)])
    totals = [sum(row[i] for row in table) for i in range(2,7)]
    write(ADMIN/"summary.csv",["skenario","pasangan",*METHODS,"suara"],table+[["Total","",*totals]])
    print(f"{len(answers)} respons, {totals[-1]} suara")


if __name__ == "__main__":
    main()
