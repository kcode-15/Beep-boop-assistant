#!/usr/bin/env python3
"""Generate a kiosk stand STL for the Blackview Active 8 Pro tablet.

Tablet: 256.3 x 165.8 x 16.8 mm (landscape), ~976 g.

Prints flat on the base, no supports needed. Adjust TILT_DEG, CLEARANCE_MM
or the plate sizes below and re-run to tweak the fit.

Usage: python3 gen_kiosk_stand.py [output.stl]
"""

import math
import struct
import sys

# --- tablet dimensions (mm) ---
# Portrait orientation: swap these two for landscape
T_W = 165.8   # width
T_H = 256.3   # height
T_T = 16.8    # thickness

# --- stand parameters ---
TILT_DEG = 25.0        # backrest lean back from vertical (~65 deg from desk, Echo Show style)
CLEARANCE = 2.0        # gap around tablet, mm per side
PLATE_W = 215.0        # back plate width
PLATE_T = 8.0          # back plate thickness
PLATE_H = 305.0        # back plate height (along slope)
BASE_W = 235.0
BASE_Y_BACK = -195.0   # base extends this far behind centre
BASE_Y_FRONT = 40.0
BASE_T = 10.0
CHEEK_T = 8.0          # side cheek thickness
CHEEK_H = 160.0        # cheek height along slope
LEDGE_T = 8.0
LIP_T = 6.0
LIP_H = 10.0

OUT = sys.argv[1] if len(sys.argv) > 1 else "tablet-kiosk-stand-active8pro.stl"

th = math.radians(TILT_DEG)
# plate up-direction u and front-face normal n (toward viewer, tilted up)
u = (0.0, -math.sin(th), math.cos(th))
n = (0.0, math.cos(th), math.sin(th))

def add(a, b, k=1.0):
    return (a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2])

def box(center, size, rot_x=0.0):
    """Return 12 triangles (36 verts) for a box, rotation about X axis."""
    hx, hy, hz = (s / 2 for s in size)
    cx, cy, cz = center
    c, s = math.cos(rot_x), math.sin(rot_x)

    def xf(x, y, z):
        yr = y * c - z * s
        zr = y * s + z * c
        return (cx + x, cy + yr, cz + zr)

    v = {}
    for dx in (-1, 1):
        for dy in (-1, 1):
            for dz in (-1, 1):
                v[(dx, dy, dz)] = xf(dx * hx, dy * hy, dz * hz)

    quads = [
        [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1)],  # bottom
        [(-1, -1, 1), (-1, 1, 1), (1, 1, 1), (1, -1, 1)],      # top
        [(-1, -1, -1), (-1, -1, 1), (1, -1, 1), (1, -1, -1)],  # front
        [(-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)],      # back
        [(-1, -1, -1), (-1, 1, -1), (-1, 1, 1), (-1, -1, 1)],  # left
        [(1, -1, -1), (1, -1, 1), (1, 1, 1), (1, 1, -1)],      # right
    ]
    tris = []
    for q in quads:
        t1 = [v[q[0]], v[q[1]], v[q[2]]]
        t2 = [v[q[0]], v[q[2]], v[q[3]]]
        for tri in (t1, t2):
            # ensure normal points away from box centre
            ax, ay, az = (tri[1][i] - tri[0][i] for i in range(3))
            bx, by, bz = (tri[2][i] - tri[0][i] for i in range(3))
            nx, ny, nz = (ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx)
            mx, my, mz = (sum(p[i] for p in tri) / 3 - c for i in range(3))
            if nx * mx + ny * my + nz * mz < 0:
                tri[1], tri[2] = tri[2], tri[1]
            tris.append(tri)
    return tris

parts = []  # list of triangle lists

# --- back plate ---
# B = bottom edge of the plate's FRONT face
B = (0.0, -35.0, BASE_T)
plate_centre = add(add(B, u, PLATE_H / 2), n, -PLATE_T / 2)
parts.append(box(plate_centre, (PLATE_W, PLATE_T, PLATE_H), rot_x=th))

# --- side cheeks (cradle the tablet's side edges) ---
pocket_w = T_W + 2 * CLEARANCE
cheek_x = pocket_w / 2 + CHEEK_T / 2
cheek_s0 = 15.0  # distance along plate where cheeks start
for sx in (-1, 1):
    c = add(add(B, u, cheek_s0 + CHEEK_H / 2), n, -PLATE_T / 2)
    c = (c[0] + sx * cheek_x, c[1], c[2])
    parts.append(box(c, (CHEEK_T, PLATE_T, CHEEK_H), rot_x=th))

# --- bottom ledge the tablet edge rests on ---
S_TOP = PLATE_H - 10.0          # tablet top edge, mm along plate from B
S_BOTTOM = S_TOP - T_H          # tablet bottom edge
p_back = add(B, u, S_BOTTOM)                    # back-bottom edge of tablet
p_front = add(p_back, n, T_T)                   # front-bottom edge of tablet
ledge_top_z = p_back[2] - 0.3                   # snug under the tablet's bottom edge
ledge_c = ((-PLATE_W / 2 + PLATE_W / 2), 0, 0)  # placeholder, computed below
ledge_c = (0.0, -22.5, ledge_top_z - LEDGE_T / 2)
parts.append(box(ledge_c, (PLATE_W, 75.0, LEDGE_T)))  # y: -60 .. +15

# --- small front lip on the ledge ---
lip_c = (0.0, 15.0 - LIP_T / 2, ledge_top_z + LIP_H / 2)
lip_w = PLATE_W - 2 * (cheek_x + CHEEK_T / 2)   # span between cheeks' outer faces... use inner gap + cheeks
lip_w = pocket_w + 2 * CHEEK_T                  # covers cheek-to-cheek
parts.append(box(lip_c, (lip_w, LIP_T, LIP_H)))

# --- base slab ---
base_d = BASE_Y_FRONT - BASE_Y_BACK
base_c = (0.0, (BASE_Y_BACK + BASE_Y_FRONT) / 2, BASE_T / 2)
parts.append(box(base_c, (BASE_W, base_d, BASE_T)))

# --- write binary STL ---
tris = [t for part in parts for t in part]
with open(OUT, "wb") as f:
    f.write(b"\0" * 80)
    f.write(struct.pack("<I", len(tris)))
    for tri in tris:
        p0, p1, p2 = tri
        ux, uy, uz = (p1[i] - p0[i] for i in range(3))
        vx, vy, vz = (p2[i] - p0[i] for i in range(3))
        nx, ny, nz = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
        norm = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        f.write(struct.pack("<12fH", nx / norm, ny / norm, nz / norm,
                            *p0, *p1, *p2, 0))

# report bounds
xs = [p[0] for t in tris for p in t]
ys = [p[1] for t in tris for p in t]
zs = [p[2] for t in tris for p in t]
print(f"wrote {OUT}: {len(tris)} triangles")
print(f"bounds x [{min(xs):.1f},{max(xs):.1f}]  y [{min(ys):.1f},{max(ys):.1f}]  z [{min(zs):.1f},{max(zs):.1f}]")
print(f"tablet bottom edge rests at z={p_back[2]:.1f}, ledge top z={ledge_top_z:.1f}")
