from apdl_pipeline.paths import RUN_ROOT, OUT_ROOT, mirror
import subprocess
import sys
from pathlib import Path

from apdl_pipeline.runner import run_raw

def run_stage_e3():
    workdir = (RUN_ROOT / "stage_e3")
    workdir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("STAGE E3: EXPORT NODAL VON MISES & GENERATE CONTOUR PLOTS")
    print("=" * 70)

    # 1. Export Baseline
    apdl_export_base = """/BATCH
RESUME,baseline,db
/POST1
FILE,baseline,rst
SET,LAST
ALLSEL
/HEADER,OFF,OFF,OFF,OFF,OFF,OFF
/PAGE,10000000,,10000000
/OUTPUT,base_coords,txt
NLIST,,,,COORD
/OUTPUT
/OUTPUT,base_seqv,txt
PRNSOL,S,PRIN
/OUTPUT
FINISH
/EXIT,ALL
"""
    base_apdl_path = workdir / "export_base.inp"
    with open(base_apdl_path, "wb") as f:
        f.write(apdl_export_base.replace("\n", "\r\n").encode("ascii"))

    print("Exporting Baseline nodal solution from ANSYS...")
    # (ported) native Windows call; requires RUN_ROOT/baseline.db from Stage B (legacy/results/baseline.inp)
    run_raw(base_apdl_path, workdir / "export_base.out", "export_base", RUN_ROOT)

    # 2. Export Cutout D=30
    apdl_export_d30 = """/BATCH
RESUME,cutout_d30,db
/POST1
FILE,cutout_d30,rst
SET,LAST
ALLSEL
/HEADER,OFF,OFF,OFF,OFF,OFF,OFF
/PAGE,10000000,,10000000
/OUTPUT,d30_coords,txt
NLIST,,,,COORD
/OUTPUT
/OUTPUT,d30_seqv,txt
PRNSOL,S,PRIN
/OUTPUT
FINISH
/EXIT,ALL
"""
    d30_apdl_path = workdir / "export_d30.inp"
    with open(d30_apdl_path, "wb") as f:
        f.write(apdl_export_d30.replace("\n", "\r\n").encode("ascii"))

    print("Exporting Cutout D=30 nodal solution from ANSYS...")
    run_raw(d30_apdl_path, workdir / "export_d30.out", "export_d30", RUN_ROOT / "stage_e1" / "cutout_d30")

    # 3. Parse and merge into (x, y, value) text files
    def parse_ansys_tables(coord_file: Path, seqv_file: Path, out_txt: Path):
        coords = {}
        with open(coord_file, "r") as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 4:
                    try:
                        nid = int(parts[0])
                        x = float(parts[1])
                        y = float(parts[2])
                        coords[nid] = (x, y)
                    except ValueError:
                        pass

        stresses = {}
        with open(seqv_file, "r") as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 6:
                    try:
                        nid = int(parts[0])
                        # Column 6 is SEQV
                        seqv = float(parts[5])
                        stresses[nid] = seqv
                    except ValueError:
                        pass

        with open(out_txt, "w") as f:
            f.write("# X (mm)    Y (mm)    von_Mises_Stress (MPa)\n")
            for nid, (x, y) in coords.items():
                if nid in stresses:
                    f.write(f"{x:10.4f}  {y:10.4f}  {stresses[nid]:12.4f}\n")
        print(f"Merged {len(coords)} nodes into {out_txt}")

    base_txt = workdir / "baseline_nodal_stress.txt"
    d30_txt = workdir / "d30_nodal_stress.txt"

    parse_ansys_tables((RUN_ROOT / "base_coords.txt"), (RUN_ROOT / "base_seqv.txt"), base_txt)
    parse_ansys_tables((RUN_ROOT / "stage_e1/cutout_d30/d30_coords.txt"),
                       (RUN_ROOT / "stage_e1/cutout_d30/d30_seqv.txt"), d30_txt)

    # Mirror text files to project root
    mirror(str(base_txt), OUT_ROOT / "baseline_nodal_stress.txt")
    mirror(str(d30_txt), OUT_ROOT / "d30_nodal_stress.txt")

    # 4. Generate Contour Comparison Plot using matplotlib in Windows Python
    plot_script = """
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.tri as tri

def load_data(filepath):
    xs, ys, stresses = [], [], []
    with open(filepath, 'r') as f:
        for line in f:
            if line.startswith('#') or not line.strip():
                continue
            parts = line.strip().split()
            xs.append(float(parts[0]))
            ys.append(float(parts[1]))
            stresses.append(float(parts[2]))
    return np.array(xs), np.array(ys), np.array(stresses)

x_base, y_base, s_base = load_data('baseline_nodal_stress.txt')
x_d30, y_d30, s_d30 = load_data('d30_nodal_stress.txt')

# Common color scale
# Cap display upper limit at 100 MPa to highlight web and cutout stress distribution
# (Support corners are singular with 250+ MPa)
vmin = 0.0
vmax = 90.0
levels = np.linspace(vmin, vmax, 20)

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 7), sharex=True)
fig.suptitle('Von Mises Stress Contour Comparison (Same Color Scale: 0 - 90 MPa)', fontsize=14, fontweight='bold')

# Triangulation for baseline
tri_base = tri.Triangulation(x_base, y_base)
cntr1 = ax1.tricontourf(tri_base, np.clip(s_base, vmin, vmax), levels=levels, cmap='turbo', extend='max')
ax1.set_title('Baseline Solid Web (200 x 70 mm, Line Load = 40 N/mm)', fontweight='semibold')
ax1.set_ylabel('Y (mm)', fontweight='semibold')
ax1.set_aspect('equal')
ax1.grid(True, linestyle=':', alpha=0.4)

# Triangulation for D=30 (masking cutout circle)
tri_d30 = tri.Triangulation(x_d30, y_d30)
# Mask triangles whose centroid falls inside the cutout circle (center 100, 35; radius 15)
xc = tri_d30.x[tri_d30.triangles].mean(axis=1)
yc = tri_d30.y[tri_d30.triangles].mean(axis=1)
dist_sq = (xc - 100.0)**2 + (yc - 35.0)**2
tri_d30.set_mask(dist_sq < (15.0**2))

cntr2 = ax2.tricontourf(tri_d30, np.clip(s_d30, vmin, vmax), levels=levels, cmap='turbo', extend='max')
ax2.set_title('Cutout D=30 mm Web (Centered at X=100 mm, Mid-height Y=35 mm)', fontweight='semibold')
ax2.set_xlabel('X (mm)', fontweight='semibold')
ax2.set_ylabel('Y (mm)', fontweight='semibold')
ax2.set_aspect('equal')
ax2.grid(True, linestyle=':', alpha=0.4)

cbar = fig.colorbar(cntr2, ax=[ax1, ax2], orientation='vertical', fraction=0.03, pad=0.03)
cbar.set_label('von Mises Stress (MPa)', fontweight='semibold')

plt.tight_layout()
png_out = 'contour_comparison.png'
plt.savefig(png_out, dpi=200)
print('Contour figure saved to ' + png_out)
"""
    gen_plot_file = workdir / "generate_contour.py"
    with open(gen_plot_file, "w") as f:
        f.write(plot_script)

    print("Generating contour comparison plot via Windows Python...")
    subprocess.run([sys.executable, "generate_contour.py"],
                   cwd=str(workdir), stdin=subprocess.DEVNULL, check=True)

    # Mirror to project root
    mirror(str(workdir / "contour_comparison.png"), OUT_ROOT / "contour_comparison.png")
    print("Contour plot mirrored to <repo>/outputs/contour_comparison.png")

if __name__ == "__main__":
    run_stage_e3()
