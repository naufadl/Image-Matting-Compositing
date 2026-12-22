"""Reproduksi semua tahap dari foto, anotasi, dan suara yang tersedia."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    env = dict(os.environ, PYTHONHASHSEED="0", OPENBLAS_NUM_THREADS="1")
    for stage in ("matting", "blending", "harmonization", "evaluation", "ablation", "figures", "qualitative"):
        print(f"\n== {stage} ==", flush=True)
        subprocess.run([sys.executable, "-u", str(ROOT/"src"/f"{stage}.py")],
                       env=env, cwd=ROOT, check=True)
    print("Selesai. Periksa status anotasi di results/metrics/alpha.csv dan rekap suara.")


if __name__ == "__main__":
    main()
