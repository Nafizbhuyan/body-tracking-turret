"""Builds the printable SG90 pan/tilt bracket + tilt head.

Run:  blender -b --factory-startup --python build_bracket.py -- <output folder>
Outputs: pan_bracket.stl, tilt_head.stl (print-oriented), printed_bracket.blend (assembly), bracket_preview.png

All dimensions in mm. SG90 reference: body 22.8 x 12.2 x 22.7, tabs 32.2 long, 2.5 thick,
tab underside ~15.9 above body bottom, screw holes 27.8 apart, shaft ~5.9 from one body end.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

OUT = sys.argv[sys.argv.index("--") + 1]

# ---- key dimensions -------------------------------------------------------
PLATE_T = 4.0          # bracket floor thickness
ARM_T = 4.0            # bracket arm thickness
INNER = 44.0           # gap between arms
TAB_TOP = 18.4         # SG90: body bottom to the shaft-side face of the mounting tabs
HORN_FACE = 22.7 - TAB_TOP + 5.0   # tab face to outer face of a fitted horn (approx.)
DEPTH = 26.0           # bracket depth (Y)
PIVOT_Z = PLATE_T + 27.0   # tilt axis height above bracket bottom
SHAFT_OFFSET = 22.8 / 2 - 5.9  # shaft distance from servo body center along its length
SERVO_CUT = (23.3, 12.8)       # SG90 body + clearance (length, width)
SCREW_SPACING = 27.8
HORN_SLOT = (35.0, 7.0, 1.6)   # double-arm SG90 horn recess (length, width, depth)
HEAD = (30.0, 28.0, 40.0)      # tilt head outer size (X, Y, Z)
HEAD_WALL_SIDE = 4.0
HEAD_WALL_FRONT = 2.5
LENS_HOLE_D = 14.0
LASER_BORE_D = 6.4

col = bpy.context.scene.collection
for n in ("Cube", "Light", "Camera"):   # factory startup objects
    if n in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)


def mesh_obj(name, bm, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    o.location = loc
    return o


def box(name, size, loc):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    return mesh_obj(name, bm, loc)


def cyl(name, d, h, loc, axis="Z", seg=48):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=d / 2, radius2=d / 2, depth=h)
    if axis == "X":
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.radians(90), 3, "Y"))
    if axis == "Y":
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.radians(90), 3, "X"))
    return mesh_obj(name, bm, loc)


def boolean(target, others, op):
    for o in others:
        m = target.modifiers.new(op + o.name, "BOOLEAN")
        m.operation = op
        m.object = o
        try:
            m.solver = "MANIFOLD"
        except TypeError:
            m.solver = "EXACT"
        o.hide_viewport = o.hide_render = True


def bake(target, name, helpers):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    for h in helpers + [target]:
        bpy.data.objects.remove(h, do_unlink=True)
    return o


# ---- PAN BRACKET (U shape). Origin: floor center, bottom at z=0 ----------------
W = INNER + 2 * ARM_T
ARM_H = PIVOT_Z + 13.0
floor = box("floor", (W, DEPTH, PLATE_T), (0, 0, PLATE_T / 2))
armL = box("armL", (ARM_T, DEPTH, ARM_H), (-(INNER + ARM_T) / 2, 0, ARM_H / 2))
armR = box("armR", (ARM_T, DEPTH, ARM_H), ((INNER + ARM_T) / 2, 0, ARM_H / 2))
# small gussets for stiffness
gussets = []
for sx in (-1, 1):
    for sy in (-1, 1):
        g = box("g", (6, 3, 6), (sx * (INNER / 2 - 2.5), sy * (DEPTH / 2 - 1.5), PLATE_T + 2.5))
        g.rotation_euler = (0, sx * math.radians(45), 0)
        gussets.append(g)
boolean(floor, [armL, armR] + gussets, "UNION")

xL = -(INNER + ARM_T) / 2
servo_z = PIVOT_Z - SHAFT_OFFSET  # body center so the shaft lands on the pivot
cuts = [
    box("servo_cut", (ARM_T * 3, SERVO_CUT[1], SERVO_CUT[0]), (xL, 0, servo_z)),
    cyl("screw_hi", 2.0, ARM_T * 3, (xL, 0, servo_z + SCREW_SPACING / 2), "X", 16),
    cyl("screw_lo", 2.0, ARM_T * 3, (xL, 0, servo_z - SCREW_SPACING / 2), "X", 16),
    cyl("pivot_hole", 3.4, ARM_T * 3, (-xL, 0, PIVOT_Z), "X", 24),   # M3 screw clearance
    box("horn_slot", (HORN_SLOT[0], HORN_SLOT[1], HORN_SLOT[2] * 2), (0, 0, 0)),
    cyl("horn_hub", 7.5, HORN_SLOT[2] * 2 + 0.2, (0, 0, 0), "Z", 32),
    cyl("screwdriver", 5.0, PLATE_T * 3, (0, 0, 0), "Z", 24),        # reach the horn screw
]
boolean(floor, cuts, "DIFFERENCE")
bracket = bake(floor, "PanBracket", [armL, armR] + gussets + cuts)

# ---- TILT HEAD. Origin: pivot point --------------------------------------------
hx, hy, hz = HEAD
# head's left face sits on the horn's servo-side face (horn is sunk in a recess)
head_left = -INNER / 2 + (HORN_FACE - ARM_T) - HORN_SLOT[2]
gap_right = INNER / 2 - (head_left + hx)
BOSS_LEN = max(0.0, gap_right - 3.0)          # spacer so the head can't slide sideways
shell = box("shell", HEAD, (0, 0, 0))
laser_boss = box("laser_boss", (14, 20, 10), (0, -hy / 2 + 10, hz / 2 + 5))
# square spacer that runs all the way to the front face, so it rests on the bed when the
# head prints face-down (a round boss would hang in mid-air)
pivot_boss = box("pivot_boss", (BOSS_LEN + 1, hy / 2 + 4.5, 9.0),
                 (hx / 2 + BOSS_LEN / 2 - 0.5, (-hy / 2 + 4.5) / 2, 0))
boolean(shell, [laser_boss, pivot_boss], "UNION")
cav_x = hx - 2 * HEAD_WALL_SIDE
cav_y = hy - HEAD_WALL_FRONT
head_cuts = [
    # hollow, open at the back for the camera board and cable
    box("cavity", (cav_x, cav_y + 1, hz - 5), (0, HEAD_WALL_FRONT / 2 + 0.5, 0)),
    cyl("lens_hole", LENS_HOLE_D, HEAD_WALL_FRONT * 4, (0, -hy / 2, 4), "Y", 48),
    # servo horn recess on the left face (servo side)
    box("horn_recess", (HORN_SLOT[2] * 2, HORN_SLOT[1], HORN_SLOT[0]), (-hx / 2, 0, 0)),
    cyl("horn_hub", 7.5, HEAD_WALL_SIDE * 3, (-hx / 2, 0, 0), "X", 32),
    # M3 pilot hole on the right face (pivot screw)
    cyl("pivot_pilot", 2.7, (HEAD_WALL_SIDE + BOSS_LEN) * 2 + 2, (hx / 2, 0, 0), "X", 24),
    # laser bore + pinch slot
    cyl("laser_bore", LASER_BORE_D, 30, (0, -hy / 2 + 10, hz / 2 + 5.5), "Y", 32),
    box("pinch", (1.2, 22, 6), (0, -hy / 2 + 10, hz / 2 + 10)),
]
boolean(shell, head_cuts, "DIFFERENCE")
head = bake(shell, "TiltHead", [laser_boss, pivot_boss] + head_cuts)

# ---- checks ---------------------------------------------------------------------
report = {}
for o in (bracket, head):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    report[o.name] = dict(
        nonmanifold=sum(1 for e in bm.edges if not e.is_manifold),
        size=[round(v, 1) for v in o.dimensions],
        volume_cm3=round(bm.calc_volume() / 1000, 2),
    )
    bm.free()
report["head_x_offset"] = round(head_left + hx / 2, 2)
report["gap_left_mm"] = round(head_left + INNER / 2, 2)
report["gap_right_after_boss_mm"] = round(gap_right - BOSS_LEN, 2)
report["pivot_to_floor_mm"] = PIVOT_Z - PLATE_T
# corner swing radius vs floor (how far the head can tilt)
report["head_swing_radius_mm"] = round(math.hypot(hy / 2, hz / 2), 1)


# ---- export print-oriented STLs -------------------------------------------------
def export(o, fn, rot=None):
    me = o.data.copy()
    if rot is not None:
        me.transform(rot)
    zmin = min(v.co.z for v in me.vertices)
    me.transform(Matrix.Translation((0, 0, -zmin)))
    tmp = bpy.data.objects.new(o.name + "_print", me)
    col.objects.link(tmp)
    for x in bpy.context.scene.objects:
        x.select_set(x is tmp)
    bpy.context.view_layer.objects.active = tmp
    bpy.ops.wm.stl_export(filepath=os.path.join(OUT, fn), export_selected_objects=True)
    bpy.data.objects.remove(tmp, do_unlink=True)


export(bracket, "pan_bracket.stl")                                   # floor on the bed
export(head, "tilt_head.stl", Matrix.Rotation(math.radians(90), 4, "X"))  # front face on the bed

# ---- assembly preview -----------------------------------------------------------
bpy.context.scene.name = "Printed Bracket"


def mat(name, c):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = 0.5
    return m


white, blue, brass, dark = mat("PLA", (0.85, 0.85, 0.83)), mat("Servo", (0.05, 0.25, 0.85)), mat("Brass", (0.8, 0.6, 0.25)), mat("Lens", (0.02, 0.02, 0.02))
bracket.data.materials.append(white)
head.data.materials.append(white)

base_h = 40.0
pan_horn_top = base_h + HORN_FACE - HORN_SLOT[2]   # bracket floor sits on the pan horn
bracket.location = (0, 0, pan_horn_top)
head.location = (report["head_x_offset"], 0, pan_horn_top + PIVOT_Z)

stl = os.path.join(OUT, "turret_base.stl")
if os.path.exists(stl):
    bpy.ops.wm.stl_import(filepath=stl)
    base = bpy.context.selected_objects[0]
    base.data.transform(Matrix.Rotation(math.pi, 4, "X"))  # STL is stored upside down for printing
    zmin = min(v.co.z for v in base.data.vertices)
    base.data.transform(Matrix.Translation((0, 0, -zmin)))
    base.data.materials.append(white)

# dummy servos (not printed, just for the picture)
pan_servo = box("SG90_pan", (22.8, 12.2, 22.7), (-SHAFT_OFFSET, 0, base_h - TAB_TOP + 22.7 / 2))
pan_servo.data.materials.append(blue)
tilt_servo = box("SG90_tilt", (22.7, 12.2, 22.8), (xL - ARM_T / 2 - TAB_TOP + 22.7 / 2, 0, pan_horn_top + servo_z))
tilt_servo.data.materials.append(blue)
laser = cyl("Laser", 6.0, 14, (report["head_x_offset"], -hy / 2 + 8, pan_horn_top + PIVOT_Z + hz / 2 + 5.5), "Y", 32)
laser.data.materials.append(brass)
lens = cyl("CameraLens", 12.0, 8, (report["head_x_offset"], -hy / 2 - 3, pan_horn_top + PIVOT_Z + 4), "Y", 32)
lens.data.materials.append(dark)

sc = bpy.context.scene
w = bpy.data.worlds.new("W")
sc.world = w
w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.05, 0.06, 0.08, 1)
for name, loc, e in (("Key", (-150, -200, 250), 3.0e6), ("Fill", (220, -120, 120), 1.2e6), ("Rim", (0, 220, 200), 1.5e6)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = e
    ld.size = 120
    lo = bpy.data.objects.new(name, ld)
    col.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 60)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
cd = bpy.data.cameras.new("Cam")
cd.lens = 60
cam = bpy.data.objects.new("Cam", cd)
col.objects.link(cam)
cam.location = (190, -240, 170)
cam.rotation_euler = (Vector((0, 0, 62)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cd.clip_end = 5000
sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = 1200, 1200
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "BLENDER_WORKBENCH"):
    try:
        sc.render.engine = eng
        break
    except TypeError:
        pass
sc.render.filepath = os.path.join(OUT, "bracket_preview.png")
bpy.ops.render.render(write_still=True)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "printed_bracket.blend"), compress=True)
print("REPORT", report)
