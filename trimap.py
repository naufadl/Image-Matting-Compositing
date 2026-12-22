"""Editor trimap manual. Jalankan python trimap.py dari folder proyek."""
import re
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageOps, ImageTk

DATA = Path(__file__).resolve().parent / "data"
LABELS = {255: "Objek", 0: "Latar", 128: "Unknown"}
COLORS = {255: "#29eaa1", 0: "#ff647a", 128: "#ffc444"}


def output_path(source):
    match = re.fullmatch(r"fg_(\d+)(?:\.jpe?g|\.png)+", source.name, re.I)
    suffix = match[1] if match else source.stem
    return DATA / "trimap" / f"trimap_{suffix}.png"


def load_mask(path, size):
    if not path.exists():
        return Image.new("L", size, 128)
    with Image.open(path) as mask:
        if mask.mode != "L" or mask.size != size or any(
            count and i not in LABELS for i, count in enumerate(mask.histogram())
        ):
            raise ValueError(f"Format atau ukuran trimap tidak sesuai. Periksa {path}")
        return mask.copy()


def stroke(mask, start, end, radius, label):
    draw = ImageDraw.Draw(mask)
    draw.line([start, end], fill=label, width=2 * radius + 1)
    x, y = end
    draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=label)


def save_mask(mask, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    mask.save(temp, format="PNG")
    temp.replace(path)


class Editor:
    def __init__(self, root):
        self.root = root
        root.title("CPMK 4 | Trimap manual")
        root.geometry(f"{min(1060, root.winfo_screenwidth()-50)}x{min(820, root.winfo_screenheight()-110)}")
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.photo = None
        self.dirty = False
        self.label = tk.IntVar(value=255)
        self.radius = tk.IntVar(value=22)
        self.status = tk.StringVar()
        self.view = 0
        self.last = self.pan = None
        bar = ttk.Frame(root, padding=6)
        bar.pack(fill="x")
        for name, action in [("Buka", self.open), ("Simpan [S]", self.save),
                             ("Undo [Z]", self.undo), ("Tampilan [V]", self.toggle),
                             ("Pas layar [R]", self.fit)]:
            ttk.Button(bar, text=name, command=action).pack(side="left", padx=2)
        ttk.Label(bar, text="  Radius kuas").pack(side="left")
        tk.Scale(bar, from_=1, to=110, variable=self.radius, orient="horizontal",
                 length=160).pack(side="left")
        row = ttk.Frame(root, padding=4)
        row.pack(fill="x")
        for key, value in enumerate(LABELS, 1):
            tk.Radiobutton(row, text=f"{key}  {LABELS[value]} ({value})",
                           variable=self.label, value=value, indicatoron=False,
                           selectcolor=COLORS[value], padx=10).pack(side="left", padx=3)
            root.bind(str(key), lambda e, v=value: self.label.set(v))
        ttk.Label(row, text="   Kiri untuk melukis  |  Roda untuk zoom  |  Kanan untuk geser").pack(side="left")
        ttk.Label(root, textvariable=self.status, padding=6).pack(side="bottom", fill="x")
        self.canvas = c = tk.Canvas(root, bg="#182331", highlightthickness=0, cursor="crosshair")
        c.pack(fill="both", expand=True)
        c.bind("<Configure>", lambda e: self.fit())
        c.bind("<Motion>", self.cursor)
        c.bind("<Button-1>", self.begin)
        c.bind("<B1-Motion>", self.paint)
        c.bind("<ButtonRelease-1>", lambda e: setattr(self, "last", None))
        c.bind("<MouseWheel>", self.zoom)
        c.bind("<Button-3>", lambda e: setattr(self, "pan", (e.x, e.y)))
        c.bind("<B3-Motion>", self.move)
        for key, action in {"s": self.save, "z": self.undo, "v": self.toggle,
                            "r": self.fit, "o": self.open}.items():
            root.bind(key, lambda e, fn=action: fn())
        root.after(100, self.open)

    def confirm(self):
        if not self.dirty:
            return True
        answer = messagebox.askyesnocancel("Perubahan", "Simpan perubahan sebelum melanjutkan?")
        return answer is not None and (not answer or self.save())

    def close(self):
        if self.confirm():
            self.root.destroy()

    def open(self):
        if not self.confirm():
            return
        file = filedialog.askopenfilename(initialdir=str(DATA / "raw" / "foreground"),
                                          title="Pilih foto foreground",
                                          filetypes=[("Foto", "*.jpg *.jpeg *.png")])
        if not file:
            return
        source = Path(file)
        path = output_path(source)
        try:
            with Image.open(source) as src:
                photo = ImageOps.exif_transpose(src).convert("RGB")
            draft = path.parent / "drafts" / path.name
            use_draft = not path.exists() and draft.exists()
            mask = load_mask(draft if use_draft else path, photo.size)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Gagal membuka", str(exc))
            return
        self.photo, self.mask, self.path = photo, mask, path
        self.history = []
        self.dirty, self.view = False, 0
        self.last = None
        self.root.title(f"{source.name}  →  {path.name}  |  Trimap manual")
        if use_draft:
            self.root.title(f"{source.name} | Draf awal — periksa dan koreksi sebelum menyimpan")
        self.fit()

    def fit(self):
        if self.photo is None:
            return
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        self.base = self.scale = min(w/self.photo.width, h/self.photo.height)
        self.x = (w-self.photo.width*self.scale)/2
        self.y = (h-self.photo.height*self.scale)/2
        self.render()

    def render(self):
        c = self.canvas
        size = (c.winfo_width(), c.winfo_height())
        # Pemetaan balik dari piksel layar ke piksel foto asli.
        k = 1/self.scale
        transform = (k, 0, -self.x*k, 0, k, -self.y*k)
        frame = self.photo.transform(size, Image.Transform.AFFINE, transform,
                                     Image.Resampling.BILINEAR, fillcolor="#182331")
        labels = self.mask.transform(size, Image.Transform.AFFINE, transform,
                                     Image.Resampling.NEAREST, fillcolor=127)
        if self.view == 0:
            for value in (0, 255):
                frame.paste(COLORS[value], (0, 0, *size),
                            labels.point(lambda p: 115 if p == value else 0))
        elif self.view == 1:
            frame = labels.convert("RGB")

            # Bedakan area luar foto dari label unknown.
            outside = labels.point(lambda p: 255 if p == 127 else 0)
            frame.paste("#182331", (0, 0, *size), outside)
        self.display = ImageTk.PhotoImage(frame)
        c.delete("all")
        c.create_image(0, 0, image=self.display, anchor="nw")
        mode = ("Overlay • hijau = objek, merah = latar, bening = unknown", "Trimap", "Foto asli (lihat saja)")[self.view]
        self.status.set(f"{mode}   |   {self.scale/self.base:.1f}×   |   {self.path.name}   " +
                        ("• belum disimpan" if self.dirty else ""))

    def cursor(self, e):
        self.canvas.delete("brush")
        r = self.radius.get()
        self.canvas.create_oval(e.x-r, e.y-r, e.x+r, e.y+r, outline=COLORS[self.label.get()],
                                width=2, tags="brush")

    def zoom(self, e):
        if self.photo is None or self.last is not None:
            return
        scale = min(max(self.scale * (1.25 if e.delta > 0 else 0.8), self.base), max(8, self.base))
        self.x = e.x - (e.x-self.x)*scale/self.scale
        self.y = e.y - (e.y-self.y)*scale/self.scale
        self.scale = scale
        self.render()
        self.cursor(e)

    def move(self, e):
        if self.photo is None or self.pan is None or self.last is not None:
            return
        self.x += e.x-self.pan[0]
        self.y += e.y-self.pan[1]
        self.pan = (e.x, e.y)
        self.render()

    def begin(self, e):
        if self.photo is None or self.view == 2:
            return
        self.history = self.history[-7:] + [self.mask.copy()]
        self.last = None
        self.paint(e)

    def paint(self, e):
        if self.photo is None or self.view == 2 or not self.history:
            return
        point = (int((e.x-self.x)/self.scale), int((e.y-self.y)/self.scale))
        stroke(self.mask, self.last or point, point, max(1, round(self.radius.get()/self.scale)),
               self.label.get())
        self.last, self.dirty = point, True
        self.render()
        self.cursor(e)

    def undo(self):
        if self.photo is not None and self.history:
            self.mask = self.history.pop()
            self.dirty = True
            self.render()

    def toggle(self):
        if self.photo is not None:
            self.view = (self.view+1) % 3
            self.render()

    def save(self):
        if self.photo is None:
            return False
        counts = self.mask.histogram()
        missing = [name for v, name in LABELS.items() if not counts[v]]
        if missing and not messagebox.askyesno("Trimap belum lengkap",
                "Label yang belum ada: " + ", ".join(missing) + ". Simpan sebagai draf?"):
            return False
        try:
            save_mask(self.mask, self.path)
        except OSError as exc:
            messagebox.showerror("Gagal menyimpan", str(exc))
            return False
        self.dirty = False
        self.render()
        self.status.set(("Draf tersimpan di " if missing else "Tersimpan di ") + str(self.path))
        return True


if __name__ == "__main__":
    window = tk.Tk()
    Editor(window)
    window.mainloop()
