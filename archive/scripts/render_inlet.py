"""Fan + mount only, fan see-through, simulated air inlet in red, many isometric views. usage: render_inlet.py <design> out.png"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "sim")); os.chdir(os.path.join(HERE, ".."))
import numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.colors import to_rgb
from designs import DESIGNS, load_parts, inlet_quad
name, out = sys.argv[1:3]; ZOOM = len(sys.argv) > 3; D = DESIGNS[name]; P = load_parts(D)
mount = [m for n, m in P["body"] if "Fan_Mount" in n or "Fan_Bracket" in n or "shroud" in n]; fan = P["fan"]; quad, n0, area = inlet_quad(D); ctr = quad.mean(0)
# clip = where fan material and mount material overlap (surface-voxelised at 0.4 mm, bodies filled)
from scipy import ndimage
DX = .4; lo = np.minimum(fan.bounds[0], np.min([m.bounds[0] for m in mount], 0)) - 2; hi = np.maximum(fan.bounds[1], np.max([m.bounds[1] for m in mount], 0)) + 2; shp = np.ceil((hi - lo) / DX).astype(int)
def vox(ms, fill=True):
    g = np.zeros(shp, bool)
    for m in ms:
        p, _ = trimesh.sample.sample_surface(m, int(m.area / (DX * .4) ** 2) + 1000, seed=1); i = np.floor((p - lo) / DX).astype(int); g[tuple(i.T)] = True
    return ndimage.binary_fill_holes(g) if fill else g
F, Mv = vox([fan], P["fan_fill"]), vox(mount); clip = F & Mv; ci = np.argwhere(clip); cpts = lo + (ci + .5) * DX
print("clip volume %.0f mm3 (%.1f%% of the fan), cells %d" % (clip.sum() * DX ** 3, 100 * clip.sum() / F.sum(), clip.sum()))
allv = np.vstack([m.vertices for m in mount + [fan]]); c0 = (allv.min(0) + allv.max(0)) / 2; r = (allv.max(0) - allv.min(0)).max() / 2 * .95
L = np.array([.4, -.5, .8]); L /= np.linalg.norm(L)
def coll(m, col, alpha, shade=True):
    tri = m.vertices[m.faces]; sh = (.45 + .55 * np.abs(m.face_normals @ L)) if shade else np.ones(len(tri))
    fc = np.concatenate([np.array(to_rgb(col))[None] * sh[:, None], np.full((len(tri), 1), alpha)], 1); return Poly3DCollection(tri, facecolors=fc, edgecolor="none")
views = [(30, a) for a in range(0, 360, 45)] + [(-35, a) for a in (-45, 45, 135, 225)]
if ZOOM and len(cpts): c0 = (cpts.min(0) + cpts.max(0)) / 2; r = max(np.ptp(cpts, 0).max() / 2 + 6, 14)
fig = plt.figure(figsize=(20, 15)); fig.suptitle(f"{name}: fan (grey, see-through) and mount (blue, semi-transparent); ORANGE = where the fan clips into the mount; RED = simulated air inlet ({area:.0f} mm2, arrow = flow direction)", fontsize=12)
for k, (el, az) in enumerate(views):
    ax = fig.add_subplot(3, 4, k + 1, projection="3d"); ax.set_axis_off(); ax.set_title(f"elev {el}, azim {az}", fontsize=8)
    ax.add_collection3d(coll(fan, "dimgray", .18))
    for m in mount: ax.add_collection3d(coll(m, "tab:blue", .55))
    if len(cpts): ax.scatter(*cpts[::max(1, len(cpts) // (6000 if ZOOM else 4000))].T, s=(22 if ZOOM else 3), c="orange", marker="s", depthshade=False)
    ax.add_collection3d(Poly3DCollection([quad], facecolors=(1, 0, 0, 1), edgecolor="darkred", linewidth=1))
    ax.quiver(*ctr, *(n0 * 16), color="red", linewidth=2.5, arrow_length_ratio=.3)
    ax.set_xlim(c0[0] - r, c0[0] + r); ax.set_ylim(c0[1] - r, c0[1] + r); ax.set_zlim(c0[2] - r, c0[2] + r); ax.set_box_aspect((1, 1, 1)); ax.view_init(el, az)
plt.tight_layout(); plt.savefig(out, dpi=55)
