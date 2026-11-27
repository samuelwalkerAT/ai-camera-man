"""Standard 9g-servo pan-tilt gimbal for the Kobra 3 V2 camera.  Needs: pip install manifold3d numpy pillow

    stock camera bracket (T-slot)
      <- BASE: same T tab as the camera shell, holds the pan servo upright
      -> pan servo horn -> YOKE: holds the tilt servo on its side, with a pivot pin opposite the shaft
      -> tilt servo horn + pin -> TILT BRACKET (U shape, both sides supported)
      -> T-slot on top -> stock camera shell slides in from the front (lens points the same way it does now)

T tab sizes come from the printer's own K3CameraMount (tab head 9.76 x 2.08, neck 5.94 x 2.92).
Servos: SG90 / MG90S with the screws and straight horns that come in the bag.
Every STL is written already turned for printing without supports. Writes STLs + preview pictures here.
"""
import sys
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, Manifold

HERE = Path(__file__).parent

# --- servo (SG90 / MG90S), with a little room to slide in
# v2 (2026-11-15 test print): +0.4 mm more room each way and a deeper pocket; the servos didn't drop all the way in.
SERVO_W = 12.2 + 0.8        # body width
SERVO_L = 22.8 + 1.0        # body length
SERVO_DEPTH = 17.0          # bottom of the body to the underside of the flange (some SG90s are 16.5-17)
SERVO_SCREWS = 27.8         # flange hole spacing
SERVO_SHAFT = 5.6           # output shaft, offset from the middle of the body
FLANGE_L = 32.6
HORN_TOP = 14.5             # flange to the top face of a fitted horn (v1 had 12.5: the arm sat on the servo)
PILOT = 1.7                 # self-tapping servo screw
HORN_GROOVE_W, HORN_GROOVE_D = 7.0, 3.0
HORN_HOLE = 6.0             # reach the horn's centre screw

# --- T tab of the stock camera shell (matches the stock bracket's slot)
TAB_HEAD_W, TAB_HEAD_D = 9.76, 2.08
TAB_NECK_W, TAB_NECK_D = 5.94, 2.92
TAB_LEN = 16.0
# Slot for the shell's tab: a little looser than the tab, the stop is at the back.
SLOT_HEAD_W, SLOT_HEAD_D = TAB_HEAD_W + 0.4, TAB_HEAD_D + 0.3
SLOT_NECK_W, SLOT_NECK_D = TAB_NECK_W + 0.4, 2.0
SLOT_LEN = 22.0

WALL = 2.6
PIN_R = 2.5                 # tilt pivot pin
CLEAR = 0.5


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cyl_x(r, x0, x1, y, z, n=32):
    return Manifold.cylinder(x1 - x0, r, r, n).rotate((0, 90, 0)).translate((x0, y, z))


BALL_D = 11.66              # camera-cover ball of the adjustable mount (fits its bracket socket)
BALL_STEM_R = 2.6           # 5.2 mm stem, same as the cover's, so it swings in the socket's slot
BALL_REACH = 15.2           # back face of the base to the ball centre (cover face to ball centre on the original)


def cyl_y(r, y0, y1, x, z, n=32):
    return Manifold.cylinder(y1 - y0, r, r, n).rotate((-90, 0, 0)).translate((x, y0, z))


def cyl_z(r, z0, z1, x, y, n=32):
    return Manifold.cylinder(z1 - z0, r, r, n).translate((x, y, z0))


# ------------------------------------------------------------------ assembled layout (Z up, lens looks toward -Y)
# Pan axis: x = 0, y = 0.  Base bottom at z = 0 (tab hangs below).
BASE_FLOOR = 2.5
BASE_SEAT = BASE_FLOOR + SERVO_DEPTH                # top of the base = underside of the pan servo's flange
PAN_BODY_Y = -SERVO_SHAFT                           # body centre, so the shaft sits on the axis

# Yoke (its own frame: plate bottom at z = 0 sits on the pan horn, axis at x = y = 0)
PLATE_T = 5.0
SEAT_X = 9.4                                         # the tilt servo's flange rests on the block's +X face
BACK_X = SEAT_X - SERVO_DEPTH - WALL
TILT_CZ = 22.0                                       # middle of the tilt servo body (vertical)
AXIS_Z = TILT_CZ + SERVO_SHAFT                       # tilt axis height above the plate bottom
BLOCK_TOP = TILT_CZ + FLANGE_L / 2 + 1.0

# Tilt bracket
ARM_T = 4.0
ARM1_X = SEAT_X + HORN_TOP - HORN_GROOVE_D           # inner face of the horn arm
ARM2_X1 = BACK_X - CLEAR                             # inner face of the pin arm
ARM2_X0 = ARM2_X1 - ARM_T
REACH = 40.0                                         # 2026-11-26: was 16; longer for better angles (user). Axis to the underside of the top bar
BAR_T = 4.0
ARM_BELOW = 8.0


def base():
    w = SERVO_W / 2 + WALL
    y0, y1 = PAN_BODY_Y - FLANGE_L / 2 - 1, PAN_BODY_Y + FLANGE_L / 2 + 1
    part = box(-w, w, y0, y1, 0, BASE_SEAT)
    part -= box(-SERVO_W / 2, SERVO_W / 2, PAN_BODY_Y - SERVO_L / 2, PAN_BODY_Y + SERVO_L / 2, BASE_FLOOR, BASE_SEAT + 1)
    for s in (-1, 1):
        part -= cyl_z(PILOT / 2, BASE_SEAT - 8, BASE_SEAT + 1, 0, PAN_BODY_Y + s * SERVO_SCREWS / 2, 12)
    # wire slot the full height of the end wall (the SG90 cable leaves near the bottom of the case)
    part -= box(-3.0, 3.0, y0 - 1, PAN_BODY_Y - SERVO_L / 2 + 0.5, BASE_FLOOR, BASE_SEAT + 1)
    # mount: the same ball as the camera cover of the ADJUSTABLE KOBRA-3 CAMERA MOUNT V2, on a stem out of the
    # back, so the gimbal plugs into that bracket's socket on the rail (the camera then goes in our ball adapter)
    zc = BASE_SEAT / 2
    stem = cyl_y(BALL_STEM_R, y1 - 0.5, y1 + BALL_REACH, 0, zc)
    ball = Manifold.sphere(BALL_D / 2, 64).translate((0, y1 + BALL_REACH, zc))
    return part + stem + ball


def yoke():
    w = SERVO_W / 2 + WALL
    part = box(-16, 16, -12, 12, 0, PLATE_T)
    part += box(BACK_X, SEAT_X, -w, w, 0, BLOCK_TOP)
    # straight-horn groove underneath (along X) + hole to reach the horn screw
    part -= box(-17, 17, -HORN_GROOVE_W / 2, HORN_GROOVE_W / 2, -1, HORN_GROOVE_D)
    part -= cyl_z(HORN_HOLE / 2, -1, PLATE_T + 1, 0, 0)
    # tilt servo pocket, opening toward +X, body vertical, shaft at the top
    part -= box(SEAT_X - SERVO_DEPTH, SEAT_X + 1, -SERVO_W / 2, SERVO_W / 2, TILT_CZ - SERVO_L / 2, TILT_CZ + SERVO_L / 2)
    for s in (-1, 1):
        part -= cyl_x(PILOT / 2, SEAT_X - 8, SEAT_X + 1, 0, TILT_CZ + s * SERVO_SCREWS / 2, 12)
    # wire: a slot below the bottom end of the pocket, full depth and open at the front, plus the side exit
    part -= box(SEAT_X - SERVO_DEPTH, SEAT_X + 1, -3.0, 3.0, TILT_CZ - SERVO_L / 2 - 3.0, TILT_CZ - SERVO_L / 2 + 0.1)
    part -= box(SEAT_X - 7, SEAT_X + 1, -1, w + 1, TILT_CZ - SERVO_L / 2 - 0.1, TILT_CZ - SERVO_L / 2 + 5)
    # pivot pin opposite the servo shaft, so the tilt bracket is held on both sides
    part += cyl_x(PIN_R, ARM2_X0 - 0.4, BACK_X + 0.5, 0, AXIS_Z)
    return part


def tilt_bracket():
    """U around the tilt servo: horn on one arm, pivot pin through the other, T-slot on top. Axis at y=0, z=AXIS_Z."""
    yw = 7.0
    z0, zb = AXIS_Z - ARM_BELOW, AXIS_Z + REACH
    arm1 = box(ARM1_X, ARM1_X + ARM_T, -yw, yw, z0, zb + BAR_T)
    arm2 = box(ARM2_X0, ARM2_X1, -yw, yw, z0, zb + BAR_T)
    bar = box(ARM2_X0, ARM1_X + ARM_T, -12, 12, zb, zb + BAR_T)
    part = arm1 + arm2 + bar
    # horn groove on the inner face of arm 1 (vertical) + hole for the horn screw
    part -= box(ARM1_X - 1, ARM1_X + HORN_GROOVE_D, -HORN_GROOVE_W / 2, HORN_GROOVE_W / 2, z0 - 1, zb)
    part -= cyl_x(HORN_HOLE / 2, ARM1_X - 1, ARM1_X + ARM_T + 1, 0, AXIS_Z)
    # pin hole in arm 2 with a narrower entry slot from below: it snaps over the yoke's pin
    part -= cyl_x(PIN_R + 0.25, ARM2_X0 - 1, ARM2_X1 + 1, 0, AXIS_Z)
    part -= box(ARM2_X0 - 1, ARM2_X1 + 1, -(PIN_R - 0.35), PIN_R - 0.35, z0 - 1, AXIS_Z)
    # T-slot block on top, centred between the arms; the camera slides in from the front (-Y)
    cx = (ARM2_X0 + ARM1_X + ARM_T) / 2
    bw = SLOT_HEAD_W + 8.0
    bh = SLOT_HEAD_D + SLOT_NECK_D + 3.0
    top = zb + BAR_T + bh
    y0, y1 = -12.0, 12.0
    part += box(cx - bw / 2, cx + bw / 2, y0, y1, zb + BAR_T - 0.1, top)
    part -= box(cx - SLOT_NECK_W / 2, cx + SLOT_NECK_W / 2, y0 - 1, y1 - 2, top - SLOT_NECK_D, top + 1)
    part -= box(cx - SLOT_HEAD_W / 2, cx + SLOT_HEAD_W / 2, y0 - 1, y1 - 2, top - SLOT_NECK_D - SLOT_HEAD_D, top - SLOT_NECK_D)
    return part


SOCKET_REF = HERE / "ref" / "k3_adjustable_ball_socket.stl"   # personal-use copy, see ref/README.txt
SOCKET_DOME_Z = 0.92        # ball-seat centre in the ref file (dome end at z = +10.8, bolt thread at -10.8)


def ball_adapter():
    if not SOCKET_REF.exists():
        return None   # needs ref/k3_adjustable_ball_socket.stl (personal-use file, not included)
    """For the ADJUSTABLE KOBRA-3 CAMERA MOUNT V2 camera (11.66 mm ball on the housing cover).

    The bracket's own ball socket, flipped: the dome sits on a T tab that slides into the tilt bracket's
    slot, the threaded end faces up for the 'Bolt top camera', and the stem slot faces forward (-Y).
    Ball centre ends up ~9.9 mm above the slot block.
    """
    import trimesh
    t = trimesh.load(SOCKET_REF)
    from manifold3d import Mesh
    sock = Manifold(Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
    lo = sock.bounding_box()
    sock = sock.rotate((180, 0, 0))                     # slot +Y -> -Y, dome end down
    zmin = sock.bounding_box()[2]
    sock = sock.translate((0, 0, -zmin))                # dome end on z = 0
    tab = (box(-TAB_NECK_W / 2, TAB_NECK_W / 2, -TAB_LEN / 2, TAB_LEN / 2, -TAB_NECK_D, 0.6)
           + box(-TAB_HEAD_W / 2, TAB_HEAD_W / 2, -TAB_LEN / 2, TAB_LEN / 2, -TAB_NECK_D - TAB_HEAD_D, -TAB_NECK_D))
    return sock + tab


# Turned for printing: base on its side (tab profile flat), yoke plate down, bracket upside down (slot on the bed),
# ball adapter upside down (bolt opening on the bed, tab on top: only the tab head's 1.9 mm lips overhang).
PRINT_ROT = {"gimbal_base": (90, 0, 0), "gimbal_yoke": (0, 0, 0), "gimbal_tilt_bracket": (180, 0, 0),
             "gimbal_ball_adapter": (180, 0, 0)}


def mesh_arrays(m: Manifold):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    return v, np.asarray(mesh.tri_verts)


def write_stl(m: Manifold, path: Path) -> np.ndarray:
    v, f = mesh_arrays(m)
    v = v - v.min(0)
    tri = v[f].astype(np.float32)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    rec = np.zeros(len(tri), dtype=[("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    rec["n"], rec["v"] = n, tri.reshape(-1, 9)
    with open(path, "wb") as fh:
        fh.write(b"\0" * 80)
        fh.write(np.uint32(len(tri)).tobytes())
        rec.tofile(fh)
    return tri


def assembly() -> Manifold:
    """Everything in place (servos as grey blocks) for the preview; not printed."""
    pan_top = BASE_SEAT + HORN_TOP                       # top of the pan horn = underside of the yoke plate
    yk = yoke().translate((0, 0, pan_top))
    tb = tilt_bracket().translate((0, 0, pan_top))
    servo_p = box(-SERVO_W / 2, SERVO_W / 2, PAN_BODY_Y - SERVO_L / 2, PAN_BODY_Y + SERVO_L / 2, BASE_FLOOR, BASE_SEAT + 6)
    servo_t = box(SEAT_X - SERVO_DEPTH, SEAT_X + 6, -SERVO_W / 2, SERVO_W / 2, TILT_CZ - SERVO_L / 2, TILT_CZ + SERVO_L / 2).translate((0, 0, pan_top))
    return base(), yk, tb, servo_p + servo_t


def preview(parts: dict, path: Path) -> None:
    from PIL import Image, ImageDraw
    a, b = np.radians(25), np.radians(-35)
    rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    rz = np.array([[np.cos(b), -np.sin(b), 0], [np.sin(b), np.cos(b), 0], [0, 0, 1]])
    view = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]) @ rx.T @ np.eye(3)
    size = 460
    sheet = Image.new("RGB", (size * len(parts), size), "white")
    draw = ImageDraw.Draw(sheet)
    for i, (name, items) in enumerate(parts.items()):
        tris, cols = [], []
        for m, col in items:
            v, f = mesh_arrays(m)
            p = v[f] @ rz.T
            p = np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1) @ rx.T
            tris.append(p); cols += [col] * len(p)
        p = np.concatenate(tris); cols = np.array(cols)
        mn, mx = p.reshape(-1, 3).min(0), p.reshape(-1, 3).max(0)
        s = (size - 60) / max(mx[0] - mn[0], mx[1] - mn[1])
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        for t in np.argsort(p[:, :, 2].mean(1)):
            if n[t, 2] <= 0:
                continue
            k = 0.35 + 0.65 * max(0.0, n[t] @ np.array([0.3, 0.6, 0.75]))
            c = tuple(int(min(255, ch * k)) for ch in cols[t])
            pts = [(i * size + 30 + (q[0] - mn[0]) * s, size - 30 - (q[1] - mn[1]) * s) for q in p[t]]
            draw.polygon(pts, fill=c)
        draw.text((i * size + 8, 6), name, fill="black")
    sheet.save(path)


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    built = {"gimbal_base": base(), "gimbal_yoke": yoke(), "gimbal_tilt_bracket": tilt_bracket()}
    if SOCKET_REF.exists():
        built["gimbal_ball_adapter"] = ball_adapter()
    for name, part in built.items():
        n = len(part.decompose())
        printed = part.rotate(PRINT_ROT[name])
        tri = write_stl(printed, out / f"{name}.stl")
        size = tri.reshape(-1, 3).max(0)
        print(f"{name}: {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} mm (as printed), {part.volume() / 1000:.1f} cm3, "
              f"{n} solid(s)")
    b, y, t, s = assembly()
    gold, bone, brown, grey = (230, 180, 90), (235, 228, 214), (170, 110, 70), (120, 120, 125)
    asm = [(b, gold), (y, bone), (t, brown), (s, grey)]
    if "gimbal_ball_adapter" in built:
        # sits in the tilt bracket's slot: slot block top = pan horn top + AXIS_Z + REACH + BAR_T + block height
        top = BASE_SEAT + HORN_TOP + AXIS_Z + REACH + BAR_T + SLOT_HEAD_D + SLOT_NECK_D + 3.0
        cx = (ARM2_X0 + ARM1_X + ARM_T) / 2
        asm.append((built["gimbal_ball_adapter"].translate((cx, -1.0, top)), (90, 140, 200)))
    preview({"assembled": asm,
             "base": [(built["gimbal_base"], gold)], "yoke": [(built["gimbal_yoke"], bone)],
             "tilt bracket": [(built["gimbal_tilt_bracket"], brown)]}, out / "gimbal_preview.png")
    print("axis heights: pan horn top", round(BASE_SEAT + HORN_TOP, 1), "mm, tilt axis", round(BASE_SEAT + HORN_TOP + AXIS_Z, 1), "mm above the base")


if __name__ == "__main__":
    main()
