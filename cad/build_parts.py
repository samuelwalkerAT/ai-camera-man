"""9g servo pan-tilt for the Kobra 3 V2's stock camera. Needs: pip install manifold3d numpy pillow

It goes between the printer's two stock camera parts, measured from test_model/K3CameraMount on the printer:
  stock bracket T-slot <- mast (same T tab as the camera shell) -> pan servo -> yoke -> tilt servo -> arm ->
  T-slot -> stock camera shell (22.08 x 38.08 x 25, tab head 9.76 x 2.08, tab neck 5.94 x 2.92).
Every part prints standing on its long flat side, with walls running up the part, so it needs no supports.
Writes one STL per part and a preview picture next to this file.
"""
import sys
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, Manifold

HERE = Path(__file__).parent

MAST_LENGTH = 70.0        # height added above the stock bracket

# Servo: SG90 / MG90S, with a little room to slide in.
SERVO_W = 12.2 + 0.4      # body width
SERVO_L = 22.8 + 0.6      # body length
SERVO_DEPTH = 16.2        # bottom of the body to the underside of the flange
SERVO_SCREWS = 27.8       # flange hole spacing
SERVO_SHAFT = 5.6         # output shaft, offset from the middle of the body
FLANGE_L = 32.6
TOP_OF_SHAFT = 11.0       # flange to the top of the output spline
PILOT = 1.7               # self-tapping servo screw

# T tab of the stock shell (matches the stock bracket's slot).
TAB_HEAD_W, TAB_HEAD_D = 9.76, 2.08
TAB_NECK_W, TAB_NECK_D = 5.94, 2.92
TAB_LEN = 16.0            # the stock slot stops about 16 mm in from its lead-in
# Slot on the arm for the shell's tab: tighter than the stock bracket, which also has a spring clip.
SLOT_HEAD_W, SLOT_HEAD_D = TAB_HEAD_W + 0.4, TAB_HEAD_D + 0.3
SLOT_NECK_W, SLOT_NECK_D = TAB_NECK_W + 0.4, 2.0
SLOT_LEN = 22.0

HORN_GROOVE_W, HORN_GROOVE_D = 6.5, 2.2
HORN_HOLE = 6.0


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def diamond_z(r, z0, z1, cx=0.0, cy=0.0):
    """A hole along Z with a pointed section: the shape that prints without support when laid sideways."""
    return CrossSection([[(cx + r, cy), (cx, cy + r), (cx - r, cy), (cx, cy - r)]]).extrude(z1 - z0).translate((0, 0, z0))


def servo_pocket(cx, floor_y, cz, axis_y=True):
    """Pocket opening towards +Y, with the two flange pilot holes. cz = middle of the body along Z."""
    x0, x1 = cx - SERVO_W / 2, cx + SERVO_W / 2
    seat = floor_y + SERVO_DEPTH
    cut = box(x0, x1, floor_y, seat + 1, cz - SERVO_L / 2, cz + SERVO_L / 2)
    for side in (-1, 1):
        cut += diamond_z(PILOT / 2, 0, 1, 0, 0).rotate((-90, 0, 0)).scale((1, 8, 1)).translate((cx, seat - 8, cz + side * SERVO_SCREWS / 2))
    # the servo's wire leaves near the flange at the end away from the shaft
    cut += box(cx, cx + 20, seat - 7, seat + 1, cz - SERVO_L / 2, cz - SERVO_L / 2 + 5)
    return cut, seat


def mast():
    """Stands on its side while printing. X = across, Y = up the printer, Z = along the T tab."""
    w = SERVO_W / 2 + 3.2
    head_z = FLANGE_L + 1
    cz = head_z / 2
    body = box(-w, w, 0, MAST_LENGTH + 2.6 + SERVO_DEPTH, 0, TAB_LEN)
    pocket, seat = servo_pocket(0, MAST_LENGTH + 2.6, cz)
    head = box(-w, w, MAST_LENGTH - 8, seat, 0, head_z)
    # a sloped shoulder from the slim mast into the servo head, so nothing hangs out over air
    shoulder = CrossSection([[(MAST_LENGTH - 8 - (head_z - TAB_LEN), TAB_LEN), (MAST_LENGTH - 8, TAB_LEN), (MAST_LENGTH - 8, head_z)]]).extrude(2 * w)
    shoulder = shoulder.rotate((90, 0, 90)).translate((-w, 0, 0))
    tab = (box(-TAB_NECK_W / 2, TAB_NECK_W / 2, -TAB_NECK_D, 0.5, 0, TAB_LEN)
           + box(-TAB_HEAD_W / 2, TAB_HEAD_W / 2, -TAB_NECK_D - TAB_HEAD_D, -TAB_NECK_D, 0, TAB_LEN))
    return (body + head + shoulder - pocket) + tab


def yoke():
    """Sits on the pan servo's horn and holds the tilt servo sideways. Z = along the horn groove."""
    length = FLANGE_L + 1
    plate_t = 5.0
    wall = 2.6
    # the tilt servo's output points along +X: body runs back from its flange at x = seat_x
    seat_x = 4.0
    back_x = seat_x - SERVO_DEPTH - wall
    cy = plate_t + 2.6 + SERVO_W / 2
    top = cy + SERVO_W / 2 + 2.6
    cz = length / 2
    part = box(-20, 20, 0, plate_t, 0, length) + box(back_x, seat_x, 0, top, 0, length)
    # groove for a straight servo horn, and a hole to reach the horn's centre screw
    part -= box(-HORN_GROOVE_W / 2, HORN_GROOVE_W / 2, -1, HORN_GROOVE_D, -1, length + 1)
    hole = diamond_z(HORN_HOLE / 2, -1, plate_t + 1).rotate((-90, 0, 0)).translate((0, 0, cz))
    part -= hole
    # the pocket: built along +Y, then turned to open towards +X
    pocket = box(-SERVO_DEPTH, 1, -SERVO_W / 2, SERVO_W / 2, -SERVO_L / 2, SERVO_L / 2)
    for side in (-1, 1):
        pocket += diamond_z(PILOT / 2, 0, 1).rotate((0, 90, 0)).scale((8, 1, 1)).translate((-8, 0, side * SERVO_SCREWS / 2))
    pocket += box(-7, 1, 0, 20, -SERVO_L / 2, -SERVO_L / 2 + 5)
    part -= pocket.translate((seat_x, cy, cz))
    return part


def arm():
    """Fixes to the tilt servo's horn and carries the T-slot for the camera shell. Z = the camera's lens axis."""
    plate_t = 4.0
    reach = 40.0         # 2026-11-26: was 23; longer so the camera clears the bracket and frame when tilted (user)
    block_h = SLOT_HEAD_D + SLOT_NECK_D + 3.0
    block_w = SLOT_HEAD_W + 8.0
    length = SLOT_LEN + 2.0
    cz = length / 2
    block_cx = plate_t - block_w / 2
    part = box(0, plate_t, -10, reach, 0, length) + box(plate_t - block_w, plate_t, reach, reach + block_h, 0, length)
    top = reach + block_h
    # slot runs from the open end (z = length) down to a 2 mm stop at z = 0
    part -= box(block_cx - SLOT_NECK_W / 2, block_cx + SLOT_NECK_W / 2, top - SLOT_NECK_D, top + 1, 2, length + 1)
    part -= box(block_cx - SLOT_HEAD_W / 2, block_cx + SLOT_HEAD_W / 2, top - SLOT_NECK_D - SLOT_HEAD_D, top - SLOT_NECK_D, 2, length + 1)
    # horn groove on the face towards the servo, along Z through the centre of the tilt axis
    part -= box(-1, HORN_GROOVE_D, -HORN_GROOVE_W / 2, HORN_GROOVE_W / 2, -1, length + 1)
    part -= diamond_z(HORN_HOLE / 2, -1, plate_t + 1).rotate((0, 90, 0)).translate((-1, 0, cz))
    return part


def write_stl(m: Manifold, path: Path) -> np.ndarray:
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    v = v - v.min(0)
    tri = v[np.asarray(mesh.tri_verts)].astype(np.float32)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    rec = np.zeros(len(tri), dtype=[("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri.reshape(-1, 9)
    with open(path, "wb") as f:
        f.write(b"\0" * 80)
        f.write(np.uint32(len(tri)).tobytes())
        rec.tofile(f)
    return tri


def preview(parts: dict, path: Path) -> None:
    """Shaded isometric views of each part, so the shapes can be checked without a CAD program."""
    from PIL import Image, ImageDraw
    a, b = np.radians(35), np.radians(40)
    rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    rot = rx @ ry
    size = 420
    sheet = Image.new("RGB", (size * len(parts), size), "white")
    draw = ImageDraw.Draw(sheet)
    for i, (name, tri) in enumerate(parts.items()):
        p = tri @ rot.T
        mn, mx = p.reshape(-1, 3).min(0), p.reshape(-1, 3).max(0)
        s = (size - 50) / max(mx[0] - mn[0], mx[1] - mn[1])
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        for t in np.argsort(p[:, :, 2].mean(1)):
            if n[t, 2] <= 0:
                continue
            shade = int(70 + 170 * max(0.0, n[t] @ np.array([0.3, 0.5, 0.8])))
            pts = [(i * size + 25 + (q[0] - mn[0]) * s, size - 25 - (q[1] - mn[1]) * s) for q in p[t]]
            draw.polygon(pts, fill=(shade, shade, min(255, shade + 20)))
        draw.text((i * size + 6, 4), name, fill="black")
    sheet.save(path)


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    built = {"camera_mast": mast(), "camera_yoke": yoke(), "camera_tilt_arm": arm()}
    meshes = {}
    for name, part in built.items():
        tri = write_stl(part, out / f"{name}.stl")
        size = tri.reshape(-1, 3).max(0)
        print(f"{name}: {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} mm, {part.volume() / 1000:.1f} cm3, "
              f"{len(part.decompose())} solid(s), {len(tri)} triangles")
        meshes[name] = tri
    preview(meshes, out / "camera_pan_tilt_preview.png")


if __name__ == "__main__":
    main()
