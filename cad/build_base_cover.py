"""Builds the turret base (with snap groove + side port window) and its snap-on bottom cover
that holds an Arduino Uno on standoffs.

Run:  blender -b --factory-startup --python build_base_cover.py -- <output folder>
Outputs: turret_base.stl (print upside down), base_cover.stl, base_cover.blend, base_cover_preview.png

All dimensions in mm. Base coordinates: origin at bottom-center of the base, +Z up (as it sits on the table).
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

OUT = sys.argv[sys.argv.index("--") + 1]

# ---- base ---------------------------------------------------------------------
W, D, H, T = 80.0, 70.0, 40.0, 2.5           # outer size, wall/top thickness
IW, ID = W - 2 * T, D - 2 * T                 # interior 75 x 65
SX = 22.8 / 2 - 5.9                           # servo pocket offset: puts the output shaft at base center
PORT = dict(y_min=-20.0, y_max=26.0, z_max=24.0)   # window in the +X wall: USB-B, DC jack, servo wires
GROOVE = dict(z0=1.0, z1=3.0, depth=0.6)      # snap groove inside the walls, near the bottom edge

# ---- cover --------------------------------------------------------------------
PLATE_T = 2.0
CLEAR = 0.3                                    # gap per side between rim and base wall
RIM_T, RIM_H = 1.6, 5.0
RIDGE = dict(z0=1.4, z1=2.6, out=0.5, len=20.0)  # snap bumps (base-relative z)
STANDOFF_D, STANDOFF_H, PILOT_D = 6.0, 4.0, 2.6

# Arduino Uno R3 mounting holes (board coords u along 68.6 mm edge from the USB end, v across 53.3)
UNO_HOLES_UV = [(14.0, 2.5), (15.3, 50.7), (66.1, 7.6), (66.1, 35.5)]
UNO_U0_X = 35.0                                # board's USB edge sits here; USB shell pokes into the port window
def uno_xy(u, v):                              # board rotated 180 deg: USB end toward +X wall
    return (UNO_U0_X - u, 26.65 - v)

col = bpy.context.scene.collection
for n in ("Cube", "Light", "Camera"):
    if n in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)


def mesh_obj(name, bm, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.location = loc
    return o


def box(name, size, loc):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    return mesh_obj(name, bm, loc)


def box_minmax(name, lo, hi):
    return box(name, [h - l for l, h in zip(lo, hi)], [(l + h) / 2 for l, h in zip(lo, hi)])


def cyl(name, d, h, loc, seg=40):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=d / 2, radius2=d / 2, depth=h)
    return mesh_obj(name, bm, loc)


def boolean(target, others, op):
    for o in others:
        m = target.modifiers.new(op[:3] + o.name, "BOOLEAN"); m.operation = op; m.object = o
        try:
            m.solver = "MANIFOLD"
        except TypeError:
            m.solver = "EXACT"
        o.hide_viewport = o.hide_render = True


def bake(target, name, helpers):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
    me.transform(target.matrix_world)           # keep world position in the mesh itself
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    for h in helpers + [target]:
        bpy.data.objects.remove(h, do_unlink=True)
    return o


# ================= BASE =================
outer = box("outer", (W, D, H), (0, 0, H / 2))
cuts = [
    box("hollow", (IW, ID, H), (0, 0, (H - T) / 2 - 0.01)),                   # open bottom, solid top
    box("servo_slot", (23.3, 12.8, 10), (SX, 0, H)),
    cyl("screw_a", 2.0, 10, (SX - 13.9, 0, H), 16),
    cyl("screw_b", 2.0, 10, (SX + 13.9, 0, H), 16),
    # port window in the +X wall, open to the bottom edge
    box_minmax("port", (W / 2 - T - 1, PORT["y_min"], -1), (W / 2 + 1, PORT["y_max"], PORT["z_max"])),
    # snap groove: a ring cut 0.6 mm into all four walls
    box_minmax("groove", (-IW / 2 - GROOVE["depth"], -ID / 2 - GROOVE["depth"], GROOVE["z0"]),
               (IW / 2 + GROOVE["depth"], ID / 2 + GROOVE["depth"], GROOVE["z1"])),
]
boolean(outer, cuts, "DIFFERENCE")
base = bake(outer, "TurretBase", cuts)

# ================= COVER (plate below z=0, rim goes up inside the base) =================
RO_X, RO_Y = IW / 2 - CLEAR, ID / 2 - CLEAR            # rim outer half-sizes
plate = box_minmax("plate", (-W / 2, -D / 2, -PLATE_T), (W / 2, D / 2, 0))
rim_outer = box_minmax("rim_o", (-RO_X, -RO_Y, -0.01), (RO_X, RO_Y, RIM_H))
rim_inner = box_minmax("rim_i", (-RO_X + RIM_T, -RO_Y + RIM_T, -1), (RO_X - RIM_T, RO_Y - RIM_T, RIM_H + 1))
boolean(rim_outer, [rim_inner], "DIFFERENCE")
rim = bake(rim_outer, "rim", [rim_inner])

adds = [rim]
r = RIDGE
# snap ridges: one centered on each of the -X, +Y and -Y walls (the +X wall has the port window)
adds.append(box_minmax("ridge_mx", (-RO_X - r["out"], -r["len"] / 2, r["z0"]), (-RO_X + 0.5, r["len"] / 2, r["z1"])))
for sy in (-1, 1):
    y0 = sy * RO_Y
    lo, hi = (y0 - 0.5, y0 + r["out"]) if sy > 0 else (y0 - r["out"], y0 + 0.5)
    for cx in (-18.0, 18.0):
        adds.append(box_minmax(f"ridge_y{sy}{cx}", (cx - r["len"] / 4, lo, r["z0"]), (cx + r["len"] / 4, hi, r["z1"])))
# Arduino standoffs
for i, (u, v) in enumerate(UNO_HOLES_UV):
    x, y = uno_xy(u, v)
    adds.append(cyl(f"standoff{i}", STANDOFF_D, STANDOFF_H + 0.01, (x, y, STANDOFF_H / 2)))
boolean(plate, adds, "UNION")

cover_cuts = [
    # rim gap where the port window is
    box_minmax("rim_gap", (RO_X - RIM_T - 1, PORT["y_min"] + 1, -0.5), (RO_X + 2, PORT["y_max"] - 1, RIM_H + 1)),
    # finger notch on the -X edge to pry the cover off
    box_minmax("pry", (-W / 2 - 1, -6, -PLATE_T - 1), (-W / 2 + 2.0, 6, -PLATE_T + 1.0)),
]
for i, (u, v) in enumerate(UNO_HOLES_UV):
    x, y = uno_xy(u, v)
    cover_cuts.append(cyl(f"pilot{i}", PILOT_D, STANDOFF_H * 2 + 1, (x, y, STANDOFF_H), 20))
boolean(plate, cover_cuts, "DIFFERENCE")
cover = bake(plate, "BaseCover", adds + cover_cuts)

# ================= checks =================
report = {}
for o in (base, cover):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data)
    report[o.name] = dict(nonmanifold=sum(1 for e in bm.edges if not e.is_manifold),
                          size=[round(v, 1) for v in o.dimensions], volume_cm3=round(bm.calc_volume() / 1000, 2))
    bm.free()
# fit numbers
report["rim_to_wall_gap_mm"] = CLEAR
report["ridge_into_groove_mm"] = round(r["out"] - CLEAR, 2)
report["ridge_inside_groove_z"] = GROOVE["z0"] <= r["z0"] and r["z1"] <= GROOVE["z1"]
uno_x_range = (UNO_U0_X - 68.6, UNO_U0_X)
report["uno_x_range"] = uno_x_range
report["uno_fits_inside_X"] = uno_x_range[0] >= -IW / 2 and uno_x_range[1] <= IW / 2
report["uno_fits_inside_Y"] = 53.3 / 2 <= ID / 2
board_top = STANDOFF_H + 1.6
report["tallest_uno_part_top_mm"] = round(board_top + 11.0, 1)           # USB-B / DC jack ~11 mm
report["servo_bottom_mm"] = round(H - 18.4, 1)                            # SG90 tab face on top surface
report["usb_center_height_mm"] = round(board_top + 5.5, 1)
report["port_top_mm"] = PORT["z_max"]
print("REPORT", report)


# ================= export =================
def export(o, fn, rot=None):
    me = o.data.copy()
    if rot is not None:
        me.transform(rot)
    zmin = min(v.co.z for v in me.vertices)
    me.transform(Matrix.Translation((0, 0, -zmin)))
    tmp = bpy.data.objects.new(o.name + "_print", me); col.objects.link(tmp)
    for x in bpy.context.scene.objects:
        x.select_set(x is tmp)
    bpy.context.view_layer.objects.active = tmp
    bpy.ops.wm.stl_export(filepath=os.path.join(OUT, fn), export_selected_objects=True)
    bpy.data.objects.remove(tmp, do_unlink=True)


export(base, "turret_base.stl", Matrix.Rotation(math.pi, 4, "X"))   # top face on the bed
export(cover, "base_cover.stl")                                       # plate on the bed, rim up

# ================= preview: exploded view with an Arduino =================
bpy.context.scene.name = "Base + Cover"


def mat(name, c, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough
    return m


white, gray, teal, silver, blue = (mat("PLA", (0.85, 0.85, 0.83)), mat("PLA2", (0.25, 0.27, 0.3)),
                                   mat("Uno", (0.0, 0.35, 0.45)), mat("Silver", (0.8, 0.8, 0.8), 0.2),
                                   mat("Servo", (0.05, 0.25, 0.85)))
base.data.materials.append(white)
cover.data.materials.append(gray)
base.location = (0, 0, 28)        # lifted to show the inside
uno = box_minmax("ArduinoUno", (UNO_U0_X - 68.6, -26.65, STANDOFF_H), (UNO_U0_X, 26.65, STANDOFF_H + 1.6))
uno.data.materials.append(teal)
usb = box_minmax("USB_B", (UNO_U0_X - 9.7, -11.4 - 6, STANDOFF_H + 1.6), (UNO_U0_X + 6.3, -11.4 + 6, STANDOFF_H + 12.6))
usb.data.materials.append(silver)
servo = box("SG90", (22.8, 12.2, 22.7), (0, 0, 28 + H - 18.4 + 22.7 / 2))
servo.data.materials.append(blue)

sc = bpy.context.scene
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.05, 0.06, 0.08, 1)
for name, loc, e in (("Key", (-150, -200, 250), 3.0e6), ("Fill", (220, -120, 120), 1.2e6), ("Rim", (0, 220, 200), 1.5e6)):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = e; ld.size = 120
    lo = bpy.data.objects.new(name, ld); col.objects.link(lo); lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 25)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("Cam"); cd.lens = 55; cd.clip_end = 5000
cam = bpy.data.objects.new("Cam", cd); col.objects.link(cam)
cam.location = (230, -230, 170)
cam.rotation_euler = (Vector((0, 0, 30)) - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = 1200, 1000
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "BLENDER_WORKBENCH"):
    try:
        sc.render.engine = eng; break
    except TypeError:
        pass
sc.render.filepath = os.path.join(OUT, "base_cover_preview.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "base_cover.blend"), compress=True)
