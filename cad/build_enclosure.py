"""Electronics box for the camera pan-tilt: LOLIN S2 Mini + MB102 breadboard power module.

    Usage: python -I build_enclosure.py            (writes STLs + preview sheet next to this file)
    Needs: manifold3d numpy matplotlib

Layout (looking at the FRONT wall, all plugs on the front):
    [ MB102: USB-A  LED  switch  DC jack ] [screw] [ S2 Mini USB-C ]
    servo leads leave through a notch in the BACK wall (open at the top, Dupont plugs pass through).

Neither board has mounting holes, so each sits on 3 small posts (clear of the pins underneath),
is boxed in by thin fences outside its outline, and is held down by a peg on the lid.
The lid has a lip that drops inside the walls and 3 M3 screws (self-tapping into 2.5 mm pilots).
The MB102 push switch is worked through the lid by a small printed plunger.

Print: base open side up, lid outer face down, plunger flange down. No supports anywhere.

MB102 sizes below are typical values read off a photo: MEASURE YOURS and fix the numbers
marked (measure) before printing. u = mm along the plug edge from the USB end,
v = mm in from the plug edge.
"""
from pathlib import Path
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType, set_circular_segments
set_circular_segments(64)
HERE = Path(__file__).parent

# ---------------- box
WALL, FLOOR = 2.2, 2.0
H = 28.0                    # floor top -> wall top (inside height)
LID_T, LIP_D, LIP_T, LIP_CLR = 2.0, 3.0, 1.6, 0.25
BOSS_R, PILOT_R, SCREW_R = 3.5, 1.25, 1.7
POST = 10.0                 # board underside above the floor (pins underneath are ~6-9 mm)
FENCE_T, FENCE_UP = 1.2, 2.0

# ---------------- MB102 (measure)
MB_L, MB_D, MB_T = 53.0, 35.0, 1.6      # length along plug edge, depth, PCB thickness
MB_X0, MB_Y0 = 0.8, 1.5                 # gap to left wall / front wall (USB-A shell sticks out a bit)
USBA_U, USBA_ZC, USBA_W, USBA_H = 11.0, 3.5, 16.0, 9.0      # opening sized for the plug's overmold
LED_U, LED_V = 22.0, 4.0
SW_U, SW_V, SW_TOP = 31.0, 6.0, 13.0                         # push switch: centre, top of white cap above PCB
DC_U, DC_ZC, DC_W, DC_H = 43.0, 6.5, 11.0, 11.0              # barrel jack: centre, pin height above PCB
MB_PEG_U = 27.0                                              # rear support/peg (clear of the 2x4 header)

# ---------------- LOLIN S2 Mini (USB-C end against the front wall)
S2_W, S2_L, S2_T = 25.4, 34.3, 1.2
S2_Y0 = 0.8
USBC_ZC, USBC_W, USBC_H = 1.6, 13.0, 8.0

# ---------------- servo lead notch (back wall), vents
NOTCH_W, NOTCH_D = 16.0, 10.0

# derived layout
MB_TOP = POST + MB_T
S2_TOP = POST + S2_T
BOSS_F_X = MB_X0 + MB_L + 0.6 + BOSS_R           # screw between the two boards
S2_X0 = BOSS_F_X + BOSS_R + 0.6
X = S2_X0 + S2_W + 0.8                           # inside width
Y = max(MB_Y0 + MB_D, S2_Y0 + S2_L) + 8.5        # inside depth (room behind boards for wiring)
BOSSES = [(BOSS_F_X, BOSS_R), (BOSS_R, Y - BOSS_R), (X - BOSS_R, Y - BOSS_R)]
NOTCH_X = (S2_X0 + MB_X0 + MB_L) / 2


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def rrect(w, h, r):
    r = min(r, w / 2 - 0.01, h / 2 - 0.01)
    return CrossSection.square([w - 2 * r, h - 2 * r], True).offset(r, JoinType.Round)


def front_hole(xc, zc, w, h, r=1.5):
    """Rounded-rect hole through the front wall (y = -WALL..0)."""
    m = Manifold.extrude(rrect(w, h, r), WALL + 2).rotate((90, 0, 0))   # x,y -> x,z ; extrudes to -y
    return m.translate((xc, 1.0, zc))


def cyl(x, y, r, z0, z1):
    return Manifold.cylinder(z1 - z0, r, r).translate((x, y, z0))


# ======================= BASE
base = box(-WALL, X + WALL, -WALL, Y + WALL, -FLOOR, H) - box(0, X, 0, Y, 0, H + 1)
# mounting ears (left and right, on the floor)
for sx in (-1, 1):
    ex = -WALL - 7 if sx < 0 else X + WALL + 7
    ear = box(min(ex, ex - 7 * sx) , max(ex, ex - 7 * sx), Y / 2 - 8, Y / 2 + 8, -FLOOR, -FLOOR + 3)
    ear = ear + cyl(ex, Y / 2, 8, -FLOOR, -FLOOR + 3)
    base = base + ear - cyl(ex, Y / 2, 1.8, -FLOOR - 1, 5)
# screw bosses
for bx, by in BOSSES:
    base = base + cyl(bx, by, BOSS_R, 0, H) - cyl(bx, by, PILOT_R, 2, H + 1)

# MB102 supports: front-left + front-right corner posts, rear-middle post; fences outside the outline
mb = lambda u0, u1, v0, v1, z0, z1: box(MB_X0 + u0, MB_X0 + u1, MB_Y0 + v0, MB_Y0 + v1, z0, z1)
base = base + mb(0, 4, 0, 4, 0, POST) + mb(MB_L - 4, MB_L, 0, 4, 0, POST)
base = base + mb(MB_PEG_U - 3, MB_PEG_U + 3, MB_D - 4, MB_D, 0, POST)
base = base + mb(MB_PEG_U - 3, MB_PEG_U + 3, MB_D + 0.3, MB_D + 0.3 + FENCE_T, 0, MB_TOP + FENCE_UP)   # back stop
base = base + mb(MB_L + 0.3, MB_L + 0.3 + FENCE_T, 12, 24, 0, MB_TOP + FENCE_UP)                        # right end
base = base + mb(-MB_X0, 0 - 0.3, 12, 24, 0, MB_TOP + FENCE_UP)                                           # left end (to wall)

# S2 Mini supports: centre posts at both ends; fences on both long sides + back
s2c = S2_X0 + S2_W / 2
base = base + box(s2c - 3, s2c + 3, S2_Y0, S2_Y0 + 3, 0, POST)
base = base + box(s2c - 3, s2c + 3, S2_Y0 + S2_L - 3, S2_Y0 + S2_L, 0, POST)
base = base + box(s2c - 3, s2c + 3, S2_Y0 + S2_L + 0.3, S2_Y0 + S2_L + 0.3 + FENCE_T, 0, S2_TOP + FENCE_UP)
ym = S2_Y0 + S2_L / 2
base = base + box(S2_X0 - 0.3 - FENCE_T, S2_X0 - 0.3, ym - 6, ym + 6, 0, S2_TOP + FENCE_UP)
base = base + box(S2_X0 + S2_W + 0.3, X, ym - 6, ym + 6, 0, S2_TOP + FENCE_UP)

# front openings
base = base - front_hole(MB_X0 + USBA_U, MB_TOP + USBA_ZC, USBA_W, USBA_H)
base = base - front_hole(MB_X0 + DC_U, MB_TOP + DC_ZC, DC_W, DC_H, 4.0)
base = base - front_hole(s2c, S2_TOP + USBC_ZC, USBC_W, USBC_H, 3.0)
# servo lead notch in the back wall (open at the top)
base = base - box(NOTCH_X - NOTCH_W / 2, NOTCH_X + NOTCH_W / 2, Y - 1, Y + WALL + 1, H - NOTCH_D, H + 1)
# side vents: vertical slots in the left and right walls
for i in range(5):
    yv = Y / 2 - 12 + i * 6
    base = base - box(-WALL - 1, 1, yv - 1, yv + 1, 4, 18)
    base = base - box(X - 1, X + WALL + 1, yv - 1, yv + 1, 4, 18)

# ======================= LID (built in place: plate on top of the walls, lip hanging inside)
lid = box(-WALL, X + WALL, -WALL, Y + WALL, H, H + LID_T)
lip = box(LIP_CLR, X - LIP_CLR, LIP_CLR, Y - LIP_CLR, H - LIP_D, H) \
    - box(LIP_CLR + LIP_T, X - LIP_CLR - LIP_T, LIP_CLR + LIP_T, Y - LIP_CLR - LIP_T, H - LIP_D - 1, H + 1)
for bx, by in BOSSES:
    lip = lip - cyl(bx, by, BOSS_R + 0.5, H - LIP_D - 1, H + 1)
lip = lip - box(NOTCH_X - NOTCH_W / 2 - 0.5, NOTCH_X + NOTCH_W / 2 + 0.5, Y - 5, Y + 1, H - LIP_D - 1, H + 1)
lid = lid + lip
# hold-down pegs (stop 0.3 mm above each board)
pegs = [(MB_X0 + MB_PEG_U, MB_Y0 + MB_D - 2, MB_TOP + 0.3), (s2c, S2_Y0 + S2_L - 1.5, S2_TOP + 0.3)]
for px, py, pz in pegs:
    lid = lid + cyl(px, py, 2.0, pz, H)
for bx, by in BOSSES:
    lid = lid - cyl(bx, by, SCREW_R, H - 1, H + LID_T + 1)
SW_X, SW_Y = MB_X0 + SW_U, MB_Y0 + SW_V
PLUNGER_R = 3.0
lid = lid - cyl(SW_X, SW_Y, PLUNGER_R + 0.4, H - 1, H + LID_T + 1)
lid = lid - cyl(MB_X0 + LED_U, MB_Y0 + LED_V, 1.75, H - 1, H + LID_T + 1)
# lid vents: slots over the back half, skipping the pegs and the screw at the back corners
x = 9.0
while x < X - 9:
    if all(abs(x - px) > 4.5 for px, _, _ in pegs) and abs(x - NOTCH_X) > 0:
        lid = lid - box(x - 1, x + 1, 17, Y - 9, H - 1, H + LID_T + 1)
    x += 5.0

# ======================= switch plunger (sits in the lid hole, flange under the lid stops it falling out)
SW_Z = MB_TOP + SW_TOP
FL_R, FL_T = PLUNGER_R + 1.8, 1.2
stem_top = H + LID_T + 1.5
plunger = cyl(0, 0, FL_R, 0, FL_T) + cyl(0, 0, PLUNGER_R, 0, stem_top - SW_Z)


# ======================= output
def stl(m, path):
    mesh = m.to_mesh(); v = np.array(mesh.vert_properties)[:, :3]; f = np.array(mesh.tri_verts)
    with open(path, 'w') as fh:
        fh.write('solid s\n')
        for a, b, c in f:
            n = np.cross(v[b] - v[a], v[c] - v[a]); n = n / (np.linalg.norm(n) or 1)
            fh.write(f'facet normal {n[0]:.5f} {n[1]:.5f} {n[2]:.5f}\nouter loop\n')
            for i in (a, b, c): fh.write(f'vertex {v[i][0]:.4f} {v[i][1]:.4f} {v[i][2]:.4f}\n')
            fh.write('endloop\nendfacet\n')
        fh.write('endsolid s\n')
    bb = m.bounding_box()
    print(Path(path).name, 'genus', m.genus(), 'vol %.1f mm3' % m.volume(), 'bbox', [round(t, 1) for t in bb])


def on_bed(m):
    bb = m.bounding_box(); return m.translate((0, 0, -bb[2]))


base_p = on_bed(base)
lid_p = on_bed(lid.mirror((0, 0, 1)))       # outer face down
plunger_p = plunger
stl(base_p, str(HERE / 'pan-tilt box - base.stl'))
stl(lid_p, str(HERE / 'pan-tilt box - lid.stl'))
stl(plunger_p, str(HERE / 'pan-tilt box - switch plunger.stl'))
print('outside size %.1f x %.1f x %.1f mm' % (X + 2 * WALL, Y + 2 * WALL, FLOOR + H + LID_T))

# ---------------- ghost boards for the preview
mbg = [box(MB_X0, MB_X0 + MB_L, MB_Y0, MB_Y0 + MB_D, POST, MB_TOP),
       box(MB_X0 + USBA_U - 7, MB_X0 + USBA_U + 7, MB_Y0 - 1, MB_Y0 + 14, MB_TOP, MB_TOP + 7),
       box(MB_X0 + DC_U - 4.5, MB_X0 + DC_U + 4.5, MB_Y0, MB_Y0 + 14, MB_TOP, MB_TOP + 11),
       box(SW_X - 4, SW_X + 4, SW_Y - 4, SW_Y + 4, MB_TOP, MB_TOP + 7) + box(SW_X - 1.6, SW_X + 1.6, SW_Y - 1.6, SW_Y + 1.6, MB_TOP, SW_Z),
       cyl(MB_X0 + LED_U, MB_Y0 + LED_V, 1.5, MB_TOP, MB_TOP + 8),
       box(MB_X0 + 33, MB_X0 + 43, MB_Y0 + 16, MB_Y0 + 21, MB_TOP, MB_TOP + 8.5)]
s2g = [box(S2_X0, S2_X0 + S2_W, S2_Y0, S2_Y0 + S2_L, POST, S2_TOP),
       box(s2c - 4.5, s2c + 4.5, S2_Y0 - 0.5, S2_Y0 + 7, S2_TOP, S2_TOP + 3.2),
       box(s2c - 9, s2c + 9, S2_Y0 + 14, S2_Y0 + 32, S2_TOP, S2_TOP + 3)]

import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

BROWN, DARK, GREEN, BLUE = (0.48, 0.29, 0.17), (0.2, 0.2, 0.22), (0.15, 0.5, 0.3), (0.2, 0.35, 0.7)


def tris(m):
    mesh = m.to_mesh(); v = np.array(mesh.vert_properties)[:, :3]; return v[np.array(mesh.tri_verts)]


def draw(ax, parts, el, az, title, lim=None, center=None):
    e, a = np.radians(el), np.radians(az)
    view = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    light = view + np.array([0.3, -0.3, 0.6]); light /= np.linalg.norm(light)
    allt, cols = [], []
    for m, col in parts:
        t = tris(m)
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
        s = 0.35 + 0.65 * np.clip(np.abs(n @ light), 0, 1)
        allt.append(t); cols.append(np.outer(s, col))
    t = np.concatenate(allt)
    ax.add_collection3d(Poly3DCollection(t, facecolors=np.concatenate(cols), edgecolor='none'))
    p = t.reshape(-1, 3)
    lo, hi = p.min(0), p.max(0)
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(hi - lo, zoom=1.1); ax.view_init(el, az); ax.set_axis_off(); ax.set_title(title, fontsize=11)


fig = plt.figure(figsize=(18, 11), facecolor='white')
ghost = [(m, DARK) for m in mbg] + [(m, BLUE) for m in s2g]
draw(fig.add_subplot(2, 3, 1, projection='3d'), [(base, BROWN)] + ghost, 35, -60,
     'Base with boards (lid off)\nMB102 left (black), S2 Mini right (blue)')
draw(fig.add_subplot(2, 3, 2, projection='3d'), [(base, BROWN)], 8, -90,
     'Front wall: USB-A | DC jack | USB-C')
draw(fig.add_subplot(2, 3, 3, projection='3d'), [(base, BROWN)], 25, 120,
     'Back: servo lead notch (open at top), side vents, ears')
draw(fig.add_subplot(2, 3, 4, projection='3d'), [(base, BROWN), (lid, (0.6, 0.38, 0.22)),
     (plunger.translate((SW_X, SW_Y, SW_Z)), GREEN)], 35, -60,
     'Closed: switch plunger (green) + LED hole front left,\n3 M3 screws, vents')
draw(fig.add_subplot(2, 3, 5, projection='3d'), [(lid_p, (0.6, 0.38, 0.22))], 55, -60,
     'Lid as printed (outer face down)\nlip + 2 hold-down pegs')
ax = fig.add_subplot(2, 3, 6); ax.axis('off')
ax.text(0, 0.98, 'Sizes (mm)', fontsize=13, weight='bold', va='top')
ax.text(0, 0.88,
        f'Outside: {X + 2 * WALL:.1f} x {Y + 2 * WALL:.1f} x {FLOOR + H + LID_T:.1f} (+ ears)\n'
        f'Walls {WALL}, floor {FLOOR}, lid {LID_T}\n'
        f'Boards sit {POST:.0f} above the floor (pins underneath)\n\n'
        f'MB102 assumed {MB_L:.0f} x {MB_D:.0f}  <- MEASURE\n'
        f'  from the USB end along the plug edge:\n'
        f'  USB-A centre {USBA_U:.0f}, LED {LED_U:.0f}, switch {SW_U:.0f},\n'
        f'  DC jack centre {DC_U:.0f}; switch cap top {SW_TOP:.0f} above PCB\n'
        f'  openings: USB-A {USBA_W:.0f}x{USBA_H:.0f}, DC {DC_W:.0f}x{DC_H:.0f}\n'
        f'S2 Mini {S2_W} x {S2_L}, USB-C opening {USBC_W:.0f}x{USBC_H:.0f}\n'
        f'Servo notch {NOTCH_W:.0f} wide x {NOTCH_D:.0f} deep (back wall)\n'
        f'Screws: 3x M3 x 8-10 self-tapping\n'
        f'Plunger: {2 * PLUNGER_R:.0f} stem, {2 * FL_R:.1f} flange', fontsize=10.5, va='top', family='monospace')
plt.tight_layout(); plt.savefig(HERE / 'pan-tilt box - preview.png', dpi=100, facecolor='white')
print('preview ok')
