"""Editor ground truth manual untuk crop yang dibuat src/evaluation.py."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

import numpy as np
from PIL import Image, ImageTk

ROOT = Path(__file__).resolve().parent
METRICS = ROOT / "results/metrics"
OUTPUT = ROOT / "data/alpha_gt"
MODES = ["Panduan", "Alpha", "Foto asli", "Cek di papan catur"]


def brush(alpha, covered, unknown, point, radius, value, softness, lock):
    """Bagian tengah kuas menetapkan nilai. Tepi membaur dengan goresan lama."""
    x, y = point
    x0, x1 = max(0, int(x)-radius-1), min(200, int(x)+radius+2)
    y0, y1 = max(0, int(y)-radius-1), min(200, int(y)+radius+2)
    if x0 >= x1 or y0 >= y1:
        return
    region = np.s_[y0:y1, x0:x1]
    alpha, covered, unknown = alpha[region], covered[region], unknown[region]
    yy, xx = np.ogrid[y0:y1, x0:x1]
    distance = np.hypot(xx-x, yy-y)
    weight = np.clip((radius + .5 - distance) / max(.5, radius*softness), 0, 1)
    if lock:
        weight[~unknown] = 0
    alpha[:] = np.rint(alpha + (float(value) - alpha) * weight)
    # Pinggiran kuas yang nyaris transparan belum dihitung sebagai anotasi.
    covered[weight >= .5] = True


class Editor:
    def __init__(self, root):
        self.root = root
        root.title("CPMK 4  |  Anotasi alpha manual")
        root.geometry(f"{min(1100, root.winfo_screenwidth()-50)}x{min(800, root.winfo_screenheight()-105)}")
        self.value = tk.IntVar(value=255)
        self.radius = tk.IntVar(value=5)
        self.soft = tk.IntVar(value=35)
        self.lock = tk.BooleanVar(value=True)
        self.mode = tk.StringVar(value=MODES[0])
        self.info = tk.StringVar()
        self.progress = tk.StringVar()
        self.dirty = False
        self.last = None
        self.scale = 1
        self.left = self.top = 0
        bar = ttk.Frame(root, padding=5)
        bar.pack(fill="x")
        for title, action in [("02  Boneka pink", lambda: self.open("02")),
                              ("03  Gajah", lambda: self.open("03")),
                              ("Undo [Z]", self.undo), ("Pas layar [R]", self.fit),
                              ("Draf [D]", self.draft), ("Simpan final [S]", self.finish),
                              ("Manual [N]", self.manual)]:
            ttk.Button(bar, text=title, command=action).pack(side="left", padx=2)
        ttk.Label(root, textvariable=self.info, padding=5).pack(side="bottom", fill="x")
        panel = ttk.Frame(root, padding=9)
        panel.pack(side="right", fill="y")
        ttk.Label(panel, textvariable=self.progress, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        for title, var, low, high in [("Alpha (opasitas objek)", self.value, 0, 255),
                                       ("Radius (piksel asli)", self.radius, 1, 30),
                                       ("Kelembutan tepi (%)", self.soft, 0, 100)]:
            tk.Scale(panel, label=title, variable=var, from_=low, to=high,
                     orient="horizontal", length=230).pack()
        for key, val, label in [("1", 0, "Latar"), ("2", 128, "Setengah"), ("3", 255, "Objek")]:
            ttk.Button(panel, text=f"[{key}]  {label}  {val}",
                       command=lambda v=val: self.value.set(v)).pack(fill="x")
            root.bind(key, lambda e, v=val: self.value.set(v))
        ttk.Checkbutton(panel, text="Hanya area unknown", variable=self.lock).pack(anchor="w", pady=6)
        for label in MODES:
            ttk.Radiobutton(panel, text=label, variable=self.mode, value=label,
                            command=self.render).pack(anchor="w")
        ttk.Label(panel, text="Magenta = belum diperiksa\nShift + kiri: terima nilai draf\nKiri: lukis   •   Kanan: geser\nScroll: zoom   •   V: tampilan").pack(pady=7)
        self.canvas = c = tk.Canvas(root, bg="#182230", highlightthickness=0, cursor="crosshair")
        c.pack(fill="both", expand=True)
        self.open("02")
        root.bind("n", lambda e: self.manual())
        c.bind("<Configure>", lambda e: self.fit())
        c.bind("<Motion>", self.cursor)
        c.bind("<Button-1>", self.start)
        c.bind("<B1-Motion>", self.paint)
        c.bind("<ButtonRelease-1>", lambda e: setattr(self, "last", None))
        c.bind("<Button-3>", lambda e: setattr(self, "anchor", (e.x, e.y)))
        c.bind("<B3-Motion>", self.pan)
        c.bind("<MouseWheel>", self.zoom)
        for key, fn in {"z": self.undo, "r": self.fit, "s": self.finish,
                        "d": self.draft, "v": self.toggle}.items():
            root.bind(key, lambda e, action=fn: action())
        root.protocol("WM_DELETE_WINDOW", self.close)

    def confirm(self):
        if not self.dirty:
            return True
        choice = messagebox.askyesnocancel("Anotasi", "Simpan perubahan sebagai draf?")
        return choice is not None and (not choice or self.draft())

    def close(self):
        if self.confirm():
            self.root.destroy()

    def open(self, key):
        if not self.confirm():
            return
        photo = np.array(Image.open(METRICS/f"crop_{key}.png").convert("RGB"))
        tri = np.array(Image.open(METRICS/f"trimap_crop_{key}.png"))
        if photo.shape != (200, 200, 3) or tri.shape != (200, 200) or not (tri == 128).any():
            raise ValueError("Periksa ukuran crop dan trimap.")
        self.key = key
        self.photo, self.unknown = photo, tri == 128
        self.path = OUTPUT/f"alpha_gt_{key}.png"
        self.temp = OUTPUT/f"draft_{key}.npz"
        suggestion = OUTPUT/"suggestions"/f"suggestion_{key}.png"
        self.tri = tri
        self.alpha, self.covered = tri.copy(), ~self.unknown
        status = "Mulai dari trimap. Tandai area magenta."
        if self.temp.exists() and (not self.path.exists() or self.temp.stat().st_mtime_ns > self.path.stat().st_mtime_ns):
            with np.load(self.temp) as draft:
                self.alpha, self.covered = draft["alpha"], draft["covered"]
            status = "Draf dimuat. Evaluasi hanya membaca PNG final."
        elif self.path.exists():
            self.alpha = np.array(Image.open(self.path).convert("L"))
            self.covered[:] = True
            status = "Anotasi final dimuat."
        elif suggestion.exists():
            with Image.open(suggestion) as src:
                if src.mode != "L" or src.size != (200, 200):
                    raise ValueError("Ukuran atau format draf alpha tidak sesuai.")
                self.alpha[self.unknown] = np.asarray(src)[self.unknown]
            status = "Draf berbasis warna. Tekan V untuk memeriksa alpha, lalu koreksi atau terima per area."
        self.info.set(status)
        self.history = []
        self.last = None
        self.dirty = False
        self.lock.set(True)
        self.mode.set(MODES[0])
        self.fit()

    def manual(self):
        if not self.confirm():
            return
        self.alpha = self.tri.copy()
        self.covered = ~self.unknown
        self.history = []
        self.mode.set(MODES[0])
        self.dirty = True
        self.render()
        self.info.set("Mulai dari trimap. Nilai area magenta berdasarkan foto asli.")

    def fit(self):
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        self.scale = max(.1, min(w, h)/200)
        self.left, self.top = (w-200*self.scale)/2, (h-200*self.scale)/2
        self.render()

    def zoom(self, e):
        s = np.clip(self.scale * (1.25 if e.delta > 0 else .8), 1, 32)
        self.left = e.x-(e.x-self.left)*s/self.scale
        self.top = e.y-(e.y-self.top)*s/self.scale
        self.scale = s
        self.render()
        self.cursor(e)

    def pan(self, e):
        self.left += e.x-self.anchor[0]
        self.top += e.y-self.anchor[1]
        self.anchor = (e.x, e.y)
        self.render()

    def toggle(self):
        self.mode.set(MODES[(MODES.index(self.mode.get())+1) % len(MODES)])
        self.render()

    def render(self):
        mode = self.mode.get()
        remaining = self.unknown & ~self.covered
        self.progress.set(f"FG {self.key}   •   Sisa {remaining.sum()} piksel")
        a = self.alpha[:, :, None]
        if mode == MODES[0]:
            pixels = self.photo*.70 + a*.30
            pixels[remaining] = pixels[remaining]*.66 + np.array([255, 0, 190])*.34
        elif mode == MODES[1]:
            pixels = np.repeat(a, 3, axis=2)
        elif mode == MODES[2]:
            pixels = self.photo
        else:
            checker = 80 + 110*((np.indices((200, 200))//10).sum(axis=0)%2)
            pixels = self.photo*(a/255) + checker[:, :, None]*(1-a/255)
        c = self.canvas
        k = 1/self.scale
        frame = Image.fromarray(pixels.astype("uint8")).transform(
            (c.winfo_width(), c.winfo_height()), Image.Transform.AFFINE,
            (k, 0, -self.left*k, 0, k, -self.top*k), fillcolor="#182230")
        self.display = ImageTk.PhotoImage(frame)
        c.delete("all")
        c.create_image(0, 0, image=self.display, anchor="nw")

    def point(self, e):
        return (int((e.x-self.left)//self.scale), int((e.y-self.top)//self.scale))

    def cursor(self, e):
        x, y = self.point(e)
        c = self.canvas
        c.delete("ring")
        if 0 <= x < 200 and 0 <= y < 200:
            cx, cy = self.left+(x+.5)*self.scale, self.top+(y+.5)*self.scale
            r = self.radius.get()*self.scale
            for color, width in [("black", 3), ("white", 1)]:
                c.create_oval(cx-r, cy-r, cx+r, cy+r, outline=color, width=width, tags="ring")
            self.info.set(f"FG {self.key}   ({x}, {y})   Alpha {self.alpha[y,x]}   Zoom {self.scale:.1f}x   " +
                          ("Belum disimpan" if self.dirty else ""))

    def start(self, e):
        if self.mode.get() == MODES[2]:
            self.info.set("Foto asli hanya untuk dilihat. Tekan V untuk mengganti tampilan.")
            return
        self.history = self.history[-29:] + [(self.alpha.copy(), self.covered.copy())]
        self.review = bool(e.state & 1)
        self.last = self.point(e)
        self.paint(e)

    def paint(self, e):
        if self.last is None:
            return
        end = self.point(e)
        steps = max(1, int(np.ceil(np.linalg.norm(np.subtract(end, self.last))/max(1, self.radius.get()/2))))
        for point in np.linspace(self.last, end, steps+1)[1:]:
            if self.review:
                # Shift hanya menandai area yang sudah diperiksa tanpa mengubah alpha.
                yy, xx = np.ogrid[:200, :200]
                self.covered[(xx-point[0])**2 + (yy-point[1])**2 <= self.radius.get()**2] = True
                continue
            brush(self.alpha, self.covered, self.unknown, point, self.radius.get(),
                  self.value.get(), self.soft.get()/100, self.lock.get())
        self.last, self.dirty = end, True
        self.render()
        self.cursor(e)

    def undo(self):
        if self.history:
            self.alpha, self.covered = self.history.pop()
            self.dirty = True
            self.render()

    def draft(self):
        OUTPUT.mkdir(parents=True, exist_ok=True)
        tmp = self.temp.with_suffix(".tmp.npz")
        np.savez_compressed(tmp, alpha=self.alpha, covered=self.covered)
        tmp.replace(self.temp)
        self.dirty = False
        self.info.set(f"Draf tersimpan di {self.temp.name}")
        return True

    def finish(self):
        if (self.unknown & ~self.covered).any():
            self.mode.set(MODES[0])
            self.render()
            messagebox.showinfo("Belum selesai", "Lengkapi area magenta atau tekan D untuk menyimpan draf.")
            return
        if not messagebox.askyesno("Simpan final", f"Simpan {self.path.name} untuk evaluasi?"):
            return
        OUTPUT.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        Image.fromarray(self.alpha).save(tmp, format="PNG")
        tmp.replace(self.path)
        self.dirty = False
        self.info.set(f"Final tersimpan di {self.path.name}")


if __name__ == "__main__":
    window = tk.Tk()
    Editor(window)
    window.mainloop()
