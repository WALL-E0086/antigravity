"""Shared Blender 5.3 + FDM + MWS geometry toolkit for the HK437 project.

Import from any scripts/build_*.py:
    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import hk437_lib as lib

Enforces battle-tested project invariants:
  - Strict EAR_CLIP triangulation (avoids Blender 5.3 BEAUTY concave flip bug).
  - Island-safe booleans (`apply_bool_per_island`) preserving internal shells & nm counts.
  - Quantitative watertight / signed-volume / tri-drift mesh checks.
  - True 60-degree ISO RH helical threads with +90 deg / (P/4) pitch-twist proof.
  - Single lightweight multi-object .blend (<3 MB) + mm-unit .3mf export.
  - Cross-platform repo path resolution (Windows + macOS).
"""

import json
import math
import os
import zipfile
from xml.etree.ElementTree import Element, SubElement, tostring

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

MM = 0.001

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FACTS_PATH = os.path.join(REPO_DIR, "knowledge", "hk437_facts.json")

# Verified baseline coordinates (mm; Rifle1219.blend, +X muzzle, -Y right, +Z up)
Y_BAR = 0.164
Z_BAR = 9.191
Z_CH = 34.500
HINGE_X = 95.88
HINGE_Y = -20.12


# ==============================================================================
# Coordinate & Facts Helpers
# ==============================================================================

def w_pt(x_mm, y_mm, z_mm):
    """Convert millimeter tuple to Blender world-space Vector (meters)."""
    return Vector((x_mm * MM, y_mm * MM, z_mm * MM))


def load_facts():
    with open(FACTS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def default_baseline_path():
    facts = load_facts()
    return os.path.join(REPO_DIR, facts["baseline"]["file"])


def open_baseline(filepath=None):
    path = filepath or default_baseline_path()
    bpy.ops.wm.open_mainfile(filepath=path)
    return path


def stock_fold_xf(deg, hinge_x=HINGE_X, hinge_y=HINGE_Y):
    """Rigid Z-axis rotation matrix around Stock.004 hinge (0=unfolded, 180=folded right)."""
    c = Vector((hinge_x * MM, hinge_y * MM, 0.0))
    return Matrix.Translation(c) @ Matrix.Rotation(math.radians(deg), 4, "Z") @ Matrix.Translation(-c)


def rot_barrel_axis(deg, dx_mm=0.0, cy=Y_BAR, cz=Z_BAR):
    """Rigid rotation around barrel axis (Y_BAR, Z_BAR) + axial translation dx_mm along +X."""
    c = Vector((0.0, cy * MM, cz * MM))
    return (
        Matrix.Translation(Vector((dx_mm * MM, 0.0, 0.0)))
        @ Matrix.Translation(c)
        @ Matrix.Rotation(math.radians(deg), 4, "X")
        @ Matrix.Translation(-c)
    )


# ==============================================================================
# Mesh Safety & Primitives
# ==============================================================================

def finalize_bm(bm, do_rd=True):
    if do_rd:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bm.normal_update()
    return bm


def clean_concave_ngons(obj, do_rd=True):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="FIXED", ngon_method="EAR_CLIP")
    if do_rd:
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
    pts = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    bm = bmesh.new()
    vs = [bm.verts.new(w_pt(*p)) for p in pts]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)]:
        bm.faces.new([vs[i] for i in f])
    return finalize_bm(bm)


def make_cyl_x_bm(cy, cz, r, x0, x1, n_seg=64):
    rings = [
        [w_pt(x, cy + r * math.cos(2 * math.pi * i / n_seg), cz + r * math.sin(2 * math.pi * i / n_seg)) for i in range(n_seg)]
        for x in (x0, x1)
    ]
    return make_loft_bm(rings)


def make_extruded_yz_bm(yz_pts, x0, x1):
    return make_loft_bm([[w_pt(x0, y, z) for (y, z) in yz_pts], [w_pt(x1, y, z) for (y, z) in yz_pts]])


def make_extruded_xy_bm(xy_pts, z0, z1):
    return make_loft_bm([[w_pt(x, y, z0) for (x, y) in xy_pts], [w_pt(x, y, z1) for (x, y) in xy_pts]])


def make_tube_profile_x_bm(outer_xr, inner_xr, cy=Y_BAR, cz=Z_BAR, n_seg=64):
    """Watertight hollow coaxial solid of revolution around (cy, cz) along +X."""
    bm = bmesh.new()
    out_rings = [
        [bm.verts.new(w_pt(x, cy + r * math.cos(2 * math.pi * i / n_seg), cz + r * math.sin(2 * math.pi * i / n_seg))) for i in range(n_seg)]
        for x, r in outer_xr
    ]
    in_rings = [
        [bm.verts.new(w_pt(x, cy + r * math.cos(2 * math.pi * i / n_seg), cz + r * math.sin(2 * math.pi * i / n_seg))) for i in range(n_seg)]
        for x, r in inner_xr
    ]
    for k in range(len(out_rings) - 1):
        rA, rB = out_rings[k], out_rings[k + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((rA[i], rA[j], rB[j], rB[i]))
    for k in range(len(in_rings) - 1):
        rA, rB = in_rings[k], in_rings[k + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            bm.faces.new((rA[j], rA[i], rB[i], rB[j]))
    for i in range(n_seg):
        j = (i + 1) % n_seg
        bm.faces.new((out_rings[0][j], out_rings[0][i], in_rings[0][i], in_rings[0][j]))
        bm.faces.new((out_rings[-1][i], out_rings[-1][j], in_rings[-1][j], in_rings[-1][i]))
    return finalize_bm(bm)


# ==============================================================================
# True 60-degree ISO Metric Right-Hand Helical Threads
# ==============================================================================

def iso60_profile_norm(u_frac):
    u = u_frac % 1.0
    if u <= 0.0825 or u >= 0.9175:
        return 0.0
    if u < 0.4375:
        return (u - 0.0825) / (0.4375 - 0.0825)
    if u <= 0.5625:
        return 1.0
    return (0.9175 - u) / (0.9175 - 0.5625)


def make_true_iso_thread_band_bm(
    x0, x1, pitch, r_min, r_maj, is_male,
    r_backing, cy=Y_BAR, cz=Z_BAR, n_seg=48, samples_per_pitch=8, lead_turns=0.5,
):
    assert n_seg % samples_per_pitch == 0
    total_len = x1 - x0
    n_steps = max(4, int(round(total_len / (pitch / samples_per_pitch))))
    dx = total_len / n_steps

    def env(x):
        lead_len = lead_turns * pitch
        if x < x0 + lead_len:
            return max(0.0, (x - x0) / lead_len)
        if x > x1 - lead_len:
            return max(0.0, (x1 - x) / lead_len)
        return 1.0

    bm = bmesh.new()
    th_rings, bk_rings = [], []
    for k in range(n_steps + 1):
        xk = x0 + k * dx
        ek = env(xk)
        t_ring, b_ring = [], []
        for i in range(n_seg):
            phi = 2.0 * math.pi * i / n_seg
            phase = ((xk - x0) / pitch - (i / float(n_seg))) % 1.0
            h = iso60_profile_norm(phase)
            rt = (r_min + ek * h * (r_maj - r_min)) if is_male else (r_maj - ek * (1.0 - h) * (r_maj - r_min))
            c, s = math.cos(phi), math.sin(phi)
            t_ring.append(bm.verts.new(w_pt(xk, cy + rt * c, cz + rt * s)))
            b_ring.append(bm.verts.new(w_pt(xk, cy + r_backing * c, cz + r_backing * s)))
        th_rings.append(t_ring)
        bk_rings.append(b_ring)

    for k in range(n_steps):
        rA, rB = th_rings[k], th_rings[k + 1]
        bA, bB = bk_rings[k], bk_rings[k + 1]
        for i in range(n_seg):
            j = (i + 1) % n_seg
            if is_male:
                bm.faces.new((rA[i], rA[j], rB[j]))
                bm.faces.new((rA[i], rB[j], rB[i]))
                bm.faces.new((bA[j], bA[i], bB[i], bB[j]))
            else:
                bm.faces.new((rA[j], rA[i], rB[j]))
                bm.faces.new((rA[i], rB[i], rB[j]))
                bm.faces.new((bA[i], bA[j], bB[j], bB[i]))

    for i in range(n_seg):
        j = (i + 1) % n_seg
        if is_male:
            bm.faces.new((th_rings[0][j], th_rings[0][i], bk_rings[0][i], bk_rings[0][j]))
            bm.faces.new((th_rings[-1][i], th_rings[-1][j], bk_rings[-1][j], bk_rings[-1][i]))
        else:
            bm.faces.new((bk_rings[0][j], bk_rings[0][i], th_rings[0][i], th_rings[0][j]))
            bm.faces.new((bk_rings[-1][i], bk_rings[-1][j], th_rings[-1][j], th_rings[-1][i]))
    return finalize_bm(bm)


def verify_thread_pitch_twist(name, obj, x_mid, r_check_min, r_check_max, pitch=1.0, cy=Y_BAR, cz=Z_BAR):
    """Assert thread crest angle rotates +90.0 deg per +(pitch/4) axial advance."""
    pts = [(obj.matrix_world @ v.co) * 1000.0 for v in obj.data.vertices]
    angles = []
    for k in range(4):
        xk = x_mid + k * (pitch / 4.0)
        scored = []
        for p in pts:
            if abs(p.x - xk) < 0.03:
                r = math.hypot(p.y - cy, p.z - cz)
                if r_check_min <= r <= r_check_max:
                    scored.append((r, math.degrees(math.atan2(p.z - cz, p.y - cy)) % 360.0))
        target_r = max(t[0] for t in scored)
        crest_phis = [t[1] for t in scored if abs(t[0] - target_r) < 0.02]
        sx = sum(math.cos(math.radians(a)) for a in crest_phis)
        sy = sum(math.sin(math.radians(a)) for a in crest_phis)
        angles.append((xk, math.degrees(math.atan2(sy, sx)) % 360.0))
    deltas = [((angles[k + 1][1] - angles[k][1] + 180.0) % 360.0) - 180.0 for k in range(3)]
    print(f"  [THREAD] {name}: dPhi={[round(d, 1) for d in deltas]} deg")
    for d in deltas:
        assert abs(d - 90.0) < 3.0, f"{name} failed +90 deg / (P/4) twist proof: {d}"


# ==============================================================================
# Booleans (Including Island-Safe Boolean for Multi-Shell CAD like 437.009)
# ==============================================================================

def apply_bool_obj(target_obj, cutter_obj, op="UNION", solver="MANIFOLD", do_rd=True):
    mod = target_obj.modifiers.new("_tmp_mod", "BOOLEAN")
    mod.operation = op
    mod.solver = solver
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    clean_concave_ngons(target_obj, do_rd=do_rd)


def apply_bool_bm(target_obj, cutter_bm, op="DIFFERENCE", solver="MANIFOLD", do_rd=True):
    cob = new_obj_from_bm("_tmp_cut", cutter_bm, bpy.context.scene.collection)
    apply_bool_obj(target_obj, cob, op=op, solver=solver, do_rd=do_rd)
    me = cob.data
    bpy.data.objects.remove(cob, do_unlink=True)
    bpy.data.meshes.remove(me, do_unlink=True)


def apply_bool_per_island(target_obj, cutter_obj, op="UNION"):
    """Separate loose islands, boolean ONLY overlapping islands, then rejoin.
    Critical for 437.009 so non-overlapping internal rail bars aren't dropped!
    """
    bpy.ops.object.select_all(action="DESELECT")
    target_obj.select_set(True)
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.mesh.separate(type="LOOSE")
    parts = list(bpy.context.selected_objects)
    cutter_bvh = bvh_from_obj(cutter_obj)
    hits = [p for p in parts if bvh_from_obj(p).overlap(cutter_bvh)]
    assert hits, "Cutter did not intersect any island of target_obj!"
    for p in hits:
        bm = bmesh.new()
        bm.from_mesh(p.data)
        p_nm = sum(1 for e in bm.edges if not e.is_manifold)
        bm.free()
        solver = "MANIFOLD" if p_nm == 0 else "EXACT"
        apply_bool_obj(p, cutter_obj, op=op, solver=solver, do_rd=False)
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.join()
    bpy.ops.object.select_all(action="DESELECT")


# ==============================================================================
# Verification & Low-Token ASCII Cross-Sections
# ==============================================================================

def bvh_from_obj(obj, xform=None):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    M = obj.matrix_world if xform is None else (xform @ obj.matrix_world)
    bm.transform(M)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="FIXED", ngon_method="EAR_CLIP")
    bm.faces.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def check_overlap(obj_a, obj_b, xform_a=None, xform_b=None):
    return len(bvh_from_obj(obj_a, xform_a).overlap(bvh_from_obj(obj_b, xform_b)))


def check_mesh(name, obj, clean=True, allow_baseline_nm=None):
    if clean:
        clean_concave_ngons(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    vol = bm.calc_volume(signed=True) * 1e9
    v_cnt, f_cnt = len(bm.verts), len(bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="FIXED", ngon_method="EAR_CLIP")
    vol_tri = bm.calc_volume(signed=True) * 1e9
    bm.free()
    print(f"  [CHECK] {name:42s}: V={v_cnt:6d}, F={f_cnt:6d}, nm={nm:2d}, vol={vol:10.1f} mm^3")
    if allow_baseline_nm is None:
        assert nm == 0, f"{name} has {nm} non-manifold edges!"
    else:
        assert nm <= allow_baseline_nm, f"{name} nm grew: {nm} > {allow_baseline_nm}"
    assert vol > 0, f"{name} non-positive volume: {vol}"
    assert abs(vol - vol_tri) < max(2.0, 5e-4 * vol), f"{name} tri volume drift: {vol} vs {vol_tri}"
    return vol, nm


def is_inside_bvh(bvh, pt_mm):
    """3-ray majority-vote point-in-solid test (robust against grazing rays)."""
    dirs = (
        Vector((1.0, 0.13, 0.07)).normalized(),
        Vector((0.07, 1.0, 0.13)).normalized(),
        Vector((0.13, 0.07, 1.0)).normalized(),
    )
    votes = 0
    for dv in dirs:
        p = pt_mm * MM
        hits = 0
        for _ in range(40):
            h = bvh.ray_cast(p, dv)
            if not h[0]:
                break
            hits += 1
            p = h[0] + dv * 1e-5
        if hits % 2 == 1:
            votes += 1
    return votes >= 2


def print_ascii_slice_yz(labeled_bvhs, x_mm, y_min, y_max, z_min, z_max, step_y=1.0, step_z=0.5):
    ys = []
    y = y_max
    while y >= y_min - 1e-6:
        ys.append(round(y, 2))
        y -= step_y
    print(f"YZ slice @ X={x_mm:.2f} mm  (Z top->bot, Y {y_max}->{y_min}, step Y={step_y}, Z={step_z})")
    print("Z\\Y   " + "".join(str(int(round(abs(yv))) % 10) for yv in ys))
    z = z_max
    while z >= z_min - 1e-6:
        row = ""
        for yv in ys:
            pt = Vector((x_mm, yv, z))
            ch = "."
            for sym, bvh in labeled_bvhs:
                if is_inside_bvh(bvh, pt):
                    ch = sym
                    break
            row += ch
        print(f"{z:4.1f}: {row}")
        z -= step_z


# ==============================================================================
# Export: Single Multi-Object .3mf (mm) + Single Lightweight .blend (< 3 MB)
# ==============================================================================

def export_multi_object_3mf(objs, filepath_3mf, scale_to_mm=1000.0):
    ns_core = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    model = Element("model", {"unit": "millimeter", "xml:lang": "en-US", "xmlns": ns_core})
    resources = SubElement(model, "resources")
    build = SubElement(model, "build")
    for idx, obj in enumerate(objs, start=1):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="FIXED", ngon_method="EAR_CLIP")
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
    os.makedirs(os.path.dirname(filepath_3mf), exist_ok=True)
    with zipfile.ZipFile(filepath_3mf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("3D/3dmodel.model", model_xml)


def save_lightweight_blend(kit_objs, kit_col, filepath_blend):
    """Strip everything except kit_objs & kit_col, purge orphans, save compressed .blend."""
    os.makedirs(os.path.dirname(filepath_blend), exist_ok=True)
    kit_set = set(kit_objs)
    for o in list(bpy.data.objects):
        if o not in kit_set:
            bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        if c != kit_col:
            bpy.data.collections.remove(c)
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=filepath_blend, compress=True)


def export_kit_pair(kit_objs, kit_col, out_dir, stem):
    """Export both <stem>.3mf (mm) and lightweight <stem>.blend (1:1 world coords)."""
    out_3mf = os.path.join(out_dir, f"{stem}.3mf")
    out_blend = os.path.join(out_dir, f"{stem}.blend")
    export_multi_object_3mf(kit_objs, out_3mf)
    print(f"Exported .3mf:   {out_3mf} ({os.path.getsize(out_3mf) / 1024:.1f} KB)")
    save_lightweight_blend(kit_objs, kit_col, out_blend)
    print(f"Exported .blend: {out_blend} ({os.path.getsize(out_blend) / 1024:.1f} KB)")
    return out_blend, out_3mf
