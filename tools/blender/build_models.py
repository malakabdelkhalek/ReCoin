"""
Builds the 3D models of ReCoin (a street bin and one object per category) with Blender.

    pip install bpy        (Python 3.13)
    python tools/blender/build_models.py frontend/public/models/recoin.glb [preview.png]

Every object is a separate node of the .glb file, named below. Front = -Y in Blender, +Z on the website.
Sizes are in metres for the bin; small objects are enlarged so that they can be recognised.
"""
import math, random, sys
import bpy, bmesh
from mathutils import Vector, noise

OUT = sys.argv[1]
PREVIEW = sys.argv[2] if len(sys.argv) > 2 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ---------- helpers ----------
def material(name, color, rough=0.5, metal=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    rgb = [((int(color[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 if int(color[i:i + 2], 16) > 10 else int(color[i:i + 2], 16) / 3294.6 for i in (1, 3, 5)]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Alpha"].default_value = alpha
    return m


def make(name, bm, mats, sharp=38, parent=None, location=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for m in (mats if isinstance(mats, list) else [mats]):
        me.materials.append(m)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(sharp))
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    if parent: ob.parent = parent
    if location: ob.location = location
    return ob


def ring(hw, hd, r, z, y=0.0, seg=7):
    """Rounded rectangle, counter-clockwise."""
    pts = []
    for cx, cy, a0 in ((hw - r, hd - r, 0), (-hw + r, hd - r, 90), (-hw + r, -hd + r, 180), (hw - r, -hd + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a) + y, z))
    return pts


def loft(bm, rings, cap_start=True, cap_end=True, mat=0):
    rows = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])).material_index = mat
    if cap_start: bm.faces.new(list(reversed(rows[0]))).material_index = mat
    if cap_end: bm.faces.new(rows[-1]).material_index = mat
    return rows


def lathe(bm, profile, seg=40, mat=0, axis="z", offset=(0, 0, 0)):
    rows = []
    for r, h in profile:
        row = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            p = (r * math.cos(a), r * math.sin(a), h) if axis == "z" else (h, r * math.cos(a), r * math.sin(a))
            row.append(bm.verts.new(Vector(p) + Vector(offset)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(seg):
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i])).material_index = mat
    bmesh.ops.remove_doubles(bm, verts=[v for row in rows for v in row], dist=1e-6)


def tube(bm, path, r, seg=12, mat=0):
    rings = []
    for i, p in enumerate(path):
        p = Vector(p)
        d = (Vector(path[min(i + 1, len(path) - 1)]) - Vector(path[max(i - 1, 0)])).normalized()
        side = d.cross(Vector((0, 0.31, 0.95))).normalized(); up = side.cross(d)
        rings.append([tuple(p + side * r * math.cos(2 * math.pi * k / seg) + up * r * math.sin(2 * math.pi * k / seg)) for k in range(seg)])
    loft(bm, rings, mat=mat)


def box(bm, cx, cy, cz, hx, hy, hz, r=0.004, mat=0):
    loft(bm, [ring(hx - r, hy - r, r, cz - hz, cy), ring(hx, hy, r, cz - hz + r, cy), ring(hx, hy, r, cz + hz - r, cy), ring(hx - r, hy - r, r, cz + hz, cy)], mat=mat)
    if cx:
        bm.verts.ensure_lookup_table()
        for v in bm.verts[-(4 * 32):]: v.co.x += cx


def empty(name):
    o = bpy.data.objects.new(name, None); scene.collection.objects.link(o); return o


# ---------- the bin: 120-litre street bin ----------
BODY = material("BinBody", "#ffffff", 0.52)     # coloured on the website, one colour per category
DARK = material("BinDark", "#1c1f22", 0.7)
HUB = material("BinHub", "#c9ced2", 0.55)

bin_ = empty("Bin")
bm = bmesh.new()
OUTER = [  # half width, half depth, corner, height, shift to the back
    (.146, .160, .040, .002, .020), (.160, .176, .048, .008, .019), (.166, .183, .050, .024, .018),
    (.190, .214, .054, .420, .008), (.193, .217, .054, .428, .008), (.198, .222, .056, .436, .008), (.200, .225, .056, .446, .007),
    (.222, .250, .060, .838, .001), (.226, .254, .060, .846, 0), (.236, .264, .064, .854, 0), (.239, .267, .064, .862, 0),
    (.241, .269, .064, .905, 0), (.239, .267, .064, .914, 0), (.232, .260, .060, .918, 0),
    (.214, .242, .056, .918, 0), (.208, .236, .054, .912, 0), (.206, .234, .054, .880, 0),
    (.160, .178, .044, .120, .016), (.140, .150, .036, .108, .018),
]
loft(bm, [ring(a, b, r, z, y) for a, b, r, z, y in OUTER])
for x in (-.1, 0, .1):          # stiffening ribs under the rim, at the front
    box(bm, x, -.258, .872, .012, .014, .026)
for x in (-.19, .19):           # wheel housings and hinge lugs, at the back
    box(bm, x, .205, .12, .018, .05, .055)
    box(bm, x, .285, .905, .016, .03, .026)
make("BinShell", bm, BODY, 32, bin_)

bm = bmesh.new()                # grab bar behind the lid
tube(bm, [(-.2, .27, .9), (-.2, .3, .915), (-.196, .325, .925), (-.17, .335, .93), (.17, .335, .93), (.196, .325, .925), (.2, .3, .915), (.2, .27, .9)], .0125)
make("BinBar", bm, BODY, 50, bin_)

bm = bmesh.new()
for s in (-1, 1):
    x = s * .222
    tyre = [(.0, -.026), (.064, -.026), (.068, -.022), (.094, -.024), (.1, -.018), (.1, .018), (.094, .024), (.068, .022), (.064, .026), (0, .026)]
    lathe(bm, tyre, 44, 0, "x", (x, .235, .1))
    lathe(bm, [(0, -.031), (.05, -.029), (.056, -.024), (.056, .024), (.05, .029), (0, .031)], 32, 1, "x", (x, .235, .1))
lathe(bm, [(.0, -.2), (.011, -.2), (.011, .2), (0, .2)], 16, 0, "x", (0, .235, .1))
make("BinWheels", bm, [DARK, HUB], 40, bin_)

bm = bmesh.new()                # lid, built around its hinge so that it can turn
HY, HZ = .285, .922
LID = [
    (.226, .254, .06, .006), (.250, .278, .068, .004), (.254, .282, .07, -.012), (.258, .286, .072, -.012), (.259, .287, .072, .010),
    (.256, .284, .07, .022), (.246, .274, .066, .031), (.215, .243, .058, .040), (.208, .236, .056, .050), (.196, .224, .052, .056), (.12, .14, .04, .062), (.03, .04, .015, .064),
]
loft(bm, [ring(a, b, r, z, -HY) for a, b, r, z in LID])
box(bm, 0, -HY - .292, .004, .07, .016, .012, .006)   # front grip
make("BinLid", bm, BODY, 34, bin_, (0, HY, HZ))


# ---------- plastic bottle ----------
PET = material("Pet", "#a9d6f2", 0.08, 0, 0.42)
CAP = material("Cap", "#1f63d6", 0.4)
PAPER = material("Label", "#f7f7f4", 0.6)
o = empty("Plastic"); bm = bmesh.new()
prof = [(0, .012), (.03, .004), (.05, 0), (.058, .008), (.062, .025)]
for z in (.06, .085, .11): prof += [(.062, z - .008), (.057, z), (.062, z + .008)]
prof += [(.062, .13), (.0605, .134), (.0605, .206), (.062, .21), (.062, .235), (.056, .262), (.042, .292), (.028, .314), (.021, .326), (.021, .334), (.027, .336), (.027, .341), (.021, .343), (.021, .352)]
lathe(bm, prof, 44); make("PlasticShell", bm, PET, 45, o)
bm = bmesh.new(); lathe(bm, [(.0615, .136), (.0625, .138), (.0625, .202), (.0615, .204)], 44, 0); make("PlasticLabel", bm, PAPER, 40, o)
bm = bmesh.new()
lathe(bm, [(0, .372), (.022, .372), (.0255, .368), (.026, .346), (0, .346)], 40); make("PlasticCap", bm, CAP, 35, o)


# ---------- crushed aluminium can ----------
ALU = material("Aluminium", "#d9dde0", 0.24, 1)
PAINT = material("CanPaint", "#1f8f9e", 0.28, 0.75)
o = empty("Aluminium"); bm = bmesh.new()
lathe(bm, [(0, .014), (.036, .010), (.041, 0), (.045, .002), (.052, .02)], 72, 0)
wall = [(.052 , .02 + .15 * i / 40) for i in range(41)]
lathe(bm, wall, 72, 1)
lathe(bm, [(.052, .17), (.0445, .188), (.0455, .192), (.0435, .194), (.041, .188), (.0385, .186), (0, .187)], 72, 0)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
for v in bm.verts:              # the dent of a hand that squeezed it
    z = v.co.z; k = math.exp(-((z - .098) / .034) ** 2)
    a = math.atan2(v.co.y, v.co.x)
    fold = .30 * max(0, math.cos(a + .5)) ** 2 + .22 * max(0, math.cos(a - 2.6)) ** 2 + .07 * math.sin(5 * a + z * 90) + .06 * noise.noise(Vector((v.co.x * 60, v.co.y * 60, z * 60)))
    v.co.x *= 1 - k * fold; v.co.y *= 1 - k * fold
    v.co.x += .012 * k
    v.co.z -= .020 * max(0, (z - .098) / .1)
tab = bmesh.ops.create_circle(bm, cap_ends=True, radius=.014, segments=20)["verts"]
for v in tab: v.co = Vector((v.co.x * .8 + .012, v.co.y + .006, .172))
make("AluminiumCan", bm, [ALU, PAINT], 22, o)


# ---------- glass bottle ----------
GLASS = material("Glass", "#8a4a12", 0.05, 0, 0.72)
o = empty("Glass"); bm = bmesh.new()
lathe(bm, [(0, .018), (.03, .010), (.046, 0), (.052, .006), (.054, .02), (.054, .19), (.051, .215), (.038, .25), (.024, .28), (.0185, .305), (.0175, .36), (.0215, .363), (.0215, .375), (.0185, .378), (.0135, .378), (.0125, .30), (.03, .25), (.046, .2), (.047, .03), (0, .03)], 48)
make("GlassBottle", bm, GLASS, 45, o)
bm = bmesh.new(); lathe(bm, [(.0543, .07), (.0552, .072), (.0552, .15), (.0543, .152)], 48); make("GlassLabel", bm, PAPER, 40, o)


# ---------- cardboard box, open ----------
CARD = material("Cardboard", "#c4935c", 0.9)
CARDIN = material("CardboardInside", "#a87a48", 0.95)
TAPE = material("Tape", "#e3cfa4", 0.3)
o = empty("Cardboard"); bm = bmesh.new()
W, D, H, T = .15, .115, .17, .004
loft(bm, [ring(W, D, .004, 0, 0, 1), ring(W, D, .004, H, 0, 1), ring(W - T, D - T, .003, H, 0, 1), ring(W - T, D - T, .003, T, 0, 1)])
bm.faces.ensure_lookup_table()


def flap(hinge, along, out, length, angle):
    """hinge: middle of the fold; along: half of the fold line; out: direction away from the box."""
    c, a, u = Vector(hinge), Vector(along), Vector(out)
    d = u * math.cos(math.radians(angle)) + Vector((0, 0, 1)) * math.sin(math.radians(angle))
    n = d.cross(a.normalized()) * T
    q = [c - a, c + a, c + a * .985 + d * length, c - a * .985 + d * length]
    vs = [bm.verts.new(p) for p in q] + [bm.verts.new(p + n) for p in q]
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): bm.faces.new([vs[i] for i in f])


flap((0, -D, H), (W, 0, 0), (0, -1, 0), .105, -28); flap((0, D, H), (W, 0, 0), (0, 1, 0), .105, 38)
flap((W, 0, H), (0, D, 0), (1, 0, 0), .1, 12); flap((-W, 0, H), (0, D, 0), (-1, 0, 0), .1, 48)
make("CardboardBox", bm, CARD, 20, o)
bm = bmesh.new(); box(bm, 0, -D - .0008, .1, .022, .0012, .07, .0005); make("CardboardTape", bm, TAPE, 20, o)


# ---------- T-shirt: two panels sewn together, then dropped with cloth physics ----------
CLOTH = material("Cloth", "#2b477f", 0.92)
o = empty("Textile")
half = [(0, .30), (.045, .312), (.062, .335), (.10, .33), (.245, .238), (.205, .160), (.146, .205), (.146, 0), (0, 0)]


def inside(x, y):
    x = abs(x); c = False; j = len(half) - 1
    for i in range(len(half)):
        (xi, yi), (xj, yj) = half[i], half[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: c = not c
        j = i
    return c


STEP = .0072
bm = bmesh.new(); grid = {}
nx, ny = int(.25 / STEP), int(.34 / STEP)
for side in (0, 1):
    for i in range(-nx, nx + 1):
        for k in range(0, ny + 1):
            if inside(i * STEP, k * STEP + 1e-4): grid[side, i, k] = bm.verts.new((i * STEP, (-.006, .006)[side], k * STEP))
    for (s, i, k) in [g for g in grid if g[0] == side]:
        q = [grid.get((s, i, k)), grid.get((s, i + 1, k)), grid.get((s, i + 1, k + 1)), grid.get((s, i, k + 1))]
        if all(q): bm.faces.new(q if side == 0 else q[::-1])


def snap(x, y):
    """Closest point of the outline: turns the stair-step edge of the grid into a clean cut."""
    best = None
    for (x0, y0), (x1, y1) in zip(half, half[1:]):
        d = Vector((x1 - x0, y1 - y0)); t = max(0, min(1, (Vector((abs(x) - x0, y - y0))).dot(d) / d.length_squared))
        q = Vector((x0, y0)) + d * t; e = (q - Vector((abs(x), y))).length
        if best is None or e < best[0]: best = (e, q)
    return math.copysign(best[1].x, x) if x else 0, best[1].y


bm.verts.ensure_lookup_table()
edge = [(i, k) for (s, i, k), v in grid.items() if s == 0 and v.is_boundary]
opened = lambda i, k: k <= 1 or (abs(i * STEP) < .06 and k * STEP > .28) or (abs(i * STEP) > .185 and k * STEP < .25)
for (i, k) in edge:
    x, z = snap(i * STEP, k * STEP)
    for s in (0, 1): grid[s, i, k].co.x = x; grid[s, i, k].co.z = z
for (i, k) in edge:             # seams: everywhere but the neck, the hem and the ends of the sleeves
    if not opened(i, k):
        for s in (0, 1): grid[s, i, k].co.y = 0
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
for side in (0, 1):             # snapped corners that landed almost on top of each other
    rim = {v for (sd, i, k), v in grid.items() if sd == side and (i, k) in set(edge) and v.is_valid}
    bmesh.ops.remove_doubles(bm, verts=list(rim), dist=STEP * .75)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new("Shirt"); bm.to_mesh(me); bm.free()
shirt = bpy.data.objects.new("TextileShirt", me); scene.collection.objects.link(shirt); me.materials.append(CLOTH)
pins = shirt.vertex_groups.new(name="pin")   # held by two fingers, off-centre: that is what makes the folds
for v in me.vertices:
    if (Vector((v.co.x, v.co.z)) - Vector((-.085, .315))).length < .022 or (Vector((v.co.x, v.co.z)) - Vector((.07, .32))).length < .022: pins.add([v.index], 1, "REPLACE")
key = shirt.shape_key_add(name="Basis"); squeeze = shirt.shape_key_add(name="squeeze")
for v in me.vertices:
    if v.co.z > .28: squeeze.data[v.index].co.x = v.co.x * .62
squeeze.value = 0; squeeze.keyframe_insert("value", frame=1); squeeze.value = 1; squeeze.keyframe_insert("value", frame=30)
cl = shirt.modifiers.new("cloth", "CLOTH"); st = cl.settings
st.quality = 8; st.mass = .25; st.tension_stiffness = 18; st.compression_stiffness = 12; st.bending_stiffness = .25; st.vertex_group_mass = "pin"
st.use_pressure = True; st.uniform_pressure_force = .12
cl.collision_settings.use_self_collision = True; cl.collision_settings.self_distance_min = .003; cl.collision_settings.distance_min = .003
cl.point_cache.frame_end = 70
for f in range(1, 71): scene.frame_set(f)
ev = shirt.evaluated_get(bpy.context.evaluated_depsgraph_get()); done = bpy.data.meshes.new_from_object(ev)
bpy.data.objects.remove(shirt)
bm = bmesh.new(); bm.from_mesh(done)
bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=.55, use_axis_x=True, use_axis_y=True, use_axis_z=True)
make("TextileShirt", bm, CLOTH, 180, o)
CLOTH.use_backface_culling = False


# ---------- used cooking oil, in a jug ----------
JUG = material("Jug", "#e9e4d2", 0.18, 0, 0.36)
OIL = material("Oil", "#b06a10", 0.12, 0, 0.94)
REDCAP = material("OilCap", "#c62f24", 0.4)
o = empty("Oil"); bm = bmesh.new()
J = [(.055, .045, .02, .0), (.068, .056, .024, .008), (.07, .058, .024, .02), (.07, .058, .024, .17), (.066, .054, .024, .195), (.05, .042, .02, .222), (.03, .028, .016, .24), (.024, .024, .0235, .25), (.024, .024, .0235, .27)]
loft(bm, [ring(a, b, r, z) for a, b, r, z in J])
tube(bm, [(.02, 0, .243), (.045, 0, .262), (.075, 0, .262), (.09, 0, .245), (.092, 0, .2), (.086, 0, .16), (.066, 0, .145)], .0095)
make("OilJug", bm, JUG, 40, o)
bm = bmesh.new(); loft(bm, [ring(a - .004, b - .004, r, z) for a, b, r, z in [(.055, .045, .02, .006), (.068, .056, .022, .013), (.07, .058, .022, .024), (.07, .058, .022, .148)]]); make("OilInside", bm, OIL, 40, o)
bm = bmesh.new(); lathe(bm, [(0, .291), (.026, .291), (.029, .287), (.029, .264), (0, .264)], 36); make("OilCap", bm, REDCAP, 35, o)


# ---------- old phone and two batteries ----------
PHONE = material("Phone", "#23272b", 0.35, 0.3)
SCREEN = material("Screen", "#0a0d10", 0.06)
CRACK = material("Crack", "#c9d3da", 0.4)
KEY = material("PhoneFrame", "#8b9399", 0.3, 1)
BLACK = material("BatteryBlack", "#17191b", 0.4)
COPPER = material("BatteryCopper", "#c98a3c", 0.3, 0.9)
o = empty("Electronics"); bm = bmesh.new()


def slab(hx, hz, r, y0, y1, mat, cz=.15, e=.003):
    turn = lambda ps: [(x, z, y + cz) for x, y, z in ps]
    loft(bm, [turn(ring(hx - e, hz - e, r - e, y0)), turn(ring(hx, hz, r, y0 + e)), turn(ring(hx, hz, r, y1 - e)), turn(ring(hx - e, hz - e, r - e, y1))], mat=mat)


slab(.072, .146, .017, -.009, .009, 0); slab(.0735, .1475, .018, -.0045, .0045, 1); slab(.066, .139, .012, -.0101, -.0085, 2, e=.0006)
for x, z, hx in ((-.045, .262, .011),): slab(.024, .024, .008, .008, .0125, 0, .25)
rnd = random.Random(4); start = Vector((.028, .19))
for i in range(9):              # cracked screen
    a = i * .72 + rnd.random() * .4; p = start.copy(); L = .03 + rnd.random() * .06
    for k in range(3):
        q = p + Vector((math.cos(a), math.sin(a))) * L / 3
        if abs(q.x) > .064 or not .013 < q.y < .287: break
        n = Vector((-(q - p).y, (q - p).x)).normalized() * .0007
        bm.faces.new([bm.verts.new((u.x, -.0104, u.y)) for u in (p - n, q - n, q + n, p + n)]).material_index = 3
        p = q; a += rnd.uniform(-.35, .35)
make("ElectronicsPhone", bm, [PHONE, KEY, SCREEN, CRACK], 35, o)
for i, (x, y, tilt) in enumerate(((.108, .0, .10), (.146, -.03, -.06))):
    bm = bmesh.new()
    lathe(bm, [(0, 0), (.0185, 0), (.02, .002), (.02, .085)], 28, 0); lathe(bm, [(.02, .085), (.02, .116), (.0185, .118), (.0075, .118), (.0075, .124), (0, .124)], 28, 1)
    b = make(f"ElectronicsBattery{i + 1}", bm, [BLACK, COPPER], 35, o, (x, y, 0)); b.rotation_euler = (0, tilt, 0)

for ob in scene.objects:        # total size, printed as a check
    if ob.type == "MESH": print(f"{ob.name:22} {len(ob.data.polygons):6} faces  {tuple(round(d, 3) for d in ob.dimensions)}")

bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_apply=True, export_yup=True, export_animations=False, export_texcoords=False)

if PREVIEW:
    scene.render.engine = "CYCLES"; scene.cycles.samples = 48; scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y = 1500, 700; scene.view_settings.view_transform = "AgX"
    BODY.node_tree.nodes[0].inputs[0]; next(n for n in BODY.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (.02, .16, .6, 1)
    bpy.data.objects["BinLid"].rotation_euler = (math.radians(-100), 0, 0)
    for i, n in enumerate(("Plastic", "Aluminium", "Glass", "Cardboard", "Textile", "Oil", "Electronics")):
        e = bpy.data.objects[n]; e.location = (.62 + i % 4 * .42, 0, .52 if i < 4 else 0); e.rotation_euler = (0, 0, .35)
    bin_.rotation_euler = (0, 0, .45)
    w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .8
    sun = bpy.data.lights.new("s", "AREA"); sun.energy = 60; sun.size = 2; so = bpy.data.objects.new("s", sun); so.location = (-1, -3, 3); scene.collection.objects.link(so); so.rotation_euler = (math.radians(45), 0, math.radians(-18))
    cam = bpy.data.cameras.new("c"); cam.lens = 60; co = bpy.data.objects.new("c", cam); scene.collection.objects.link(co); co.location = (.85, -4.4, 1.15); co.rotation_euler = (math.radians(82), 0, 0); scene.camera = co
    scene.render.filepath = PREVIEW; bpy.ops.render.render(write_still=True)
