import bpy, bmesh, mathutils, math, os, struct, shutil
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

# ==============================================================================
# HK437 Front Lug / Handguard Mount Assembly v2 (True HK433/HK437 Mechanics!)
# Verified against:
#   - HK433 teardown video (16:22-16:47): front open C-hooks on lower receiver
#       hooking onto central protruding transverse hollow pivot stud (no flat plate!)
#   - Real-steel close-up (Image 3): symmetric upper diagonal Ø4mm roll pins
#       (71a rear-upper, 71b front-upper) + central protruding Ø8mm hollow pivot
#       stud nested inside a bottom-open U-window on upper receiver's recessed ears
#   - Patent DE102017002242A1 (Handschutzaufnahme 65 + twin Querstifte 71)
#   - Handguard bottom rail (Image 4): ZERO extra holes! Uses ONLY the existing
#       original Ø10.4mm counterbore at X=395.60mm with a single flush M5x12 bolt!
# ==============================================================================

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_BLEND = os.path.join(REPO_DIR, "Rifle_HK437_GripMount_BottomCap.blend")
OUT_DIR = os.path.join(REPO_DIR, "exports", "front_lug_mount_v1")
KIT_DIR = os.path.join(OUT_DIR, "Hardware_TrialPrint_Kit")

# Clean old exports so no stale v1 M3/Ø5 files linger
if os.path.exists(OUT_DIR):
    shutil.rmtree(OUT_DIR)
os.makedirs(KIT_DIR, exist_ok=True)

MM = 0.001
Y_MID = 0.164       # Exact rifle symmetry plane (mm)
Z_BARREL = 9.191    # Exact barrel axis Z (mm)

# ---- Locked v2 True-to-HK433/437 Coordinates (mm) ----
# 1) Twin upper Ø4.0mm flush cross-pins (71a rear-upper, 71b front-upper, Image 3!)
PIN71_X1 = 350.50
PIN71_X2 = 363.80
PIN71_Z  = -6.80
PIN71_D  = 4.00
PIN71_BORE_D = 4.20   # +0.10mm radial fit

# 2) Central protruding Ø8.0mm hollow lower-receiver pivot stud (Image 3 red box!)
PIVOT_X  = 357.15     # Exact midpoint of 71a & 71b -> symmetric isosceles triangle!
PIVOT_Z  = -13.40     # Distance to both 71a & 71b = 9.37mm -> 3.17mm solid meat!
PIVOT_D  = 8.00       # Hollow Ø8.0 x 29.4mm stud (|dY|<=14.70mm; drop-in Ø8 stainless dowel!)
PIVOT_BORE_D = 8.20   # +0.10mm radial fit in Block 65
PIVOT_CHOOK_D = 8.40  # +0.20mm radial slip fit in Lower Receiver inner blind C-hooks!

# 3) Handguard captive release pin (exact measured original pin center)
HGPIN_X  = 377.85
HGPIN_Z  = -14.63
HGPIN_D  = 7.00
HGPIN_BORE_D = 7.40   # +0.20mm radial FDM slip fit
DETENT_DY = +8.20     # Rifle LEFT (+Y) wall detent bore (press RIGHT -Y -> push LEFT +Y 15.4mm)

# 4) Handguard SINGLE original bottom counterbore hole (Image 4, X=395.60mm, Ø10.4mm)
M5_X = 395.60

bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
print(f"Loaded baseline: {SRC_BLEND} ({len(bpy.data.objects)} objects)")

COL = bpy.data.objects["437.011"].users_collection[0] if bpy.data.objects["437.011"].users_collection else bpy.context.scene.collection


def w_pt(x_mm, y_mm, z_mm):
    return Vector((x_mm * MM, y_mm * MM, z_mm * MM))


def finalize_bm(bm):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bm.normal_update()
    return bm


def bake_world_transform(obj):
    if obj.matrix_world != Matrix.Identity(4):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        bm.to_mesh(obj.data)
        bm.free()
        obj.matrix_world = Matrix.Identity(4)
        obj.data.update()


def new_obj_from_bm(name, bm, replace_obj=None):
    finalize_bm(bm)
    if replace_obj is not None:
        bm.to_mesh(replace_obj.data)
        replace_obj.data.update()
        replace_obj.matrix_world = Matrix.Identity(4)
        bm.free()
        return replace_obj
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    COL.objects.link(ob)
    return ob


def apply_bool(target_obj, cutter_bm, op='DIFFERENCE', solver='MANIFOLD'):
    finalize_bm(cutter_bm)
    me = bpy.data.meshes.new("_tmp_bool")
    cutter_bm.to_mesh(me)
    cutter_bm.free()
    cob = bpy.data.objects.new("_tmp_bool", me)
    COL.objects.link(cob)
    cob.matrix_world = Matrix.Identity(4)
    mod = target_obj.modifiers.new("_tmp_mod", 'BOOLEAN')
    mod.operation = op
    mod.solver = solver
    mod.object = cob
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cob, do_unlink=True)
    bpy.data.meshes.remove(me, do_unlink=True)


def make_box_bm(x0, x1, y0, y1, z0, z1):
    bm = bmesh.new()
    pts = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    vs = [bm.verts.new(w_pt(*p)) for p in pts]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)]:
        bm.faces.new([vs[i] for i in f])
    return finalize_bm(bm)


def make_loft_bm(rings_pts):
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in r] for r in rings_pts]
    n = len(rings[0])
    for k in range(len(rings) - 1):
        rA, rB = rings[k], rings[k + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((rA[i], rA[j], rB[j], rB[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return finalize_bm(bm)


def make_extruded_xz_bm(xz_pts, y0, y1):
    r0 = [w_pt(x, y0, z) for (x, z) in xz_pts]
    r1 = [w_pt(x, y1, z) for (x, z) in xz_pts]
    return make_loft_bm([r0, r1])


def make_extruded_yz_bm(yz_pts, x0, x1):
    r0 = [w_pt(x0, y, z) for (y, z) in yz_pts]
    r1 = [w_pt(x1, y, z) for (y, z) in yz_pts]
    return make_loft_bm([r0, r1])


def make_cyl_y_bm(cx, cz, r, y0, y1, n_seg=48):
    rings = []
    for y in (y0, y1):
        rings.append([w_pt(cx + r * math.cos(2 * math.pi * i / n_seg), y, cz + r * math.sin(2 * math.pi * i / n_seg)) for i in range(n_seg)])
    return make_loft_bm(rings)


def make_cyl_z_bm(cx, cy, r, z0, z1, n_seg=48):
    rings = []
    for z in (z0, z1):
        rings.append([w_pt(cx + r * math.cos(2 * math.pi * i / n_seg), cy + r * math.sin(2 * math.pi * i / n_seg), z) for i in range(n_seg)])
    return make_loft_bm(rings)


def make_revolved_z_bm(cx, cy, r_z_profile, n_seg=48):
    rings = []
    for r, z in r_z_profile:
        rings.append([w_pt(cx + r * math.cos(2 * math.pi * i / n_seg), cy + r * math.sin(2 * math.pi * i / n_seg), z) for i in range(n_seg)])
    return make_loft_bm(rings)


def make_revolved_y_bm(cx, cz, r_y_profile, n_seg=48):
    rings = []
    for r, y in r_y_profile:
        rings.append([w_pt(cx + r * math.cos(2 * math.pi * i / n_seg), y, cz + r * math.sin(2 * math.pi * i / n_seg)) for i in range(n_seg)])
    return make_loft_bm(rings)


def make_iso_thread_z_bm(cx, cy, d_maj, pitch, z0, z1, is_internal=False, n_seg=48, lead_taper=0.45):
    """TRUE 60-deg ISO metric right-hand helical thread along +Z at (cx, cy)."""
    r_maj = d_maj * 0.5
    r_min = r_maj - 0.541266 * pitch
    length = z1 - z0
    n_slices = max(16, int(math.ceil(length / (pitch / 8.0))))
    z_vals = [z0 + length * (k / n_slices) for k in range(n_slices + 1)]

    def iso_profile(phase):
        p = phase % 1.0
        if p < 0.125:
            return 1.0
        elif p < 0.4375:
            return 1.0 - (p - 0.125) / 0.3125
        elif p < 0.6875:
            return 0.0
        else:
            return (p - 0.6875) / 0.3125

    rings = []
    for z in z_vals:
        fade = 1.0
        if not is_internal and lead_taper > 0:
            fade = max(0.0, min(1.0, (z - z0) / lead_taper, (z1 - z) / lead_taper))
        ring = []
        for i in range(n_seg):
            ang = 2.0 * math.pi * i / n_seg
            phase = (z / pitch) + (ang / (2.0 * math.pi))
            r = r_min + (r_maj - r_min) * (iso_profile(phase) * fade)
            ring.append(w_pt(cx + r * math.cos(ang), cy + r * math.sin(ang), z))
        rings.append(ring)
    return make_loft_bm(rings)


def make_hex_prism_z_bm(cx, cy, across_flats, z0, z1):
    r = across_flats / math.sqrt(3.0)
    rings = []
    for z in (z0, z1):
        rings.append([w_pt(cx + r * math.cos(math.radians(60 * k + 30)), cy + r * math.sin(math.radians(60 * k + 30)), z) for k in range(6)])
    return make_loft_bm(rings)


def make_u_window_y_bm(cx, cz, r, z_bot, y0, y1, n_arc=24):
    """Bottom-open rounded-top U-window solid along Y axis (for Image 3 upper ear cutout around Ø8 stud!)."""
    pts = [(cx + r, z_bot), (cx + r, cz)]
    for i in range(1, n_arc):
        a = math.pi * i / n_arc
        pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    pts.extend([(cx - r, cz), (cx - r, z_bot)])
    return make_extruded_xz_bm(pts, y0, y1)


def make_chook_slot_y_bm(cx, cz, r, x_open_end, y0, y1, n_arc=24):
    """Forward-opening (+X) rounded-back C-hook slot solid along Y axis (for Lower Receiver inner blind C-hooks!)."""
    pts = [(x_open_end, cz - r), (cx, cz - r)]
    # Semicircle around the rear (-X) side from -90 deg -> -270 deg (+90 deg)
    for i in range(1, n_arc):
        a = -0.5 * math.pi - math.pi * (i / n_arc)
        pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    pts.extend([(cx, cz + r), (x_open_end, cz + r)])
    return make_extruded_xz_bm(pts, y0, y1)


def check_mesh(name, obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    vol = bm.calc_volume(signed=True) * 1e9
    v_cnt, f_cnt = len(bm.verts), len(bm.faces)
    bm.free()
    print(f"  [CHECK] {name:38s}: V={v_cnt:6d}, F={f_cnt:6d}, nm={nm}, vol={vol:10.1f} mm^3")
    assert nm == 0, f"{name} non-manifold edges: {nm}"
    assert vol > 0, f"{name} non-positive volume: {vol}"


def export_binary_stl(obj, filepath):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    n_tris = len(bm.faces)
    header = f"HK437 {obj.name} binary STL".encode("ascii", "ignore")[:80].ljust(80, b" ")
    with open(filepath, "wb") as f:
        f.write(header)
        f.write(struct.pack("<I", n_tris))
        for face in bm.faces:
            n = face.normal
            v0, v1, v2 = face.verts[0].co, face.verts[1].co, face.verts[2].co
            f.write(struct.pack(
                "<12fH",
                n.x, n.y, n.z,
                v0.x, v0.y, v0.z,
                v1.x, v1.y, v1.z,
                v2.x, v2.y, v2.z,
                0
            ))
    bm.free()
    actual_sz = os.path.getsize(filepath)
    expected_sz = 84 + 50 * n_tris
    assert actual_sz == expected_sz, f"STL size mismatch for {filepath}: {actual_sz} != {expected_sz}"
    print(f"  [EXPORT] {os.path.basename(filepath):44s}: {n_tris:6d} tris, {actual_sz:9,d} bytes OK")


# ==============================================================================
# STEP 1: 437.009 UPPER RECEIVER — REPAIR + IMAGE-3 RECESSED EARS W/ U-WINDOW & TWIN Ø4 BORES
# ==============================================================================
print("\n=== STEP 1: Upgrading 437.009 (Upper Receiver) with Image-3 U-Window Recessed Ears ===")
o09 = bpy.data.objects["437.009"]

# 1A. Surgical repair of pre-existing non-manifold edges + float32-safe rear quad-fan diagonal fix
bm09 = bmesh.new()
bm09.from_mesh(o09.data)
bnd_e = [e for e in bm09.edges if len(e.link_faces) == 1]
if len(bnd_e) == 3:
    bm09.faces.new(list(set(v for e in bnd_e for v in e.verts)))
bm09.normal_update()
mul_e = set(e for e in bm09.edges if len(e.link_faces) == 4)
if mul_e:
    mul_v = set(v for e in mul_e for v in e.verts)
    v_out = {}
    for v in mul_v:
        v_out[v] = bm09.verts.new(v.co + Vector((0.0, -2.5e-5, 0.0)))
        v.co.y += 2.5e-5
    rewire = []
    for f in list(bm09.faces):
        if any(v in v_out for v in f.verts):
            if f.calc_center_median().y < -0.0160 or f.normal.y < -0.5:
                rewire.append(f)
    for f in rewire:
        new_vs = [v_out.get(v, v) for v in f.verts]
        bm09.faces.remove(f)
        bm09.faces.new(new_vs)
    for e in list(bm09.edges):
        if not e.link_faces:
            bm09.edges.remove(e)
bmesh.ops.recalc_face_normals(bm09, faces=bm09.faces[:])
bm09.normal_update()
bmesh.ops.triangulate(bm09, faces=bm09.faces[:])
bm09.normal_update()
diag_mul = [e for e in bm09.edges if len(e.link_faces) == 4]
for e in diag_mul:
    pos_faces = [f for f in e.link_faces if f.normal.x > 0.0]
    if len(pos_faces) == 2:
        f1, f2 = pos_faces
        u, v = e.verts[0], e.verts[1]
        o1 = [x for x in f1.verts if x not in (u, v)][0]
        o2 = [x for x in f2.verts if x not in (u, v)][0]
        fv = list(f1.verts)
        iu = fv.index(u)
        loop = [u, o2, v, o1] if fv[(iu + 1) % 3] == v else [v, o2, u, o1]
        vc = bm09.verts.new((u.co + v.co + o1.co + o2.co) * 0.25 + Vector((2.5e-5, 0.0, 0.0)))
        bm09.faces.remove(f1)
        bm09.faces.remove(f2)
        for i in range(4):
            bm09.faces.new((loop[i], loop[(i + 1) % 4], vc))
bmesh.ops.recalc_face_normals(bm09, faces=bm09.faces[:])
bm09.normal_update()
bm09.to_mesh(o09.data)
o09.data.update()
bm09.free()
bake_world_transform(o09)
check_mesh("437.009 (Repaired Baseline)", o09)

# 1B. Build Image-3 inward-stepped downward ears (|dY| = [9.40, 12.20], thickness = 2.80mm!)
#     - Recessed 4.71mm inward from outer smooth skin (16.91mm) -> gives room for 4.4mm thick lower C-hook cheeks!
#     - Upper weld bridge (Z=-2.99..+4.50, |dY|=10.60..15.20) anchors integrally inside 437.009 wall (13.91..16.91),
#       clearing Ø20.2 barrel (R=10.10 at Z=9.191) by >= +1.49mm and leaving 1.71mm untouched outer smooth skin!
#     - Rear edge X=348.35 clears BarrelExt_02 (X<=348.00) cleanly!
#     - Front edge X=367.50 houses front-upper pin 71b (363.80, -6.80) with 1.60mm front wall -> extend to 368.20 (2.30mm wall)!
ear_lower_xz = [
    (348.35, -14.80),
    (367.20, -14.80),
    (368.20, -13.80),
    (368.20,  -2.20),
    (348.35,  -2.20),
]
ear_weld_xz = [
    (348.35, -2.99),
    (368.20, -2.99),
    (368.20, +4.50),
    (348.35, +4.50),
]
for side in (-1.0, +1.0):
    # Lower ear body (Z=-14.80..-2.20, |dY|=9.40..12.20)
    ya, yb = sorted([Y_MID + side * 9.40, Y_MID + side * 12.20])
    apply_bool(o09, make_extruded_xz_bm(ear_lower_xz, ya, yb), op='UNION', solver='MANIFOLD')
    # Stepped transition shoulder inside upper receiver floor (Z=-2.99..-1.80, |dY|=9.40..14.50)
    sa, sb = sorted([Y_MID + side * 9.40, Y_MID + side * 14.50])
    apply_bool(o09, make_box_bm(348.35, 368.20, sa, sb, -2.99, -1.50), op='UNION', solver='MANIFOLD')
    # Upper vertical weld bridge inside side wall (|dY|=10.60..15.20 clears barrel by +1.49mm!)
    wa, wb = sorted([Y_MID + side * 10.60, Y_MID + side * 15.20])
    apply_bool(o09, make_extruded_xz_bm(ear_weld_xz, wa, wb), op='UNION', solver='MANIFOLD')

# 1C. Cut Image-3 U-Window around central Ø8mm pivot stud (R=4.60mm centered at (357.15, -13.40))
#     and twin Ø4.20mm horizontal cross-pin bores (71a @ 350.50, 71b @ 363.80, Z=-6.80)!
for side in (-1.0, +1.0):
    ua, ub = sorted([Y_MID + side * 8.50, Y_MID + side * 13.00])
    apply_bool(o09, make_u_window_y_bm(PIVOT_X, PIVOT_Z, 4.65, -18.00, ua, ub, n_arc=24), op='DIFFERENCE', solver='MANIFOLD')
    for px in (PIN71_X1, PIN71_X2):
        apply_bool(o09, make_cyl_y_bm(px, PIN71_Z, PIN71_BORE_D * 0.5, ua, ub, n_seg=48), op='DIFFERENCE', solver='MANIFOLD')

check_mesh("437.009 (Upper + U-Window Ears)", o09)


# ==============================================================================
# STEP 2: 437.011 INDEPENDENT FRONT LUG BLOCK (HANDSCHUTZAUFNAHME 65) — NO BOTTOM LIP!
# ==============================================================================
print("\n=== STEP 2: Rebuilding 437.011 (Front Lug Block 65) matching Image 3 ===")
o11 = bpy.data.objects["437.011"]
bake_world_transform(o11)
check_mesh("437.011 (Original Baseline)", o11)

# 2A. Trim top seam below 437.009 (exact +0.25mm clearance everywhere) & front face at X=386.56
top_trim_xz = [
    (340.0, -3.25),
    (369.8, -3.25),
    (373.6, -1.22),
    (390.0, -1.22),
    (390.0, +5.00),
    (340.0, +5.00),
]
apply_bool(o11, make_extruded_xz_bm(top_trim_xz, Y_MID - 20.0, Y_MID + 20.0), op='DIFFERENCE', solver='MANIFOLD')
apply_bool(o11, make_box_bm(386.56, 392.0, Y_MID - 20.0, Y_MID + 20.0, -30.0, 5.0), op='DIFFERENCE', solver='MANIFOLD')

# 2B. Cleanly remove old rear bottom lip (X < 363.8) and rear side shells where Upper U-ears & Lower C-hook cheeks sit!
#     - For X < 368.45 (entire upper ear span!), cut outside |dY|=9.20mm for Z > -15.20mm (gives +0.20mm bay for Upper ears |dY|=9.40..12.20!)
#     - For X < 364.20 (entire lower cheek & C-hook span!), cut EVERYTHING outside |dY|=9.20mm (clean open side cheeks for Lower C-hooks!)
#     - Also cut old protruding thin rear bottom lip behind X=351.80 so Block 65 rear profile cleanly matches Image 3!
for side in (-1.0, +1.0):
    ea, eb = sorted([Y_MID + side * 9.20, Y_MID + side * 20.00])
    apply_bool(o11, make_box_bm(340.0, 368.45, ea, eb, -15.20, +5.00), op='DIFFERENCE', solver='MANIFOLD')
    apply_bool(o11, make_box_bm(340.0, 364.20, ea, eb, -26.00, -14.50), op='DIFFERENCE', solver='MANIFOLD')
# Trim old empty rear bottom shelf behind X=351.80 (no flat Hook-in plate anymore!)
apply_bool(o11, make_box_bm(340.0, 351.80, Y_MID - 20.0, Y_MID + 20.0, -26.00, -17.80), op='DIFFERENCE', solver='MANIFOLD')

# 2C. Union clean solid core of Block 65 (matching Image 3 compact, heavy-duty silhouette!):
#     - Rear pin & pivot-stud solid core (|dY|<=9.20, width 18.40mm!):
#       Houses 71a (350.5, -6.8), 71b (363.8, -6.8), AND central Ø8 pivot stud (357.15, -13.40)
#       with massive solid walls all around (>= 3.17mm between bores, >= 4.0mm below Ø8 stud!)
core65_xz = [
    (352.00, -20.80),
    (371.00, -20.80),
    (371.00,  -2.00),
    (348.45,  -2.00),
    (348.45, -14.50),
    (351.00, -19.80),
]
apply_bool(o11, make_extruded_xz_bm(core65_xz, Y_MID - 9.20, Y_MID + 9.20), op='UNION', solver='MANIFOLD')

#     - Purely INTERNAL front anti-twist top saddle ears (X=369.0..381.5, |dY|=10.70..13.65, Z=-2.40..+4.20)
#       Hugs inside of 437.009 U-channel (+0.26mm gap), ZERO exterior holes!
saddle_xz = [
    (369.00, -2.40),
    (381.50, -2.40),
    (381.50, +3.40),
    (380.50, +4.20),
    (370.00, +4.20),
    (369.00, +3.40),
]
for side in (-1.0, +1.0):
    sa, sb = sorted([Y_MID + side * 10.70, Y_MID + side * 13.65])
    apply_bool(o11, make_extruded_xz_bm(saddle_xz, sa, sb), op='UNION', solver='MANIFOLD')

# 2D. Cut ALL functional bores & pockets into Block 65:
#     (i) Twin upper Ø4.20mm cross-pin bores (71a & 71b)
for px in (PIN71_X1, PIN71_X2):
    apply_bool(o11, make_cyl_y_bm(px, PIN71_Z, PIN71_BORE_D * 0.5, Y_MID - 12.0, Y_MID + 12.0, n_seg=48), op='DIFFERENCE', solver='MANIFOLD')

#     (ii) Central Ø8.20mm through-bore for lower-receiver protruding pivot stud (357.15, -13.40)
apply_bool(o11, make_cyl_y_bm(PIVOT_X, PIVOT_Z, PIVOT_BORE_D * 0.5, Y_MID - 12.0, Y_MID + 12.0, n_seg=48), op='DIFFERENCE', solver='MANIFOLD')

#     (iii) Front stepped handguard lock pocket for 10B (X=370.50..388.0, |dY|<=5.20, Z=-21.00..-7.40)
apply_bool(o11, make_box_bm(370.50, 388.00, Y_MID - 5.20, Y_MID + 5.20, -21.00, -7.40), op='DIFFERENCE', solver='MANIFOLD')

#     (iv) Handguard captive release pin bore Ø7.40mm at (377.85, -14.63) + clean side recess flats at |dY|=10.20
apply_bool(o11, make_cyl_y_bm(HGPIN_X, HGPIN_Z, HGPIN_BORE_D * 0.5, Y_MID - 18.0, Y_MID + 18.0, n_seg=48), op='DIFFERENCE', solver='MANIFOLD')
for side in (-1.0, +1.0):
    ra, rb = sorted([Y_MID + side * 10.20, Y_MID + side * 18.00])
    apply_bool(o11, make_cyl_y_bm(HGPIN_X, HGPIN_Z, 4.10, ra, rb, n_seg=48), op='DIFFERENCE', solver='MANIFOLD')

#     (v) Left-wall (+Y) vertical spring detent bore Ø3.40mm + TRUE 60-deg ISO M4x0.7 top plug thread
det_y = Y_MID + DETENT_DY
apply_bool(o11, make_cyl_z_bm(HGPIN_X, det_y, 1.70, -13.50, -5.00, n_seg=36), op='DIFFERENCE', solver='MANIFOLD')
bm_m4_tap = make_iso_thread_z_bm(HGPIN_X, det_y, d_maj=4.20, pitch=0.70, z0=-5.50, z1=-0.80, is_internal=True, n_seg=40)
apply_bool(o11, bm_m4_tap, op='DIFFERENCE', solver='MANIFOLD')

check_mesh("437.011 (Front Lug Block 65 v2)", o11)


# ==============================================================================
# STEP 3: 437.012 LOWER RECEIVER — NO FLAT PLATE! CLOSED-EXTERIOR INNER BLIND C-HOOKS!
# ==============================================================================
print("\n=== STEP 3: Upgrading 437.012 (Lower Receiver) with HK433/437 Inner Blind C-Hooks ===")
o12 = bpy.data.objects["437.012"]
bake_world_transform(o12)
check_mesh("437.012 (Baseline w/ Pad & GripTang)", o12)

# 3A. Carve clean open center bay between front cheeks (X > 343.60, |dY| < 12.50 -> leaves 4.40mm thick solid front cheeks!)
#     Also clear BarrelExt_02 (X in [333, 348.5], |dY|<=13.2, Z>=-6.50) and trim top seam below Upper (Z <= -3.22)!
apply_bool(o12, make_box_bm(343.60, 368.00, Y_MID - 12.50, Y_MID + 12.50, -25.00, +10.00), op='DIFFERENCE', solver='MANIFOLD')
apply_bool(o12, make_box_bm(333.00, 348.50, Y_MID - 13.20, Y_MID + 13.20, -6.50, +10.00), op='DIFFERENCE', solver='MANIFOLD')
apply_bool(o12, make_box_bm(340.00, 368.00, Y_MID - 20.00, Y_MID + 20.00, -3.22, +10.00), op='DIFFERENCE', solver='MANIFOLD')
apply_bool(o12, make_box_bm(348.20, 368.00, Y_MID - 20.00, Y_MID + 20.00, -25.00, -20.55), op='DIFFERENCE', solver='MANIFOLD')

# 3B. Thicken left & right front cheeks INWARD to full 4.40mm solid wall (|dY| = [12.50, 16.72])
#     strictly INSIDE 437.012's untouched exterior silhouette (zero outer visual change!)
#     Lower jaw extends forward to X=361.50 below stud (-20.4..-17.6), upper jaw to X=359.50 above stud (-9.2..-3.25)!
cheek_solid_xz = [
    (338.00, -20.45),
    (361.00, -20.45),
    (361.00, -17.50),
    (362.00, -13.40),
    (361.00,  -9.50),
    (359.20,  -7.00),
    (357.20,  -4.50),
    (355.20,  -3.25),
    (338.00,  -3.25),
]
for side in (-1.0, +1.0):
    ca, cb = sorted([Y_MID + side * 12.50, Y_MID + side * 16.72])
    apply_bool(o12, make_extruded_xz_bm(cheek_solid_xz, ca, cb), op='UNION', solver='MANIFOLD')

# 3C. Carve the forward-opening (+X) INNER BLIND C-HOOK GROOVES into BOTH thick cheeks!
#     - Depth: |dY| = 12.00..14.90mm (2.40mm deep blind hook pocket inside 12.50..16.90mm cheek,
#       leaving 2.00mm COMPLETELY CLOSED & SMOOTH outer wall — ZERO external holes!)
#     - Centered at (PIVOT_X=357.15, PIVOT_Z=-13.40), bore Ø8.40mm (R=4.20mm -> +0.20mm slip fit on Ø8.00 stud!)
#     - Open forward (+X) to X=368.0mm so lower hooks straight onto stud and rotates up to close!
for side in (-1.0, +1.0):
    ha, hb = sorted([Y_MID + side * 12.00, Y_MID + side * 14.90])
    apply_bool(o12, make_chook_slot_y_bm(PIVOT_X, PIVOT_Z, PIVOT_CHOOK_D * 0.5, 368.00, ha, hb, n_arc=24), op='DIFFERENCE', solver='MANIFOLD')
    # Ensure clean inner clearance for any outer lip > 12.50 that might clip Block 65's front step (X >= 363.95, |dY|<=15.0)
    fa, fb = sorted([Y_MID + side * 12.00, Y_MID + side * 15.20])
    apply_bool(o12, make_box_bm(363.80, 368.00, fa, fb, -21.00, -3.00), op='DIFFERENCE', solver='MANIFOLD')

check_mesh("437.012 (Lower + Inner Blind C-Hooks)", o12)


# ==============================================================================
# STEP 4: 437.010 HANDGUARD — ZERO EXTRA HOLES! PIERCE ONLY ORIGINAL X=395.60 HOLE!
# ==============================================================================
print("\n=== STEP 4: Upgrading 437.010 (Handguard) — ONLY piercing existing Ø10.4mm hole ===")
o10 = bpy.data.objects["437.010"]
bake_world_transform(o10)
check_mesh("437.010 (Original Baseline)", o10)

# Pierce ONLY the 0.72mm thin bottom web (Z=-18.78..-18.06) inside the existing Ø10.40mm counterbore at X=395.60!
# Zero exterior modification to the bottom Picatinny rail!
apply_bool(o10, make_cyl_z_bm(M5_X, Y_MID, 2.70, -19.50, -17.00, n_seg=48), op='DIFFERENCE', solver='MANIFOLD')

check_mesh("437.010 (Handguard - Original Hole Only)", o10)


# ==============================================================================
# STEP 5: 10B INDEPENDENT REPLACEABLE HANDGUARD REAR LOCK BLOCK (SINGLE M5 NUT!)
# ==============================================================================
print("\n=== STEP 5: Building 10B_HG_RearLockBlock (Single Original-Hole M5 Anchor) ===")
# Rear locking tongue: X=[370.70, 386.66], Z=[-20.80, -7.60], width 10.00mm (|dY|<=5.00)
tongue10b_xz = [
    (371.70, -20.80),
    (386.66, -20.80),
    (386.66,  -7.60),
    (371.70,  -7.60),
    (370.70,  -8.60),
    (370.70, -19.80),
]
ob_10b = new_obj_from_bm("10B_HG_RearLockBlock", make_extruded_xz_bm(tongue10b_xz, Y_MID - 5.00, Y_MID + 5.00))

# Front anchor body (X=[386.96, 408.00]):
#   - Self-centering chamfered V-block bottom hugging 437.010 inner floor (|dY|=3.90@Z=-17.90 -> 5.00@Z=-16.80..-13.00)
#   - Widened upper M5 nut-housing flange (|dY|=6.80 -> 13.60mm wide at Z=-10.00..-6.40, clearing 437.010 |dY|=8.07 by +1.27mm!)
body10b_yz = [
    (Y_MID - 3.90, -17.90),
    (Y_MID + 3.90, -17.90),
    (Y_MID + 5.00, -16.80),
    (Y_MID + 5.00, -13.00),
    (Y_MID + 5.50, -11.00),
    (Y_MID + 6.80,  -9.70),
    (Y_MID + 6.80,  -6.40),
    (Y_MID - 6.80,  -6.40),
    (Y_MID - 6.80,  -9.70),
    (Y_MID - 5.50, -11.00),
    (Y_MID - 5.00, -13.00),
    (Y_MID - 5.00, -16.80),
]
apply_bool(ob_10b, make_extruded_yz_bm(body10b_yz, 386.96, 408.00), op='UNION', solver='MANIFOLD')

# Smooth bridge across X=385.50..388.50 strictly inside chamfered V-profile
bridge10b_yz = [
    (Y_MID - 3.90, -17.90),
    (Y_MID + 3.90, -17.90),
    (Y_MID + 4.95, -16.80),
    (Y_MID + 4.95,  -7.65),
    (Y_MID - 4.95,  -7.65),
    (Y_MID - 4.95, -16.80),
]
apply_bool(ob_10b, make_extruded_yz_bm(bridge10b_yz, 385.50, 388.50), op='UNION', solver='MANIFOLD')

# Cut Ø7.40mm transverse handguard lock pin bore at (377.85, -14.63)
apply_bool(ob_10b, make_cyl_y_bm(HGPIN_X, HGPIN_Z, HGPIN_BORE_D * 0.5, Y_MID - 8.0, Y_MID + 8.0, n_seg=48), op='DIFFERENCE', solver='MANIFOLD')

# Cut SINGLE vertical M5 bolt bore (Ø5.40mm) + top-drop DIN 562 M5 captive square nut pocket (8.40 x 8.40mm, floor Z=-10.00!)
# Side wall on BOTH sides of M5 nut pocket = 6.80 - 4.20 = 2.60mm solid!
apply_bool(ob_10b, make_cyl_z_bm(M5_X, Y_MID, 2.70, -19.00, -9.50, n_seg=48), op='DIFFERENCE', solver='MANIFOLD')
apply_bool(ob_10b, make_box_bm(M5_X - 4.20, M5_X + 4.20, Y_MID - 4.20, Y_MID + 4.20, -10.00, -5.50), op='DIFFERENCE', solver='MANIFOLD')

check_mesh("10B_HG_RearLockBlock (v2 Single M5)", ob_10b)


# ==============================================================================
# STEP 6: HARDWARE TRIAL-PRINT KIT v2 (DROP-IN REPLACEABLE WITH REAL HARDWARE!)
# ==============================================================================
print("\n=== STEP 6: Building Printable Trial Hardware Kit v2 ===")

# 6A. Twin Ø4.00 x 24.20mm Flush Hollow Roll Pins (71a rear-upper & 71b front-upper, Image 3!)
def make_pin71_obj(name, px):
    prof = [
        (1.50, Y_MID - 12.10),
        (2.00, Y_MID - 11.60),
        (2.00, Y_MID + 11.60),
        (1.50, Y_MID + 12.10),
    ]
    ob = new_obj_from_bm(name, make_revolved_y_bm(px, PIN71_Z, prof, n_seg=48))
    apply_bool(ob, make_cyl_y_bm(px, PIN71_Z, 0.90, Y_MID - 14.0, Y_MID + 14.0, n_seg=32), op='DIFFERENCE', solver='MANIFOLD')
    return ob

ob_pin71a = make_pin71_obj("Pin_71a_D4x24_2", PIN71_X1)
ob_pin71b = make_pin71_obj("Pin_71b_D4x24_2", PIN71_X2)
check_mesh("Pin_71a_D4x24_2", ob_pin71a)
check_mesh("Pin_71b_D4x24_2", ob_pin71b)

# 6B. Central Protruding Ø8.00 x 29.40mm Hollow Lower-Receiver Pivot Stud (Image 3 red box!)
#     Sticks out symmetrically to |dY|=14.70mm inside Lower Receiver's 14.90mm inner blind C-hooks!
pivot_prof = [
    (3.40, Y_MID - 14.70),
    (4.00, Y_MID - 14.10),
    (4.00, Y_MID + 14.10),
    (3.40, Y_MID + 14.70),
]
ob_pivot = new_obj_from_bm("Pin_65_LowerPivot_D8x29_4", make_revolved_y_bm(PIVOT_X, PIVOT_Z, pivot_prof, n_seg=48))
# Authentic Image-3 hollow cylindrical end bore Ø4.00mm
apply_bool(ob_pivot, make_cyl_y_bm(PIVOT_X, PIVOT_Z, 2.00, Y_MID - 16.0, Y_MID + 16.0, n_seg=36), op='DIFFERENCE', solver='MANIFOLD')
check_mesh("Pin_65_LowerPivot_D8x29_4", ob_pivot)

# 6C. Handguard Captive Cross-Pin Ø7.00 x 20.40mm (press RIGHT -Y -> push LEFT +Y 15.4mm to release)
hgpin_prof = [
    (2.90, Y_MID - 10.20),
    (3.50, Y_MID - 9.60),
    (3.50, Y_MID + 9.60),
    (2.90, Y_MID + 10.20),
]
ob_hgpin = new_obj_from_bm("Pin_65_HG_Captive_D7", make_revolved_y_bm(HGPIN_X, HGPIN_Z, hgpin_prof, n_seg=48))
apply_bool(ob_hgpin, make_box_bm(HGPIN_X - 1.65, HGPIN_X + 1.65, Y_MID - 7.20, Y_MID + 8.20, HGPIN_Z + 2.95, HGPIN_Z + 4.50), op='DIFFERENCE', solver='MANIFOLD')
for gdy in (+8.20, -7.20):
    dimple_prof = [
        (0.90, HGPIN_Z + 2.45),
        (1.65, HGPIN_Z + 3.20),
        (1.65, HGPIN_Z + 4.50),
    ]
    apply_bool(ob_hgpin, make_revolved_z_bm(HGPIN_X, Y_MID + gdy, dimple_prof, n_seg=32), op='DIFFERENCE', solver='MANIFOLD')
check_mesh("Pin_65_HG_Captive_D7", ob_hgpin)

# 6D. Detent Plunger Ø3.00mm & True 60-deg ISO M4x0.7 Flush Preload Set-Screw Plug
det_y_pos = Y_MID + DETENT_DY
plunger_prof = [
    (0.35, -12.00),
    (1.10, -11.50),
    (1.50, -10.80),
    (1.50,  -8.40),
    (0.80,  -8.40),
    (0.80,  -7.40),
]
ob_plunger = new_obj_from_bm("Detent_65_Plunger_D3", make_revolved_z_bm(HGPIN_X, det_y_pos, plunger_prof, n_seg=36))
check_mesh("Detent_65_Plunger_D3", ob_plunger)

bm_plug = make_iso_thread_z_bm(HGPIN_X, det_y_pos, d_maj=4.00, pitch=0.70, z0=-5.20, z1=-1.40, is_internal=False, n_seg=40, lead_taper=0.35)
ob_plug = new_obj_from_bm("Plug_65_Detent_M4x4", bm_plug)
apply_bool(ob_plug, make_hex_prism_z_bm(HGPIN_X, det_y_pos, 2.05, -3.20, -1.00), op='DIFFERENCE', solver='MANIFOLD')
check_mesh("Plug_65_Detent_M4x4", ob_plug)

# 6E. SINGLE Original-Hole M5x12 Flush Low-Head Socket Bolt + DIN 562 M5 Captive Square Nut (at X=395.60!)
#     Head Ø10.00 x 3.80mm sits 100% FLUSH inside existing Ø10.40 x 4.92mm counterbore (Z=-22.68..-18.88, +0.10mm below -18.78 seat!)
#     Shank Ø5.00 + TRUE 60-deg ISO M5x0.8 RH thread (-18.00..-6.60), 3.0mm hex drive socket!
m5_head_prof = [
    (4.60, -22.68),
    (5.00, -22.28),
    (5.00, -18.88),
    (2.50, -18.88),
    (2.50, -17.20),
]
ob_m5b = new_obj_from_bm("Bolt_10B_M5x12_Flush", make_revolved_z_bm(M5_X, Y_MID, m5_head_prof, n_seg=48))
bm_m5_th = make_iso_thread_z_bm(M5_X, Y_MID, d_maj=5.00, pitch=0.80, z0=-17.60, z1=-6.60, is_internal=False, n_seg=48, lead_taper=0.40)
apply_bool(ob_m5b, bm_m5_th, op='UNION', solver='MANIFOLD')
apply_bool(ob_m5b, make_hex_prism_z_bm(M5_X, Y_MID, 3.05, -23.00, -20.20), op='DIFFERENCE', solver='MANIFOLD')
check_mesh("Bolt_10B_M5x12_Flush", ob_m5b)

# DIN 562 M5 Square Nut (8.00 x 8.00 x 3.00mm, Z=-9.90..-6.90, +0.10mm above pocket floor -10.00!)
# TRUE 60-deg ISO M5x0.8 RH internal thread (+0.10mm radial FDM clearance -> D_maj = 5.20mm!)
ob_m5n = new_obj_from_bm("Nut_10B_M5_Square", make_box_bm(M5_X - 4.00, M5_X + 4.00, Y_MID - 4.00, Y_MID + 4.00, -9.90, -6.90))
bm_m5_tap = make_iso_thread_z_bm(M5_X, Y_MID, d_maj=5.20, pitch=0.80, z0=-10.50, z1=-6.30, is_internal=True, n_seg=48)
apply_bool(ob_m5n, bm_m5_tap, op='DIFFERENCE', solver='MANIFOLD')
check_mesh("Nut_10B_M5_Square", ob_m5n)


# ==============================================================================
# STEP 7: QUANTITATIVE VERIFICATION — BVH ZERO-OVERLAP, THREAD DUAL TESTS & KINEMATICS!
# ==============================================================================
print("\n=== STEP 7: Pairwise BVH Zero-Interference, Thread Dual Tests & Dual Kinematics ===")

def get_bvh(obj, extra_mat=None):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    mat = obj.matrix_world if extra_mat is None else (extra_mat @ obj.matrix_world)
    bm.transform(mat)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    return tree

check_objs = {
    "437.009_Upper": o09,
    "437.011_Block65": o11,
    "437.012_Lower": o12,
    "437.010_Handguard": o10,
    "10B_RearLock": ob_10b,
    "Pin_71a_D4": ob_pin71a,
    "Pin_71b_D4": ob_pin71b,
    "PivotStud_D8": ob_pivot,
    "Pin_HG_D7": ob_hgpin,
    "Plunger_D3": ob_plunger,
    "Plug_M4x4": ob_plug,
    "Bolt_M5x12": ob_m5b,
    "Nut_M5_Sq": ob_m5n,
    "Barrel_01": bpy.data.objects["01_HK437_Barrel_Stepped_mm"],
    "BarrelExt_02": bpy.data.objects["02_HK437_Barrel_Extension_23_mm"],
    "Mag_437.016": bpy.data.objects["437.016"],
}
bvhs = {k: get_bvh(v) for k, v in check_objs.items()}

pairs = [
    ("437.011_Block65", "437.009_Upper"),
    ("437.011_Block65", "437.012_Lower"),
    ("437.011_Block65", "437.010_Handguard"),
    ("437.011_Block65", "10B_RearLock"),
    ("437.011_Block65", "Barrel_01"),
    ("437.011_Block65", "BarrelExt_02"),
    ("437.011_Block65", "Pin_71a_D4"),
    ("437.011_Block65", "Pin_71b_D4"),
    ("437.011_Block65", "PivotStud_D8"),
    ("437.011_Block65", "Pin_HG_D7"),
    ("437.011_Block65", "Plunger_D3"),
    ("437.011_Block65", "Plug_M4x4"),
    ("437.009_Upper", "Pin_71a_D4"),
    ("437.009_Upper", "Pin_71b_D4"),
    ("437.009_Upper", "PivotStud_D8"),
    ("437.009_Upper", "Barrel_01"),
    ("437.009_Upper", "BarrelExt_02"),
    ("437.012_Lower", "Pin_71a_D4"),
    ("437.012_Lower", "Pin_71b_D4"),
    ("437.012_Lower", "PivotStud_D8"),
    ("437.012_Lower", "Barrel_01"),
    ("437.012_Lower", "BarrelExt_02"),
    ("437.012_Lower", "Mag_437.016"),
    ("10B_RearLock", "437.010_Handguard"),
    ("10B_RearLock", "Pin_HG_D7"),
    ("10B_RearLock", "Bolt_M5x12"),
    ("10B_RearLock", "Nut_M5_Sq"),
    ("10B_RearLock", "Barrel_01"),
    ("437.010_Handguard", "Bolt_M5x12"),
    ("Bolt_M5x12", "Nut_M5_Sq"),
    ("Pin_HG_D7", "Plunger_D3"),
    ("Plunger_D3", "Plug_M4x4"),
]

def count_overlaps_in_zone(a_key, b_key, x_min_mm=None):
    ov = bvhs[a_key].overlap(bvhs[b_key])
    if x_min_mm is None or not ov:
        return len(ov)
    bmA = bmesh.new()
    bmA.from_mesh(check_objs[a_key].data)
    bmA.transform(check_objs[a_key].matrix_world)
    bmesh.ops.triangulate(bmA, faces=bmA.faces[:])
    bmA.faces.ensure_lookup_table()
    cnt = sum(1 for fi, _ in ov if max(v.co.x * 1000.0 for v in bmA.faces[fi].verts) >= x_min_mm)
    bmA.free()
    return cnt

failures = []
for a, b in pairs:
    zone_x = 335.0 if (a == "437.012_Lower" and b in ("BarrelExt_02", "Mag_437.016")) else None
    ov = count_overlaps_in_zone(a, b, x_min_mm=zone_x)
    z_tag = " [zone X>=335]" if zone_x else ""
    status = f"PASS (0){z_tag}" if ov == 0 else f"FAIL ({ov}){z_tag}"
    print(f"  [BVH] {a:18s} <-> {b:18s} : {status}")
    if ov > 0:
        failures.append((a, b, ov))

# Thread Engagement + Lock Dual Tests
def thread_dual_test(label, bolt_obj, nut_bvh, cx, cy, pitch):
    T_to = Matrix.Translation((-cx * MM, -cy * MM, 0.0))
    T_bk = Matrix.Translation((cx * MM, cy * MM, 0.0))
    M_helix = Matrix.Translation((0.0, 0.0, (pitch * 0.25) * MM)) @ T_bk @ Matrix.Rotation(-0.5 * math.pi, 4, 'Z') @ T_to
    ov_helix = len(get_bvh(bolt_obj, M_helix).overlap(nut_bvh))
    M_lock = T_bk @ Matrix.Rotation(math.pi, 4, 'Z') @ T_to
    ov_lock = len(get_bvh(bolt_obj, M_lock).overlap(nut_bvh))
    print(f"  [THREAD] {label:28s}: helical_advance(+P/4,-90°)={ov_helix} (expect 0) | pure_twist(180° lock)={ov_lock} (expect >0)")
    assert ov_helix == 0, f"{label} helical advance collided: {ov_helix}"
    assert ov_lock > 0, f"{label} fake thread!"

thread_dual_test("M5x0.8 Bolt <-> Nut", ob_m5b, bvhs["Nut_M5_Sq"], M5_X, Y_MID, 0.80)
thread_dual_test("M4x0.7 Plug <-> Block65", ob_plug, bvhs["437.011_Block65"], HGPIN_X, det_y_pos, 0.70)

# Kinematic Test 1: Handguard captive pin pushed +15.4mm left (+Y) -> 10B slides forward cleanly!
M_unlock = Matrix.Translation((0.0, 15.40 * MM, 0.0))
ov_pin_10b_u = len(get_bvh(ob_hgpin, M_unlock).overlap(bvhs["10B_RearLock"]))
ov_slide_u = len(get_bvh(ob_hgpin, M_unlock).overlap(get_bvh(ob_10b, Matrix.Translation((10.0 * MM, 0.0, 0.0)))))
print(f"  [KINEMATIC-HG] Pin +15.4mm: ov(Pin,10B)={ov_pin_10b_u}, ov(Pin,10B+10mm)={ov_slide_u} (expect 0, 0)")
assert ov_pin_10b_u == 0 and ov_slide_u == 0

# Kinematic Test 2: HK433/437 Lower Receiver C-Hook Pivot & Slide-Off around Ø8.0mm Pivot Stud!
#   - Pivot Lower Receiver downward 35 deg around Y axis centered at (PIVOT_X, PIVOT_Z):
#     Note: looking from -Y (right side), tilting rear (-X) DOWN (-Z) is a NEGATIVE rotation around +Y?
#     Wait: right-hand rule around +Y: thumb along +Y -> fingers curl +Z -> +X -> -Z -> -X!
#     So rotating +35 deg around +Y rotates rear (-X) UP (+Z); rotating -35 deg around +Y rotates rear (-X) DOWN (-Z)!
T_piv_to = Matrix.Translation((-PIVOT_X * MM, 0.0, -PIVOT_Z * MM))
T_piv_bk = Matrix.Translation((PIVOT_X * MM, 0.0, PIVOT_Z * MM))
M_piv35 = T_piv_bk @ Matrix.Rotation(math.radians(-35.0), 4, 'Y') @ T_piv_to
ov_piv35 = len(get_bvh(o12, M_piv35).overlap(bvhs["PivotStud_D8"]))
#   - Slide rearward along rotated C-hook axis (-12mm in rotated -X direction) -> cleanly detaches from Ø8 stud!
slide_vec = Matrix.Rotation(math.radians(-35.0), 4, 'Y') @ Vector((-12.0 * MM, 0.0, 0.0))
M_detach = Matrix.Translation(slide_vec) @ M_piv35
ov_detach = len(get_bvh(o12, M_detach).overlap(bvhs["PivotStud_D8"]))
#   - Anti-pullout check: trying to pull Lower straight DOWN (-5mm in -Z) while closed MUST LOCK against Ø8 stud (>0 overlaps)!
ov_down_lock = len(get_bvh(o12, Matrix.Translation((0.0, 0.0, -5.0 * MM))).overlap(bvhs["PivotStud_D8"]))
print(f"  [KINEMATIC-CHOOK] pivot(-35°)={ov_piv35}, slide_off(-12mm)={ov_detach} (expect 0, 0) | pull_down_lock(-5mm)={ov_down_lock} (expect >0)")
assert ov_piv35 == 0 and ov_detach == 0 and ov_down_lock > 0

assert not failures, f"BVH overlap failures: {failures}"
print("ALL 32 BVH PAIRS + 2 TRUE-THREAD DUAL TESTS + BOTH KINEMATIC TESTS PASSED!")


# ==============================================================================
# STEP 8: EXPORT LIGHTWEIGHT INDEPENDENT BINARY STLs ONLY
# ==============================================================================
print(f"\n=== STEP 8: Exporting Independent Binary STLs to {OUT_DIR} ===")
export_binary_stl(o09, os.path.join(OUT_DIR, "437.009_UpperReceiver_RecessedEars.stl"))
export_binary_stl(o11, os.path.join(OUT_DIR, "437.011_FrontLugBlock_65.stl"))
export_binary_stl(o12, os.path.join(OUT_DIR, "437.012_LowerReceiver_InnerCHooks.stl"))
export_binary_stl(o10, os.path.join(OUT_DIR, "437.010_Handguard_OrigHoleOnly.stl"))
export_binary_stl(ob_10b, os.path.join(OUT_DIR, "10B_HG_RearLockBlock.stl"))

# Hardware Trial-Print Kit
export_binary_stl(ob_pin71a, os.path.join(KIT_DIR, "Pin_71_D4x24_2_Print2x.stl"))
export_binary_stl(ob_pivot, os.path.join(KIT_DIR, "Pin_65_LowerPivot_D8x29_4.stl"))
export_binary_stl(ob_hgpin, os.path.join(KIT_DIR, "Pin_65_HG_Captive_D7.stl"))
export_binary_stl(ob_plunger, os.path.join(KIT_DIR, "Detent_65_Plunger_D3.stl"))
export_binary_stl(ob_plug, os.path.join(KIT_DIR, "Plug_65_Detent_M4x4.stl"))
export_binary_stl(ob_m5b, os.path.join(KIT_DIR, "Bolt_10B_M5x12_Flush.stl"))
export_binary_stl(ob_m5n, os.path.join(KIT_DIR, "Nut_10B_M5_Square.stl"))

print("\nFRONT_LUG_MOUNT_V2_TRUE_HK433_BUILD_COMPLETE")
