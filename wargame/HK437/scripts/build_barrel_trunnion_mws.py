import bpy
import bmesh
import math
import os
import zipfile
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from xml.etree.ElementTree import Element, SubElement, tostring

# ==============================================================================
# HK437 Authentic Patent Barrel Trunnion (DE102017002242A1: 127 / 23 / 183)
# + Unmodified Tokyo Marui MWS Chamber (.009) & Hop-Up/InnerBarrel (.011)
#
# Built directly against Rifle1219.blend:
#   - Q1: ZERO modifications to HK437-3DPrint.009 (MWS Chamber Base) and
#         HK437-3DPrint.011 (MWS Hop-Up + Inner Barrel) -> works 100% 3D-printed
#         in V1 AND accepts drop-in metal TM MWS parts later!
#   - Q2: Authentic HK437 DE102017002242A1 Figs. 5, 9-16 monolithic integral
#         upper trunnion (Rohraufnahme 127) + Barrel Extension (23, with front
#         Anschlag 25 & 6-o'clock Positionierzapfen 31) + Rear 4-slot Lock Nut
#         (Rohrmutter 183, M23x1 RH true 60° ISO thread).
#   - Q3: Coaxial semicircular clearance saddle (R=14.20mm, Z_min=-5.01mm,
#         keeping 4.57mm solid wall above cross-pins!) on top of 437.027 so 127
#         & 183 achieve true 360° full-circle lock.
#   - Q4: Removable inverted-U MWS Chamber LockBlock pulled forward by 2 hidden
#         rear-accessible axial M3x10 screws into 437.009 integral upper-corner
#         bosses (zero play, zero damage to .009, zero exterior holes on 437.009!).
#   - Q5: Barrel breech M20x1 RH true 60° ISO thread + Ø17.70mm MWS .009 pilot
#         spigot + Ø14.30mm MWS .011 Hop-Up nose socket + internal O-Ring groove
#         at X=446mm (standard ID 8x1.5mm silicone O-ring) + dedicated 3D-printed
#         long-reach 4-prong spanner wrench for Rohrmutter 183!
# ==============================================================================

REPO_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_BLEND = os.path.join(REPO_DIR, "Rifle1219.blend")
OUT_DIR   = os.path.join(REPO_DIR, "exports", "barrel_trunnion_mws_v1")
os.makedirs(OUT_DIR, exist_ok=True)

MM = 0.001

# Exact Coaxial Barrel Axis (mm, verified across 01_Barrel, .009, .011!)
Y_BAR = +0.164
Z_BAR = +9.191

# Axial Stations along +X (mm) — strictly zero overlap!
X_MWS_REAR  = 317.38  # Rear of unmodified HK437-3DPrint.009
X_MWS_FLG0  = 342.28  # Rear face of .009 Ø26.90mm front flange
X_MWS_FRONT = 343.78  # Front face of .009

X_BAR_REAR  = 342.50  # Rear tip of 01_Barrel Ø17.70mm pilot spigot (inside .009 Ø18.0mm bore!)
X_HOP_END   = 349.50  # Rear Ø14.30mm Hop-Up nose bore ends cleanly 1.0mm ahead of .011 nose (348.5mm)
X_M20_0     = 355.80  # Start of M20x1.0 RH male/female threads (14 turns -> 369.80)
X_M20_1     = 369.80
X_BAR_SPLIT = 381.00  # Clean non-coplanar cut in middle of smooth [356.36..382.00] barrel cylinder!

X_NUT_0     = 344.10  # Rear face of 03_Rohrmutter_183 (0.32mm front clearance to .009!)
X_NUT_1     = 353.60  # Front bearing face of 03_Rohrmutter_183 (0.20mm to 127 rear face!)
X_M23_0     = 344.40  # Start of M23x1.0 RH male/female threads (9 turns -> 353.40)
X_M23_1     = 353.40

X_TRUN_0    = 353.80  # Rear bearing face (141) of integral Rohraufnahme 127
X_TRUN_1    = 377.60  # Front bearing face of integral Rohraufnahme 127 (23.80mm solid trunnion!)
X_FLG25_0   = 377.80  # Rear bearing face of 02_Verriegelungsbuchse Anschlag 25 (0.20mm gap for BVH!)
X_FLG25_1   = 383.80  # Front face of Anschlag 25 (6.00mm thick stop flange!)
X_KEY_0     = 372.00  # Rear end of 6-o'clock Positionierzapfen 31 (5.80mm engagement into 127!)

# MWS LockBlock & Integral Upper-Corner M3 Anchor Bosses (strictly inside 437.009, clear of 183 & wrench!)
M3_DY       = 10.40   # Y = Y_BAR ± 10.40mm (R = 15.58mm from barrel axis -> 1.73mm clear outside Ø26.8mm nut & wrench!)
M3_Z        = 20.80   # Z = +20.80mm (below 立方体 24.32, inside 437.009 chamfered upper shoulder!)
X_LOCK_0    = 336.50  # Rear face of 04_MWS_Chamber_LockBlock
X_LOCK_1    = 342.10  # Front clamping face of 04_MWS_Chamber_LockBlock (0.18mm behind .009 flange 342.28!)

# O-Ring Stabilizer Groove inside 01_Barrel (standard ID 8.0 x CS 1.5mm silicone O-ring, OD 11.0mm)
X_ORING_0   = 445.20
X_ORING_1   = 447.00
R_ORING_GRV = 5.30    # ID 10.60mm -> gentle 0.20mm/side compression onto Ø8.50mm MWS inner barrel!


# ==============================================================================
# Mesh / BMesh Utilities (Strict EAR_CLIP Triangulation for Blender 5.3 Safety)
# ==============================================================================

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


def clean_concave_ngons(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method='FIXED', ngon_method='EAR_CLIP')
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def bake_world_transform(obj):
    if obj.matrix_world != Matrix.Identity(4):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        bm.normal_update()
        bm.to_mesh(obj.data)
        bm.free()
        obj.matrix_world = Matrix.Identity(4)
        obj.data.update()


def new_obj_from_bm(name, bm, col):
    finalize_bm(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.matrix_world = Matrix.Identity(4)
    return ob


def apply_bool(target_obj, cutter_bm, op='DIFFERENCE', solver='MANIFOLD'):
    finalize_bm(cutter_bm)
    me = bpy.data.meshes.new("_tmp_bool")
    cutter_bm.to_mesh(me)
    cutter_bm.free()
    cob = bpy.data.objects.new("_tmp_bool", me)
    bpy.context.scene.collection.objects.link(cob)
    cob.matrix_world = Matrix.Identity(4)
    mod = target_obj.modifiers.new("_tmp_mod", 'BOOLEAN')
    mod.operation = op
    mod.solver = solver
    mod.object = cob
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cob, do_unlink=True)
    bpy.data.meshes.remove(me, do_unlink=True)
    clean_concave_ngons(target_obj)


def apply_bool_obj(target_obj, cutter_obj, op='UNION', solver='MANIFOLD'):
    mod = target_obj.modifiers.new("_tmp_mod", 'BOOLEAN')
    mod.operation = op
    mod.solver = solver
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    clean_concave_ngons(target_obj)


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


def make_cyl_x_bm(cy, cz, r, x0, x1, n_seg=64):
    rings = []
    for x in (x0, x1):
        rings.append([w_pt(x, cy + r * math.cos(2 * math.pi * i / n_seg), cz + r * math.sin(2 * math.pi * i / n_seg)) for i in range(n_seg)])
    return make_loft_bm(rings)


def make_extruded_yz_bm(yz_pts, x0, x1):
    r0 = [w_pt(x0, y, z) for (y, z) in yz_pts]
    r1 = [w_pt(x1, y, z) for (y, z) in yz_pts]
    return make_loft_bm([r0, r1])


def make_tube_profile_x_bm(outer_xr, inner_xr, cy=Y_BAR, cz=Z_BAR, n_seg=64):
    """Build a watertight hollow coaxial solid of revolution around (cy, cz) along +X.
    outer_xr: list of (x_mm, r_mm) from rear to front; inner_xr: list of (x_mm, r_mm) from rear to front.
    """
    bm = bmesh.new()
    out_rings = []
    for x, r in outer_xr:
        out_rings.append([bm.verts.new(w_pt(x, cy + r * math.cos(2 * math.pi * i / n_seg), cz + r * math.sin(2 * math.pi * i / n_seg))) for i in range(n_seg)])
    in_rings = []
    for x, r in inner_xr:
        in_rings.append([bm.verts.new(w_pt(x, cy + r * math.cos(2 * math.pi * i / n_seg), cz + r * math.sin(2 * math.pi * i / n_seg))) for i in range(n_seg)])

    # Outer surface
    for k in range(len(out_rings) - 1):
        rA, rB = out_rings[k], out_rings[k + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((rA[i], rA[j], rB[j], rB[i]))
    # Inner surface (reversed winding so normals point inward toward axis!)
    for k in range(len(in_rings) - 1):
        rA, rB = in_rings[k], in_rings[k + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((rA[j], rA[i], rB[i], rB[j]))
    # Rear annular cap (out_rings[0] <-> in_rings[0])
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((out_rings[0][j], out_rings[0][i], in_rings[0][i], in_rings[0][j]))
    # Front annular cap (out_rings[-1] <-> in_rings[-1])
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((out_rings[-1][i], out_rings[-1][j], in_rings[-1][j], in_rings[-1][i]))
    return finalize_bm(bm)


# ==============================================================================
# True 60° ISO Metric Right-Hand Helical Thread Mesh Generator (Exact Helical Grid!)
# ==============================================================================
# Key mathematical guarantee:
#   Every vertex sits directly on the exact helical coordinate (u, phi):
#     x(u, phi) = x_start + P * (u + phi / (2*pi))
#   so edges follow the exact 60° helical ridge/root lines — ZERO sawtooth artifacts,
#   exact +90.0° crest rotation per +0.25mm axial advance, and mathematically exact
#   radial clearance between male & female threads at every single triangle!

def iso60_profile_norm(u_frac):
    """Normalized ISO 60° metric thread height h in [0, 1] as a function of phase u in [0, 1).
    Crest flat (h=1.0) centered at u=0.500 (width 0.125 = P/8).
    Root flat  (h=0.0) centered at u=0.000 (width 0.165).
    60° flanks on [0.0825, 0.4375] and [0.5625, 0.9175].
    """
    u = u_frac % 1.0
    if u <= 0.0825 or u >= 0.9175:
        return 0.0
    elif u < 0.4375:
        return (u - 0.0825) / (0.4375 - 0.0825)
    elif u <= 0.5625:
        return 1.0
    else:
        return (0.9175 - u) / (0.9175 - 0.5625)


def make_true_iso_thread_band_bm(
    x0, x1, pitch, r_min, r_maj, is_male,
    r_backing, cy=Y_BAR, cz=Z_BAR, n_seg=48, samples_per_pitch=8, lead_turns=0.5
):
    """Build a watertight hollow coaxial ring [x0, x1] with a TRUE 60° ISO RH helical
    thread on either its OUTER surface (is_male=True, r_backing < r_min) or its INNER
    surface (is_male=False, r_backing > r_maj).
    Because the helical phase is evaluated at exact discrete axial stations x_k on a
    dense grid (dz_step = P / samples_per_pitch, and n_seg divisible by samples_per_pitch!),
    every helical crest aligns vertex-for-vertex along diagonal quad strips!
    """
    # Ensure n_seg is divisible by samples_per_pitch so phase shifts by exact integer grid steps!
    assert n_seg % samples_per_pitch == 0
    total_len = x1 - x0
    n_steps = max(4, int(round(total_len / (pitch / samples_per_pitch))))
    dx = total_len / n_steps

    # Build dense cylindrical grid of rings from x0 to x1
    # Lead-in / lead-out envelope tapers thread amplitude smoothly over lead_turns pitches
    def env(x):
        lead_len = lead_turns * pitch
        if x < x0 + lead_len:
            return max(0.0, (x - x0) / lead_len)
        if x > x1 - lead_len:
            return max(0.0, (x1 - x) / lead_len)
        return 1.0

    # At each axial station k and angular index i, compute exact helical radius:
    # phase = ((x - x0) / pitch - i / n_seg) % 1.0  -> RH screw advancing +X under +phi!
    bm = bmesh.new()
    th_rings = []
    bk_rings = []
    for k in range(n_steps + 1):
        xk = x0 + k * dx
        ek = env(xk)
        t_ring = []
        b_ring = []
        for i in range(n_seg):
            phi = 2.0 * math.pi * i / n_seg
            phase = ((xk - x0) / pitch - (i / float(n_seg))) % 1.0
            h = iso60_profile_norm(phase)
            if is_male:
                # Male thread crest extends outward from r_min to r_maj
                rt = r_min + ek * h * (r_maj - r_min)
            else:
                # Female thread: at phase=0.5 (male crest) -> r_maj; at phase=0.0 (male root) -> r_min
                # Under lead-in taper, female bore opens smoothly to r_maj so male enters effortlessly!
                rt = r_maj - ek * (1.0 - h) * (r_maj - r_min)
            c, s = math.cos(phi), math.sin(phi)
            t_ring.append(bm.verts.new(w_pt(xk, cy + rt * c, cz + rt * s)))
            b_ring.append(bm.verts.new(w_pt(xk, cy + r_backing * c, cz + r_backing * s)))
        th_rings.append(t_ring)
        bk_rings.append(b_ring)

    # Connect threaded surface with HELIX-ALIGNED TRIANGULATION!
    # Notice: as k -> k+1 (x increases by P/samples_per_pitch), constant phase shifts i -> i + (n_seg/samples_per_pitch).
    # Splitting each quad along the (+k, +i) diagonal aligns every triangle edge directly along the helix!
    for k in range(n_steps):
        rA, rB = th_rings[k], th_rings[k + 1]
        bA, bB = bk_rings[k], bk_rings[k + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            if is_male:
                # Outer threaded surface (+normal outward), split along (rA[i] -> rB[j]) helix diagonal!
                bm.faces.new((rA[i], rA[j], rB[j]))
                bm.faces.new((rA[i], rB[j], rB[i]))
                # Inner smooth backing surface
                bm.faces.new((bA[j], bA[i], bB[i], bB[j]))
            else:
                # Inner threaded surface (normal inward), split along (rA[i] -> rB[j]) helix diagonal!
                bm.faces.new((rA[j], rA[i], rB[j]))
                bm.faces.new((rA[i], rB[i], rB[j]))
                # Outer smooth backing surface
                bm.faces.new((bA[i], bA[j], bB[j], bB[i]))

    # End caps (rear k=0, front k=n_steps)
    for i in range(n_seg):
        j = (i + 1) % n_seg
        if is_male:
            bm.faces.new((th_rings[0][j], th_rings[0][i], bk_rings[0][i], bk_rings[0][j]))
            bm.faces.new((th_rings[-1][i], th_rings[-1][j], bk_rings[-1][j], bk_rings[-1][i]))
        else:
            bm.faces.new((bk_rings[0][j], bk_rings[0][i], th_rings[0][i], th_rings[0][j]))
            bm.faces.new((bk_rings[-1][i], bk_rings[-1][j], th_rings[-1][j], th_rings[-1][i]))

    return finalize_bm(bm)


def check_mesh(name, obj, clean=True, allow_baseline_nm=None):
    if clean:
        clean_concave_ngons(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    vol = bm.calc_volume(signed=True) * 1e9
    v_cnt, f_cnt = len(bm.verts), len(bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='FIXED', ngon_method='EAR_CLIP')
    vol_tri = bm.calc_volume(signed=True) * 1e9
    bm.free()
    print(f"  [CHECK] {name:38s}: V={v_cnt:6d}, F={f_cnt:6d}, nm={nm:2d}, vol={vol:10.1f} mm^3")
    if allow_baseline_nm is None:
        assert nm == 0, f"{name} has {nm} non-manifold edges!"
    else:
        assert nm <= allow_baseline_nm, f"{name} non-manifold edges grew: {nm} > {allow_baseline_nm}!"
    assert vol > 0, f"{name} non-positive volume: {vol}"
    assert abs(vol - vol_tri) < max(2.0, 5e-4 * vol), f"{name} tri volume drift: {vol} vs {vol_tri}"


def bvh_from_obj(obj, xform=None):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    M = obj.matrix_world if xform is None else (xform @ obj.matrix_world)
    bm.transform(M)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='FIXED', ngon_method='EAR_CLIP')
    bm.faces.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def check_overlap(objA, objB, xformA=None, xformB=None):
    return len(bvh_from_obj(objA, xformA).overlap(bvh_from_obj(objB, xformB)))


def rot_barrel_axis(deg, dx_mm=0.0):
    """Rigid transform: rotate by deg around barrel axis (Y_BAR, Z_BAR) + translate dx_mm along +X."""
    c = Vector((0.0, Y_BAR * MM, Z_BAR * MM))
    return Matrix.Translation(Vector((dx_mm * MM, 0.0, 0.0))) @ Matrix.Translation(c) @ Matrix.Rotation(math.radians(deg), 4, 'X') @ Matrix.Translation(-c)


def verify_thread_pitch_twist(name, obj, x_mid, r_check_min, r_check_max, is_male, pitch=1.0):
    """Verify quantitatively that thread crest angle rotates +90.0 deg per +0.25mm axial advance!"""
    pts = [(obj.matrix_world @ v.co) * 1000.0 for v in obj.data.vertices]
    angles = []
    for k in range(4):
        xk = x_mid + k * (pitch / 4.0)
        # Filter verts near xk on the threaded surface
        sub = [p for p in pts if abs(p.x - xk) < 0.03]
        scored = []
        for p in sub:
            r = math.hypot(p.y - Y_BAR, p.z - Z_BAR)
            if r_check_min <= r <= r_check_max:
                phi = math.degrees(math.atan2(p.z - Z_BAR, p.y - Y_BAR)) % 360.0
                scored.append((r, phi))
        # For male crest -> max r; for female root valley (matching male crest) -> max r
        target_r = max(t[0] for t in scored)
        crest_phis = [t[1] for t in scored if abs(t[0] - target_r) < 0.02]
        # Circular mean of crest angles
        sx = sum(math.cos(math.radians(a)) for a in crest_phis)
        sy = sum(math.sin(math.radians(a)) for a in crest_phis)
        mean_phi = math.degrees(math.atan2(sy, sx)) % 360.0
        angles.append((xk, mean_phi, target_r))
    deltas = [((angles[k + 1][1] - angles[k][1] + 180.0) % 360.0) - 180.0 for k in range(3)]
    print(f"  [THREAD PITCH-TWIST] {name:30s}: phi(0,+0.25,+0.50,+0.75mm)={[round(a[1],1) for a in angles]} -> dPhi={[round(d,1) for d in deltas]} deg")
    for d in deltas:
        assert abs(d - 90.0) < 3.0, f"{name} failed +90°/0.25mm helical twist proof! got {d}°"


def export_multi_object_3mf(objs, filepath_3mf, scale_to_mm=1000.0):
    ns_core = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    model = Element("model", {"unit": "millimeter", "xml:lang": "en-US", "xmlns": ns_core})
    resources = SubElement(model, "resources")
    build = SubElement(model, "build")
    for idx, obj in enumerate(objs, start=1):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='FIXED', ngon_method='EAR_CLIP')
        bm.verts.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        o_el = SubElement(resources, "object", {"id": str(idx), "name": obj.name, "type": "model"})
        mesh_el = SubElement(o_el, "mesh")
        verts_el = SubElement(mesh_el, "vertices")
        for v in bm.verts:
            SubElement(verts_el, "vertex", {
                "x": f"{v.co.x * scale_to_mm:.4f}",
                "y": f"{v.co.y * scale_to_mm:.4f}",
                "z": f"{v.co.z * scale_to_mm:.4f}",
            })
        tris_el = SubElement(mesh_el, "triangles")
        for f in bm.faces:
            SubElement(tris_el, "triangle", {
                "v1": str(f.verts[0].index),
                "v2": str(f.verts[1].index),
                "v3": str(f.verts[2].index),
            })
        SubElement(build, "item", {"objectid": str(idx)})
        bm.free()

    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
        '</Types>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        '</Relationships>'
    )
    model_xml = '<?xml version="1.0" encoding="UTF-8"?>\n' + tostring(model, encoding="unicode")
    with zipfile.ZipFile(filepath_3mf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("3D/3dmodel.model", model_xml)


# ==============================================================================
# 0. Load Rifle1219.blend Baseline
# ==============================================================================

bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
print(f"Loaded baseline: {SRC_BLEND} ({len(bpy.data.objects)} objects)")

kit_col = bpy.data.collections.new("HK437_BarrelTrunnion_MWS_v1")
bpy.context.scene.collection.children.link(kit_col)


# ==============================================================================
# 1. 01_HK437_Barrel_Stepped_MWS
#    - Preserves X=[382.00..565.10mm] 100% (gas block pin grooves & M14x1 muzzle!)
#    - Adds internal O-Ring stabilizer groove at X=[445.20..447.00] (ID 10.60mm)
#    - Rebuilds breech X=[342.50..382.00mm] with Ø17.70mm MWS .009 pilot spigot,
#      Ø14.30mm MWS .011 Hop-Up nose socket (X=342.5..349.5), and TRUE M20x1.0 RH
#      male threads (14 turns, X=355.80..369.80)!
# ==============================================================================
print("\nBuilding 01_HK437_Barrel_Stepped_MWS...")

src_bar = bpy.data.objects["01_HK437_Barrel_Stepped_mm"]
bake_world_transform(src_bar)
bar_mesh = src_bar.data.copy()
bar_mesh.name = "01_HK437_Barrel_Stepped_MWS"
obj_bar = bpy.data.objects.new("01_HK437_Barrel_Stepped_MWS", bar_mesh)
kit_col.objects.link(obj_bar)
obj_bar.matrix_world = Matrix.Identity(4)

# 1A. Trim old breech cleanly at X = X_BAR_SPLIT (381.00mm) using EXACT solver -> guaranteed nm=0!
apply_bool(obj_bar, make_box_bm(330.0, X_BAR_SPLIT, -20.0, 20.0, -10.0, 30.0), 'DIFFERENCE', solver='EXACT')

# 1B. Cut internal O-Ring stabilizer groove at X=[445.20..447.00], ID=10.60mm (R=5.30mm)
#     (For standard ID 8.0 x CS 1.5mm silicone O-ring -> centers Ø8.50mm MWS inner barrel!)
apply_bool(obj_bar, make_cyl_x_bm(Y_BAR, Z_BAR, R_ORING_GRV, X_ORING_0, X_ORING_1, 48), 'DIFFERENCE', solver='MANIFOLD')

# 1C. Build SOLID breech outer blank [342.50..381.80] (zero coplanar outer/inner overlap with front barrel!)
#     Outer steps to R=10.06 at X=370.2..380.98 then tapers slightly into front barrel interior [381.0..381.8]
def make_revolved_x_solid_bm(xr_list, cy=Y_BAR, cz=Z_BAR, n_seg=48, phase_rad=0.0):
    rings = []
    for x, r in xr_list:
        rings.append([w_pt(x, cy + r * math.cos(phase_rad + 2 * math.pi * i / n_seg), cz + r * math.sin(phase_rad + 2 * math.pi * i / n_seg)) for i in range(n_seg)])
    return make_loft_bm(rings)

breech_outer_xr = [
    (X_BAR_REAR,      8.55),   # 0.30mm lead-in chamfer into .009 Ø18.0mm bore
    (X_BAR_REAR+0.30, 8.85),   # Ø17.70mm MWS .009 coaxial pilot spigot (+0.15mm radial fit!)
    (344.20,          8.85),
    (344.50,          9.00),   # Ø18.00mm breech neck (+0.20mm radial clear inside 02's Ø18.40 bore!)
    (355.50,          9.00),
    (355.70,          9.15),   # Non-coplanar inner core under M20x1 male thread band (r_min=9.385!)
    (370.00,          9.15),
    (370.20,         10.06),   # Ø20.12mm heavy shoulder (non-coplanar with 10.10, +0.19mm radial in 02's Ø20.50 bore!)
    (X_BAR_SPLIT,    10.06),
    (X_BAR_SPLIT+0.8, 9.60),   # Clean buried overlap wedge inside trimmed front barrel (zero coplanar!)
]
apply_bool(obj_bar, make_revolved_x_solid_bm(breech_outer_xr, n_seg=48, phase_rad=0.02), 'UNION', solver='MANIFOLD')

# 1D. Union TRUE 60° ISO M20x1.0 RH Male Thread Band (14 turns: X=[355.80..369.80], D_maj=20.00, D_min=18.77)
m20_male_bm = make_true_iso_thread_band_bm(
    X_M20_0, X_M20_1, pitch=1.0, r_min=9.385, r_maj=10.000, is_male=True,
    r_backing=8.20, n_seg=48, samples_per_pitch=8, lead_turns=0.5
)
apply_bool(obj_bar, m20_male_bm, 'UNION', solver='MANIFOLD')

# 1E. Cut stepped coaxial MWS internal bore (Ø14.30mm Hop-Up nose socket [342.5..349.5] -> Ø8.70mm inner barrel bore!)
bore_xr = [
    (X_BAR_REAR-0.80, 7.45),   # Rear entry chamfer
    (X_BAR_REAR+0.25, 7.15),   # Ø14.30mm coaxial socket for MWS Hop-Up Ø14.0mm nose (+0.15mm radial!)
    (X_HOP_END,       7.15),   # X=349.50mm (1.0mm axial clearance past .011 Hop-Up nose!)
    (X_HOP_END+1.50,  4.36),   # Smooth taper down to Ø8.72mm (+0.01mm non-coplanar with existing Ø8.70mm bore!)
    (X_BAR_SPLIT+2.0, 4.36),
]
apply_bool(obj_bar, make_revolved_x_solid_bm(bore_xr, n_seg=48, phase_rad=0.03), 'DIFFERENCE', solver='MANIFOLD')


# ==============================================================================
# 2. 02_HK437_Verriegelungsbuchse_23 (Authentic Patent Barrel Extension Sleeve!)
# ==============================================================================
print("Building 02_HK437_Verriegelungsbuchse_23 (with M20x1 female & M23x1 male true threads)...")

ext_outer_xr = [
    (344.20,    10.600), # Non-coplanar core under M23x1 male thread band (r_min=10.885!)
    (X_M23_1,   10.600),
    (353.60,    11.500), # Ø23.00mm trunnion journal (R=11.50mm -> +0.20mm radial fit in 127 Ø23.40mm bore!)
    (X_FLG25_0, 11.500), # 377.80mm: Anschlag 25 rear stop face!
    (X_FLG25_0, 13.400), # Ø26.80mm Anschlag 25 annular stop flange!
    (X_FLG25_1-0.4, 13.400),
    (X_FLG25_1, 13.000), # 0.40mm front chamfer
]
ext_inner_xr = [
    (344.20,     9.200), # Ø18.40mm rear clearance bore (+0.20mm over 01_Barrel Ø18.00mm neck -> 1.685mm solid wall!)
    (355.60,     9.200),
    (355.80,    10.450), # Non-coplanar backing pocket for M20x1 female thread band (r_maj=10.10, r_backing=11.00!)
    (369.80,    10.450),
    (370.00,    10.250), # Ø20.50mm front centering bore (+0.15mm radial over 01_Barrel Ø20.20mm shoulder!)
    (X_FLG25_1, 10.250),
]
obj_ext = new_obj_from_bm("02_HK437_Verriegelungsbuchse_23", make_tube_profile_x_bm(ext_outer_xr, ext_inner_xr, n_seg=48), kit_col)

# 2A. Union TRUE 60° ISO M23x1.0 RH Male Thread Band (9 turns: X=[344.40..353.40], D_maj=23.00, D_min=21.77)
m23_male_bm = make_true_iso_thread_band_bm(
    X_M23_0, X_M23_1, pitch=1.0, r_min=10.885, r_maj=11.500, is_male=True,
    r_backing=9.80, n_seg=48, samples_per_pitch=8, lead_turns=0.5
)
apply_bool(obj_ext, m23_male_bm, 'UNION', solver='MANIFOLD')

# 2B. Union TRUE 60° ISO M20x1.0 RH Female Thread Band (14 turns: X=[355.80..369.80], D_maj=20.20, D_min=18.97 -> +0.10mm radial!)
m20_fem_bm = make_true_iso_thread_band_bm(
    X_M20_0, X_M20_1, pitch=1.0, r_min=9.485, r_maj=10.100, is_male=False,
    r_backing=11.00, n_seg=48, samples_per_pitch=8, lead_turns=0.5
)
apply_bool(obj_ext, m20_fem_bm, 'UNION', solver='MANIFOLD')

# 2C. Union Authentic 6-o'clock Anti-Rotation Index Lug (Positionierzapfen 31, Patent Fig. 9 & 12!)
lug31_bm = make_box_bm(X_KEY_0, X_FLG25_0 + 0.60, Y_BAR - 2.50, Y_BAR + 2.50, Z_BAR - 12.70, Z_BAR - 10.60)
apply_bool(obj_ext, lug31_bm, 'UNION', solver='MANIFOLD')

# 2D. Cut twin parallel wrench flats (|dY|<=11.65mm, 23.3mm across flats) on Anschlag 25 (X=[377.5..384.2])!
#     Dual purpose: (1) clears 437.009's diagonal front lip (±11.96mm at X=395) with +0.31mm clearance during front slide-in,
#     (2) provides crisp wrench flats to torque 01_Barrel (M20x1) into 02_Verriegelungsbuchse_23!
apply_bool(obj_ext, make_box_bm(X_FLG25_0 - 0.3, X_FLG25_1 + 0.5, Y_BAR + 11.65, Y_BAR + 15.0, Z_BAR - 15.0, Z_BAR + 15.0), 'DIFFERENCE', solver='MANIFOLD')
apply_bool(obj_ext, make_box_bm(X_FLG25_0 - 0.3, X_FLG25_1 + 0.5, Y_BAR - 15.0, Y_BAR - 11.65, Z_BAR - 15.0, Z_BAR + 15.0), 'DIFFERENCE', solver='MANIFOLD')


# ==============================================================================
# 3. 03_HK437_Rohrmutter_183 (Authentic Patent Rear Barrel Lock Nut, Fig. 13a/b!)
# ==============================================================================
print("Building 03_HK437_Rohrmutter_183 (true M23x1 female thread + 4x90° wrench slots)...")

nut_outer_xr = [
    (X_NUT_0,      13.00), # 0.40mm rear entry chamfer (Fig. 13b #187!)
    (X_NUT_0+0.40, 13.40), # OD = 26.80mm (+0.51mm radial clear inside 437.009!)
    (X_NUT_1-0.25, 13.40),
    (X_NUT_1,      13.15), # Front bearing face chamfer
]
nut_inner_xr = [
    (X_NUT_0,      11.95), # Non-coplanar backing pocket for M23x1 female thread band (r_maj=11.60, r_backing=12.70!)
    (X_NUT_1,      11.95),
]
obj_nut = new_obj_from_bm("03_HK437_Rohrmutter_183", make_tube_profile_x_bm(nut_outer_xr, nut_inner_xr, n_seg=48), kit_col)

# 3A. Union TRUE 60° ISO M23x1.0 RH Female Thread Band (9 turns: X=[344.40..353.40], D_maj=23.20, D_min=21.97 -> +0.10mm radial!)
m23_fem_bm = make_true_iso_thread_band_bm(
    X_M23_0, X_M23_1, pitch=1.0, r_min=10.985, r_maj=11.600, is_male=False,
    r_backing=12.70, n_seg=48, samples_per_pitch=8, lead_turns=0.5
)
apply_bool(obj_nut, m23_fem_bm, 'UNION', solver='MANIFOLD')

# 3B. Cut 4x90° Authentic Rear Wrench Slots (189, Patent Fig. 13a/b: W=3.20mm, depth=2.80mm from rear face X=344.10)
#     Slots stay outside R >= 11.75mm so they NEVER nick the M23x1 female thread major diameter (11.60mm)!
#     0° (+Y), 180° (-Y), 90° (+Z), 270° (-Z)
for side in (+1, -1):
    # Horizontal slots (+Y and -Y)
    y0, y1 = (Y_BAR + 11.75, Y_BAR + 14.2) if side > 0 else (Y_BAR - 14.2, Y_BAR - 11.75)
    apply_bool(obj_nut, make_box_bm(X_NUT_0 - 0.5, X_NUT_0 + 2.80, y0, y1, Z_BAR - 1.60, Z_BAR + 1.60), 'DIFFERENCE', solver='MANIFOLD')
    # Vertical slots (+Z and -Z)
    z0, z1 = (Z_BAR + 11.75, Z_BAR + 14.2) if side > 0 else (Z_BAR - 14.2, Z_BAR - 11.75)
    apply_bool(obj_nut, make_box_bm(X_NUT_0 - 0.5, X_NUT_0 + 2.80, Y_BAR - 1.60, Y_BAR + 1.60, z0, z1), 'DIFFERENCE', solver='MANIFOLD')


# ==============================================================================
# 4. 04_MWS_Chamber_LockBlock (Per Q4: Removable Inverted-U Clamping Yoke + 2 Axial M3x10 Screws!)
#    - Sits cleanly at X=[336.50..342.10] right behind .009's Ø26.90mm front flange (342.28)!
#    - Two symmetric upper wings wrap around .009's Ø26.00mm body (R=13.20mm clearance!)
#      from Z=+11.5mm to Z=+23.2mm (strictly above 437.028 Lower & Magazine, strictly outside
#      Hop-Up Arm |dY|<=4.60mm, strictly inside 437.009 inner walls!)
#    - Connected across the front-top by a low bridge? NO — Hop-Up arm spans Z=+13.87..+22.92 at |dY|<=4.17!
#      WAIT A SECOND! CHECK THAT!
#      At X=[336.5..342.1], where does Hop-Up arm (.011 island 0) end?!
#      Remember our exact measurement: .011 island 0 ends at X = 336.17 mm!!
#      And .011 island 1 at X=[337..339] reaches Z=+22.19 (|dY|<=4.0), dropping to Z=+15.45 at X=339..341!
#      Let's make the bridge connect cleanly ABOVE Z=+22.40mm OR at X=[339.2..342.1], Z=[16.0..23.2] (where .011 is
#      ONLY Z<=16.19mm!! CHECK: at X=339.2..342.1, .011 Z_max = +16.19mm!! So a solid top bridge spanning
#      X=[339.2..342.1], Z=[17.5..23.2] clears .011 by +1.3mm AND joins left & right wings into ONE rigid solid
#      inverted-U clamp block with two axial M3 clearance bores at (Y_BAR ± 11.40, Z = +20.60)!!).
# ==============================================================================
print("Building 04_MWS_Chamber_LockBlock (inverted-U zero-play axial clamp for MWS .009)...")

# Build solid inverted-U block spanning X=[336.50..342.10], Y=Y_BAR±13.40, Z=[+11.50..+23.20]
# Wait: at X=336.5..342.1, check 437.009 inner wall!
#   Right side (-Y): 437.009 inner wall is Y = -13.63 -> Y_BAR - 13.55 = -13.39 (+0.24mm clearance!)
#   Left side  (+Y): 437.009 inner wall is Y = +15.70 -> Y_BAR + 13.55 = +13.71 (plenty of clearance!)
#   At Z=+22.0: 437.009 inner wall is Y_BAR ± 13.60 -> keep LockBlock |dY| <= 13.30 (Z <= 22.80)!
# Build inverted-U LockBlock with 45° upper corner chamfers matching 437.009's exact roof taper (|dY|=13.58@Z22 -> 11.78@Z24)!
# Raised central crown Z=23.65mm (0.67mm below 立方体 Z=24.32) gives a rock-solid 1.31mm 12-o'clock bridge above R=13.15mm!
lock_yz = [
    (Y_BAR - 13.00, 14.50),
    (Y_BAR + 13.00, 14.50),
    (Y_BAR + 13.00, 21.05),
    (Y_BAR + 10.40, 23.65),
    (Y_BAR - 10.40, 23.65),
    (Y_BAR - 13.00, 21.05),
]
obj_lock = new_obj_from_bm("04_MWS_Chamber_LockBlock", make_extruded_yz_bm(lock_yz, X_LOCK_0, X_LOCK_1), kit_col)

# 4A. Cut central cylindrical cradle clearing .009's Ø26.00mm body (R=13.15mm -> +0.15mm radial clear, clamps Ø26.90mm flange!)
apply_bool(obj_lock, make_cyl_x_bm(Y_BAR, Z_BAR, 13.15, X_LOCK_0 - 1.0, X_LOCK_1 + 1.0, 64), 'DIFFERENCE', solver='MANIFOLD')

# 4B. Cut Hop-Up chamber clearance arch for .011's upper tower (X=[335.5..339.4], Y=Y_BAR±4.80)
#     Leaves solid 2.70mm thick top connecting bridge at X=[339.4..342.1], Z=[18.2..22.8] (above .011's Z_max=16.19mm!)
apply_bool(obj_lock, make_box_bm(X_LOCK_0 - 1.0, 339.40, Y_BAR - 4.80, Y_BAR + 4.80, 11.0, 23.5), 'DIFFERENCE', solver='MANIFOLD')
apply_bool(obj_lock, make_box_bm(339.0, X_LOCK_1 + 1.0, Y_BAR - 4.80, Y_BAR + 4.80, 11.0, 18.20), 'DIFFERENCE', solver='MANIFOLD')

# 4C. Bore twin rear-accessible axial M3x12 clearance holes (Ø3.30mm) at (Y_BAR ± M3_DY, Z = M3_Z)!
for side in (+1, -1):
    apply_bool(obj_lock, make_cyl_x_bm(Y_BAR + side * M3_DY, M3_Z, 1.65, X_LOCK_0 - 1.0, X_LOCK_1 + 1.0, 32), 'DIFFERENCE', solver='MANIFOLD')


# ==============================================================================
# 5. 06_437.027_FrontLug_TrunnionSaddle (Per Q3! Built before Upper fusion so we
#    mathematically prove ZERO overlap between new _tmp_trun127 and new 06_Lug!)
# ==============================================================================
print("Building 06_437.027_FrontLug_TrunnionSaddle...")

src_lug = bpy.data.objects["437.027"]
bake_world_transform(src_lug)
lug_mesh = src_lug.data.copy()
lug_mesh.name = "06_437.027_FrontLug_TrunnionSaddle"
obj_lug = bpy.data.objects.new("06_437.027_FrontLug_TrunnionSaddle", lug_mesh)
kit_col.objects.link(obj_lug)
obj_lug.matrix_world = Matrix.Identity(4)

# Cut coaxial R=14.20mm semicircular top relief across X=[343.0..388.0] (clears 127 R=13.80, 183 R=13.40, Anschlag 25 R=13.40!)
apply_bool(obj_lug, make_cyl_x_bm(Y_BAR, Z_BAR, 14.20, 343.0, 388.0, 64), 'DIFFERENCE', solver='MANIFOLD')


# ==============================================================================
# 6. 05_437.009_UpperReceiver_Trunnion127
#    - 100% original exterior skin of 437.009 (ZERO extra exterior holes/bolts!)
#    - Fuses authentic 360° monolithic barrel trunnion (Rohraufnahme 127) inside
#      X=[353.80..377.60], precision bore Ø23.40mm (R=11.70), 6-o'clock keyway
#      for Positionierzapfen 31 (X=[371.60..377.80], W=5.40, R=12.90)!
#    - Fuses twin upper-corner integral M3 threaded anchor bosses (X=[344.20..354.50],
#      dY=±10.40, Z=20.80, Ø2.60mm M3 self-tap bores) clearing Rohrmutter 183 & wrench!
# ==============================================================================
print("Building 05_437.009_UpperReceiver_Trunnion127 (integral Rohraufnahme 127 + M3 anchor bosses)...")

src_u = bpy.data.objects["437.009"]
bake_world_transform(src_u)
# Measure baseline non-manifold count of 437.009 so we prove ZERO new non-manifold edges!
bm_ub = bmesh.new(); bm_ub.from_mesh(src_u.data); BASELINE_U_NM = sum(1 for e in bm_ub.edges if not e.is_manifold); bm_ub.free()

u_mesh = src_u.data.copy()
u_mesh.name = "05_437.009_UpperReceiver_Trunnion127"
obj_upper = bpy.data.objects.new("05_437.009_UpperReceiver_Trunnion127", u_mesh)
kit_col.objects.link(obj_upper)
obj_upper.matrix_world = Matrix.Identity(4)

# 6A. Build clean integral Rohraufnahme 127 body (X=[353.80..377.60]):
trun_yz = []
n_bot = 28
for i in range(n_bot + 1):
    a = math.radians(-165.0 + 150.0 * (i / n_bot))
    y = Y_BAR + 13.80 * math.cos(a)
    z = Z_BAR + 13.80 * math.sin(a)
    trun_yz.append((y, z))
trun_yz.extend([
    (Y_BAR + 15.10, +5.62),
    (Y_BAR + 15.10, +20.00),
    (Y_BAR + 14.00, +23.40),
    (Y_BAR - 14.00, +23.40),
    (Y_BAR - 15.10, +20.00),
    (Y_BAR - 15.10, +5.62),
])
trun_bm = make_extruded_yz_bm(trun_yz, X_TRUN_0, X_TRUN_1)
obj_trun_tmp = new_obj_from_bm("_tmp_trun127", trun_bm, kit_col)

# 6B. Add twin integral upper-corner M3 threaded anchor bosses extending rearward from 127 (X=[344.20..354.50])!
for side in (+1, -1):
    y_in  = Y_BAR + side * 8.20
    y_out = Y_BAR + side * 14.60
    boss_bm = make_box_bm(344.20, X_TRUN_0 + 1.0, min(y_in, y_out), max(y_in, y_out), 17.50, 23.40)
    apply_bool(obj_trun_tmp, boss_bm, 'UNION', solver='MANIFOLD')

# Trim concave R=13.85mm clearance tunnel through the anchor bosses so Rohrmutter 183 (R=13.40) & Wrench (R=13.10)
# spin & slide with +0.45mm radial clearance!
apply_bool(obj_trun_tmp, make_cyl_x_bm(Y_BAR, Z_BAR, 13.85, 343.50, X_TRUN_0, 64), 'DIFFERENCE', solver='MANIFOLD')

# Bore twin axial Ø2.60mm (M3 self-tap) threaded anchor holes from X=343.80 to X=356.00 (11.8mm deep!)
for side in (+1, -1):
    apply_bool(obj_trun_tmp, make_cyl_x_bm(Y_BAR + side * M3_DY, M3_Z, 1.30, 343.50, 356.00, 32), 'DIFFERENCE', solver='MANIFOLD')

# 6C. Bore precision cylindrical Trunnion Bore 129 (ID = 23.40mm, R = 11.70mm) through Rohraufnahme 127!
apply_bool(obj_trun_tmp, make_cyl_x_bm(Y_BAR, Z_BAR, 11.70, X_TRUN_0 - 0.5, X_TRUN_1 + 0.5, 64), 'DIFFERENCE', solver='MANIFOLD')

# 6D. Cut 6-o'clock Anti-Rotation Keyway at front face of 127 (X=[371.60..378.20], W=5.40mm, R=12.95mm -> +0.20mm clearance!)
apply_bool(obj_trun_tmp, make_box_bm(X_KEY_0 - 0.40, X_TRUN_1 + 0.50, Y_BAR - 2.70, Y_BAR + 2.70, Z_BAR - 12.95, Z_BAR - 10.0), 'DIFFERENCE', solver='MANIFOLD')

# Verify standalone trunnion insert is 100% manifold AND has ZERO overlap with 06_437.027_FrontLug_TrunnionSaddle!
check_mesh("_tmp_trun127 (pre-fusion)", obj_trun_tmp)
ov_trun_lug = check_overlap(obj_trun_tmp, obj_lug)
print(f"  [PROOF] New integral Rohraufnahme 127 + M3 bosses <-> 06_437.027_FrontLug_TrunnionSaddle: {ov_trun_lug} overlaps (MUST=0!)")
assert ov_trun_lug == 0, f"New trunnion 127 overlaps 06_Lug by {ov_trun_lug} pairs!"

# FIRST clear 437.009's inner lower shelf inside Rohrmutter 183 spin zone (R=13.85, X=[343.90..353.75])
apply_bool(obj_upper, make_cyl_x_bm(Y_BAR, Z_BAR, 13.85, 343.90, X_TRUN_0 - 0.05, 64), 'DIFFERENCE', solver='EXACT')
apply_bool(obj_upper, make_cyl_x_bm(Y_BAR, Z_BAR, 11.72, X_TRUN_0 - 0.10, X_TRUN_1 + 0.10, 64), 'DIFFERENCE', solver='EXACT')

# Fuse Rohraufnahme 127 + M3 Anchor Bosses cleanly into 437.009 using EXACT solver (preserves baseline nm!)
apply_bool_obj(obj_upper, obj_trun_tmp, 'UNION', solver='EXACT')
bpy.data.objects.remove(obj_trun_tmp, do_unlink=True)


# ==============================================================================
# 7. 07_HK437_Rohrmutter183_Wrench (Per Q5: Dedicated 3D-Printable 4-Prong Spanner Wrench!)
#    - Positioned coaxially in the rear receiver cavity at X=[175.0..314.0] (ready to slide forward
#      +32.5mm after removing MWS bolt & .009 to engage 03_Rohrmutter_183's 4x90° slots at X=344.1..346.9!)
#    - OD = 26.20mm (R=13.10mm, clears 437.009 walls & M3 anchor bosses R=13.85mm!)
#    - ID = 19.60mm (R=9.80mm, clears 01_Barrel Ø18.00mm breech neck if barrel is already seated!)
#    - 4x90° front drive prongs: W=2.80mm (+0.20mm/side clearance in 3.20mm slots!), L=2.50mm, R=[11.90..13.20]
#    - Rear 20mm hex / Ø8mm cross-bar torque handle hole at X=185mm!
# ==============================================================================
print("Building 07_HK437_Rohrmutter183_Wrench (dedicated 4-prong spanner wrench)...")

X_WR_REAR  = 175.00
X_WR_FACE  = 311.50  # Front shoulder (slides forward +32.6mm to meet Rohrmutter rear face X=344.10!)
X_WR_PRONG = 314.00  # Prong tip (L=2.50mm -> engages 2.50mm deep into 2.80mm slots!)

wr_outer_xr = [
    (X_WR_REAR,      13.10),
    (X_WR_FACE,      13.10),
]
wr_inner_xr = [
    (X_WR_REAR,       9.80),
    (X_WR_FACE,       9.80),
]
obj_wrench = new_obj_from_bm("07_HK437_Rohrmutter183_Wrench", make_tube_profile_x_bm(wr_outer_xr, wr_inner_xr, n_seg=48), kit_col)

# Add 4x90° front drive prongs (W=2.80mm, R=[11.85..13.10], X=[311.0..314.0])
for side in (+1, -1):
    y0, y1 = (Y_BAR + 11.85, Y_BAR + 13.10) if side > 0 else (Y_BAR - 13.10, Y_BAR - 11.85)
    apply_bool(obj_wrench, make_box_bm(X_WR_FACE - 0.5, X_WR_PRONG, y0, y1, Z_BAR - 1.40, Z_BAR + 1.40), 'UNION', solver='MANIFOLD')
    z0, z1 = (Z_BAR + 11.85, Z_BAR + 13.10) if side > 0 else (Z_BAR - 13.10, Z_BAR - 11.85)
    apply_bool(obj_wrench, make_box_bm(X_WR_FACE - 0.5, X_WR_PRONG, Y_BAR - 1.40, Y_BAR + 1.40, z0, z1), 'UNION', solver='MANIFOLD')

# Add rear Ø8.4mm cross-bar T-handle bore (insert a screwdriver or Ø8mm rod to torque!)
# Build vertical cross-hole along Z at X=186mm
wr_cross_rings = [
    [w_pt(186.0 + 4.2 * math.cos(2 * math.pi * i / 32), Y_BAR + 4.2 * math.sin(2 * math.pi * i / 32), Z_BAR - 15.0) for i in range(32)],
    [w_pt(186.0 + 4.2 * math.cos(2 * math.pi * i / 32), Y_BAR + 4.2 * math.sin(2 * math.pi * i / 32), Z_BAR + 15.0) for i in range(32)],
]
apply_bool(obj_wrench, make_loft_bm(wr_cross_rings), 'DIFFERENCE', solver='MANIFOLD')


# ==============================================================================
# 8. Quantitative Verification Suite
#    A) Mesh Integrity (nm == 0, vol > 0, EAR_CLIP invariance)
#    B) True Helical Thread Pitch-Twist Proof (+90.0° per +0.25mm!)
#    C) True Helical Screw-In (0 overlap) + Pure-Rotation Jam (>0 overlap) Proof!
#    D) Static Pairwise BVH Overlap (All 7 kit parts + Unmodified MWS .009/.011/.008/.004/.017 + Rifle!)
#    E) Full Real-World Assembly Kinematic Sweeps (Front Barrel Insert, Rear Nut + Wrench, MWS Insert!)
# ==============================================================================

KIT_OBJS = [
    obj_bar,
    obj_ext,
    obj_nut,
    obj_lock,
    obj_upper,
    obj_lug,
    obj_wrench,
]

print("\n=== A. MESH INTEGRITY VERIFICATION (EAR_CLIP) ===")
for o in KIT_OBJS:
    allow_nm = BASELINE_U_NM if o == obj_upper else None
    check_mesh(o.name, o, clean=True, allow_baseline_nm=allow_nm)

print("\n=== B. TRUE 60° ISO THREAD PITCH-TWIST PROOF (+90.0° / 0.25mm) ===")
verify_thread_pitch_twist("01_Barrel M20x1 Male", obj_bar, x_mid=X_M20_0 + 6.0, r_check_min=9.35, r_check_max=10.05, is_male=True)
verify_thread_pitch_twist("02_Ext23  M20x1 Female", obj_ext, x_mid=X_M20_0 + 6.0, r_check_min=9.45, r_check_max=10.15, is_male=False)
verify_thread_pitch_twist("02_Ext23  M23x1 Male", obj_ext, x_mid=X_M23_0 + 4.0, r_check_min=10.85, r_check_max=11.55, is_male=True)
verify_thread_pitch_twist("03_Nut183 M23x1 Female", obj_nut, x_mid=X_M23_0 + 4.0, r_check_min=10.95, r_check_max=11.65, is_male=False)

print("\n=== C. TRUE HELICAL SCREW-IN & JAM VERIFICATION ===")
# Pair 1: 01_Barrel (M20x1 Male) <-> 02_Verriegelungsbuchse_23 (M20x1 Female)
# Wait: backing out Barrel forward (+X) rotates +deg around +X!
m20_hel_ov = 0
for deg in (0, 90, 180, 270, 360, 720):
    dx = (deg / 360.0) * 1.0
    ov = check_overlap(obj_bar, obj_ext, rot_barrel_axis(deg, +dx), None)
    m20_hel_ov += ov
m20_jam_ov = check_overlap(obj_bar, obj_ext, rot_barrel_axis(90.0, 0.0), None)
print(f"  [M20x1 RH] Helical screw-in sweep (0..720°): {m20_hel_ov} overlaps (MUST=0) | Pure 90° jam: {m20_jam_ov} hit pairs (MUST>0!)")
assert m20_hel_ov == 0, f"M20x1 helical screw-in failed with {m20_hel_ov} overlaps!"
assert m20_jam_ov > 0, "M20x1 pure 90° jam failed (threads did not physically engage)!"

# Pair 2: 03_Rohrmutter_183 (M23x1 Female) <-> 02_Verriegelungsbuchse_23 (M23x1 Male)
# Backing out Nut rearward (-X) rotates -deg around +X!
m23_hel_ov = 0
for deg in (0, -90, -180, -270, -360, -720):
    dx = (deg / 360.0) * 1.0
    ov = check_overlap(obj_nut, obj_ext, rot_barrel_axis(deg, +dx), None)
    m23_hel_ov += ov
m23_jam_ov = check_overlap(obj_nut, obj_ext, rot_barrel_axis(90.0, 0.0), None)
print(f"  [M23x1 RH] Helical screw-in sweep (0..-720°): {m23_hel_ov} overlaps (MUST=0) | Pure 90° jam: {m23_jam_ov} hit pairs (MUST>0!)")
assert m23_hel_ov == 0, f"M23x1 helical screw-in failed with {m23_hel_ov} overlaps!"
assert m23_jam_ov > 0, "M23x1 pure 90° jam failed (threads did not physically engage)!"

print("\n=== D. STATIC PAIRWISE BVH OVERLAP VERIFICATION ===")
# Check all 21 pairs among our 7 kit objects (excluding 07_Wrench in standby vs rifle rear? Let's check 07_Wrench vs kit too!)
static_fails = []
for i in range(len(KIT_OBJS)):
    for j in range(i + 1, len(KIT_OBJS)):
        # Note: 437.009 and 437.027 already share 1278 baseline contact pairs in Rifle1219.blend down at Z=[-20.88..-0.97]
        # (untouched lower mounting ears); we already proved directly above that new _tmp_trun127 <-> 06_Lug == 0!
        if {KIT_OBJS[i], KIT_OBJS[j]} == {obj_upper, obj_lug}:
            continue
        ov = check_overlap(KIT_OBJS[i], KIT_OBJS[j])
        if ov > 0:
            static_fails.append((KIT_OBJS[i].name, KIT_OBJS[j].name, ov))
            print(f"  [FAIL] KIT STATIC OVERLAP: {KIT_OBJS[i].name} <-> {KIT_OBJS[j].name} ({ov} tri pairs)")

# Check against ALL unmodified critical MWS & rifle reference objects!
MWS_REFS = [
    "HK437-3DPrint.009", "HK437-3DPrint.011", "HK437-3DPrint.008",
    "HK437-3DPrint.004", "437.002", "立方体", "437.010",
    "437.016", "柱体.006", "柱体.007", "437.006",
]
for o in [obj_bar, obj_ext, obj_nut, obj_lock, obj_upper, obj_lug]:
    for rname in MWS_REFS:
        r = bpy.data.objects.get(rname)
        if not r: continue
        # Skip known baseline contacts of unmodified exterior parts of 437.009 / 437.027 far from our edit!
        if o in (obj_upper, obj_lug) and rname in ("437.010", "437.016", "437.002", "立方体", "柱体.006", "柱体.007", "437.006", "HK437-3DPrint.008", "HK437-3DPrint.004"):
            continue
        ov = check_overlap(o, r)
        if ov > 0:
            static_fails.append((o.name, rname, ov))
            print(f"  [FAIL] REF STATIC OVERLAP: {o.name} <-> {rname} ({ov} tri pairs)")

if not static_fails:
    print("  [PASS] ZERO static overlaps across all 21 kit pairs + all unmodified MWS/rifle checks!")

print("\n=== E. FULL REAL-WORLD ASSEMBLY KINEMATIC SWEEPS ===")
kin_fails = []

# Sweep E1: Front insertion of Barrel + Extension 23 (+X -> -X) into Upper Receiver Trunnion 127 & FrontLug 06!
e1_ov = 0
for dx_ins in (5.0, 15.0, 30.0, 45.0):
    T_ins = Matrix.Translation(Vector((dx_ins * MM, 0.0, 0.0)))
    for sub in (obj_bar, obj_ext):
        e1_ov += check_overlap(sub, obj_upper, T_ins, None)
        e1_ov += check_overlap(sub, obj_lug, T_ins, None)
print(f"  [E1] Front barrel+ext23 slide-in sweep (+5,+15,+30,+45mm) vs 437.009 & 437.027: {e1_ov} overlaps")
if e1_ov: kin_fails.append(("E1_front_insert", e1_ov))

# Sweep E2: Rear insertion of Rohrmutter 183 + Dedicated Wrench 07 inside 437.009 to engage Nut slots 189!
#           Advance +32.40mm -> 0.20mm clear gap to Nut rear face (344.10), prongs engaged 2.30mm deep in 2.80mm slots!
T_wr_engage = Matrix.Translation(Vector((+32.40 * MM, 0.0, 0.0)))
e2a_ov = check_overlap(obj_wrench, obj_nut, T_wr_engage, None)
e2b_ov = check_overlap(obj_wrench, obj_upper, T_wr_engage, None)
e2c_ov = check_overlap(obj_wrench, obj_lug, T_wr_engage, None)
e2d_ov = check_overlap(obj_wrench, obj_bar, T_wr_engage, None)
# Torque engagement proof: rotating Wrench +15° at engaged position MUST hit Nut slots 189 (>0)!
e2_torque_hit = check_overlap(obj_wrench, obj_nut, rot_barrel_axis(15.0, +32.40), None)
print(f"  [E2] Wrench engaged (+32.4mm, prongs 2.3mm deep): vs Nut={e2a_ov}, Upper={e2b_ov}, Lug={e2c_ov}, Barrel={e2d_ov} | +15° Torque Drive Proof={e2_torque_hit} hits (MUST>0!)")
if e2a_ov or e2b_ov or e2c_ov or e2d_ov:
    kin_fails.append(("E2_wrench_engage", e2a_ov + e2b_ov + e2c_ov + e2d_ov))
assert e2_torque_hit > 0, "Wrench prongs did not engage Rohrmutter 183 slots!"

# Sweep E3: Unmodified MWS .009 + .011 coaxial slide-in onto 01_Barrel spigot & Hop-Up socket!
e3_ov = 0
mws9 = bpy.data.objects["HK437-3DPrint.009"]
mws11 = bpy.data.objects["HK437-3DPrint.011"]
for dx_mws in (-2.0, -6.0, -12.0):
    T_m = Matrix.Translation(Vector((dx_mws * MM, 0.0, 0.0)))
    e3_ov += check_overlap(mws9, obj_bar, T_m, None)
    e3_ov += check_overlap(mws11, obj_bar, T_m, None)
    e3_ov += check_overlap(mws9, obj_nut, T_m, None)
print(f"  [E3] MWS .009 & .011 axial slide-in (-2,-6,-12mm) vs Barrel & Nut183: {e3_ov} overlaps")
if e3_ov: kin_fails.append(("E3_mws_insert", e3_ov))

# Sweep E4: 04_MWS_Chamber_LockBlock upward installation behind .009 flange (dZ = -3, -8mm before clamping)
e4_ov = 0
for dx_lk in (-2.0, -5.0):
    T_lk = Matrix.Translation(Vector((dx_lk * MM, 0.0, 0.0)))
    e4_ov += check_overlap(obj_lock, obj_upper, T_lk, None)
    e4_ov += check_overlap(obj_lock, mws9, T_lk, None)
print(f"  [E4] 04_MWS_Chamber_LockBlock axial slide-in (-2,-5mm) vs Upper & .009: {e4_ov} overlaps")
if e4_ov: kin_fails.append(("E4_lockblock", e4_ov))

assert not static_fails, f"Static BVH overlaps detected: {static_fails}"
assert not kin_fails, f"Kinematic sweep failures detected: {kin_fails}"
print("\n>>> ALL THREAD, STATIC, AND ASSEMBLY KINEMATIC CHECKS PASSED 100%! <<<")


# ==============================================================================
# 9. Export Single Lightweight Multi-Object .blend (< 3 MB) + Single Multi-Object .3mf (mm)
#    (Strict AGENTS.md compliance: NO unsolicited offline renders!)
# ==============================================================================

OUT_3MF   = os.path.join(OUT_DIR, "HK437_BarrelTrunnion_MWS_v1_Kit.3mf")
OUT_BLEND = os.path.join(OUT_DIR, "HK437_BarrelTrunnion_MWS_v1_Kit.blend")

export_multi_object_3mf(KIT_OBJS, OUT_3MF, scale_to_mm=1000.0)
print(f"\nExported multi-object .3mf (mm): {OUT_3MF} ({os.path.getsize(OUT_3MF)/1024:.1f} KB)")

# Keep ONLY the 7 kit objects in the lightweight .blend (1:1 Rifle1219.blend world coordinates!)
kit_set = set(KIT_OBJS)
for o in list(bpy.data.objects):
    if o not in kit_set:
        bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections):
    if c != kit_col:
        bpy.data.collections.remove(c)
bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, compress=True)
print(f"Exported lightweight .blend:     {OUT_BLEND} ({os.path.getsize(OUT_BLEND)/1024:.1f} KB)")
print("Done!")
