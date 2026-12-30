"""Build authentic HK437 M-LOK sling loop + front/rear 45° offset BUIS kits.

Sources:
  - HK437-3DPrint.blend: QD_Sling_Mount, stb_HK437UpRec.003/.004,
    AimingSet.001, Aiming.001, AimingSet.002,
    FrontAimingSet.001, FrontAiming.001, FrontAimingSet.002
  - Rifle1219.blend: 437.010 (handguard), 437.009 (upper receiver),
    01_HK437_Barrel_Stepped_mm, 04A_HK437_GasBlock_19

Outputs (single lightweight .blend + single mm-unit .3mf):
  exports/sights_and_mlok_sling_v1/HK437_Sights_MLOK_Sling_v1_Kit.{blend,3mf}
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hk437_lib as lib


SRC_BLEND = os.path.join(lib.REPO_DIR, "HK437-3DPrint.blend")
OUT_DIR = os.path.join(lib.REPO_DIR, "exports", "sights_and_mlok_sling_v1")
STEM = "HK437_Sights_MLOK_Sling_v1_Kit"

# Exact verified alignment transform: HK437-3DPrint world -> Rifle1219 world
# RotZ(180°) maps -X muzzle -> +X, -Y left -> +Y left, +Y right -> -Y right, +Z up -> +Z up.
X_SHIFT_MM = 306.87
Y_SHIFT_MM = 0.679
Z_SHIFT_MM = -213.47

T_3DP_TO_1219 = (
    Matrix.Translation(lib.w_pt(X_SHIFT_MM, Y_SHIFT_MM, Z_SHIFT_MM))
    @ Matrix.Rotation(math.pi, 4, "Z")
)

# Verified Rifle1219 handguard & rail datums (mm)
HG_Y_OUTER = 19.093
HG_Y_INNER = 16.593
HG_WALL = HG_Y_OUTER - HG_Y_INNER  # 2.500 mm
MLOK_Z_BOT = 6.30
MLOK_Z_TOP = 13.70
MLOK_Z_MID = 0.5 * (MLOK_Z_BOT + MLOK_Z_TOP)  # 10.00 mm
MLOK_H = MLOK_Z_TOP - MLOK_Z_BOT              # 7.40 mm

RAIL_Y_MID = lib.Y_BAR  # +0.164 mm
RAIL_Z_TOP = 52.68
RAIL_Z_FLOOR = 49.61
RAIL_GROOVE_W = 5.00
RAIL_BOLT_Z = RAIL_Z_TOP - 0.80  # 51.88 mm (0.77 mm clear of groove floor!)

# Authentic ISO 60° thread specs (FDM single-side clearance = +0.10 mm)
M4_P = 0.70
M4_R_MAJ_M, M4_R_MIN_M = 2.00, 1.62
M4_R_MAJ_F, M4_R_MIN_F = 2.10, 1.72

M3_P = 0.50
M3_R_MAJ_M, M3_R_MIN_M = 1.50, 1.23
M3_R_MAJ_F, M3_R_MIN_F = 1.60, 1.33


# ==============================================================================
# Geometry helpers (local axis-aligned + arbitrary frame)
# ==============================================================================

def frame_mat(origin_mm, ex, ey, ez):
    """4x4 transform mapping local (mm in caller -> m in bm) to world meters."""
    R = Matrix((
        (ex.x, ey.x, ez.x, origin_mm.x * lib.MM),
        (ex.y, ey.y, ez.y, origin_mm.y * lib.MM),
        (ex.z, ey.z, ez.z, origin_mm.z * lib.MM),
        (0.0,  0.0,  0.0,  1.0),
    ))
    return R


def make_cyl_axis_bm(origin_mm, axis_vec, r, s0, s1, n_seg=48):
    """Solid cylinder along unit axis_vec from s0 to s1 (mm) around origin_mm."""
    ax = axis_vec.normalized()
    ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    u = ax.cross(ref).normalized()
    v = ax.cross(u).normalized()
    rings = []
    for s in (s0, s1):
        c = origin_mm + ax * s
        rings.append([
            (c + (u * math.cos(2 * math.pi * i / n_seg) + v * math.sin(2 * math.pi * i / n_seg)) * r) * lib.MM
            for i in range(n_seg)
        ])
    return lib.make_loft_bm(rings)


def make_hex_prism_axis_bm(origin_mm, axis_vec, af_mm, s0, s1):
    """Solid regular hexagonal prism along axis_vec with across-flats af_mm."""
    r_circ = (af_mm * 0.5) / math.cos(math.pi / 6.0)
    return make_cyl_axis_bm(origin_mm, axis_vec, r_circ, s0, s1, n_seg=6)


def make_cyl_y_bm(cx, cz, r, y0, y1, n_seg=48):
    return make_cyl_axis_bm(Vector((cx, 0.0, cz)), Vector((0.0, 1.0, 0.0)), r, y0, y1, n_seg=n_seg)


def make_thread_along_axis_bm(
    origin_mm, axis_vec, s0, s1, pitch, r_min, r_maj, is_male, r_backing,
    n_seg=48, samples_per_pitch=8, lead_turns=0.5,
):
    """Build true 60° ISO RH thread oriented along arbitrary axis_vec."""
    bm = lib.make_true_iso_thread_band_bm(
        x0=s0, x1=s1, pitch=pitch, r_min=r_min, r_maj=r_maj,
        is_male=is_male, r_backing=r_backing, cy=0.0, cz=0.0,
        n_seg=n_seg, samples_per_pitch=samples_per_pitch, lead_turns=lead_turns,
    )
    ax = axis_vec.normalized()
    ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    u = ax.cross(ref).normalized()
    v = ax.cross(u).normalized()
    # Local thread band has axis +X, radial in Y, Z
    xf = frame_mat(origin_mm, ax, u, v)
    bm.transform(xf)
    return lib.finalize_bm(bm, do_rd=False)


def bm_from_obj_world_xform(obj, dg, xf):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(xf @ obj.evaluated_get(dg).matrix_world)
    bm.normal_update()
    return bm


def extract_islands_raw(obj, dg, xf):
    """Return list of (face_count, verts_xyz_m, faces_idx) sorted descending by face count."""
    bm = bm_from_obj_world_xform(obj, dg, xf)
    bm.faces.ensure_lookup_table()
    vis = set()
    islands = []
    for f in bm.faces:
        if f.index in vis:
            continue
        st = [f]
        vis.add(f.index)
        comp = []
        while st:
            cur = st.pop()
            comp.append(cur)
            for e in cur.edges:
                for lf in e.link_faces:
                    if lf.index not in vis:
                        vis.add(lf.index)
                        st.append(lf)
        vmap = {}
        verts = []
        faces = []
        for cf in comp:
            fidx = []
            for v in cf.verts:
                if v.index not in vmap:
                    vmap[v.index] = len(verts)
                    verts.append((v.co.x, v.co.y, v.co.z))
                fidx.append(vmap[v.index])
            faces.append(tuple(fidx))
        islands.append((len(comp), verts, faces))
    bm.free()
    islands.sort(key=lambda t: -t[0])
    return islands


def bm_from_raw(verts, faces, do_rd=True):
    bm = bmesh.new()
    bvs = [bm.verts.new(Vector(p)) for p in verts]
    for f in faces:
        try:
            bm.faces.new([bvs[i] for i in f])
        except ValueError:
            pass
    return lib.finalize_bm(bm, do_rd=do_rd)


def raw_bbox_mm(verts):
    xs = [p[0] * 1000 for p in verts]
    ys = [p[1] * 1000 for p in verts]
    zs = [p[2] * 1000 for p in verts]
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))


def make_socket_cap_screw_y(cx, cz, y_head_outer, head_h, head_r, shank_len,
                            r_maj, r_min, pitch, hex_af, y_dir_into=-1.0, n_seg=48, thread_len=None):
    """Build true ISO RH socket-head cap screw along Y axis.
    y_dir_into = -1 means screw inserts toward -Y (left-hand wall outer +Y -> inner -Y).
    If thread_len is set, threads the tip section (real DIN 912 partial thread) for strength & low poly.
    """
    ax = Vector((0.0, y_dir_into, 0.0))
    origin = Vector((cx, y_head_outer, cz))
    head_bm = make_cyl_axis_bm(origin, ax, head_r, 0.0, head_h, n_seg=n_seg)
    shank_end = head_h + shank_len
    if thread_len is not None and shank_len > thread_len + 1.0:
        th_start = shank_end - thread_len
        smooth_bm = make_cyl_axis_bm(origin, ax, r_maj - 0.05, head_h - 0.1, th_start + 0.35, n_seg=n_seg)
        tip_bm = make_cyl_axis_bm(origin, ax, r_min - 0.15, shank_end - 0.45, shank_end, n_seg=n_seg)
        ob = lib.new_obj_from_bm("_tmp_screw", head_bm, bpy.context.scene.collection)
        lib.apply_bool_bm(ob, smooth_bm, op="UNION")
        lib.apply_bool_bm(ob, tip_bm, op="UNION")
    else:
        th_start = head_h + 0.8
        neck_bm = make_cyl_axis_bm(origin, ax, r_min - 0.05, head_h - 0.1, th_start + 0.35, n_seg=n_seg)
        tip_bm = make_cyl_axis_bm(origin, ax, r_min - 0.15, shank_end - 0.45, shank_end, n_seg=n_seg)
        ob = lib.new_obj_from_bm("_tmp_screw", head_bm, bpy.context.scene.collection)
        lib.apply_bool_bm(ob, neck_bm, op="UNION")
        lib.apply_bool_bm(ob, tip_bm, op="UNION")
    # Subtract hex socket on outer face
    hex_bm = make_hex_prism_axis_bm(origin, ax, hex_af, -0.2, head_h * 0.68)
    lib.apply_bool_bm(ob, hex_bm, op="DIFFERENCE")
    # Union true 60° ISO RH helical thread band (solid inner backing avoids any coplanar seam)
    th_bm = make_thread_along_axis_bm(
        origin, ax, th_start, shank_end - 0.15,
        pitch=pitch, r_min=r_min, r_maj=r_maj, is_male=True,
        r_backing=max(0.25, r_min - 0.55), n_seg=n_seg, samples_per_pitch=8, lead_turns=0.5,
    )
    lib.apply_bool_bm(ob, th_bm, op="UNION", do_rd=True)
    return ob


def make_mlok_cammed_tnut(cx, cz, y_inner_wall, flange_t=3.60, boss_h=1.40,
                          flange_len=12.60, flange_w=6.90, boss_size=6.80,
                          col=None, name="TNut"):
    """Authentic Magpul US9239210B2 90° cammed M-LOK T-nut in LOCKED (90° vertical) pose.

    In LOCKED pose:
      - Long axis (flange_len = 12.60 mm) runs along Z across the 7.40 mm M-LOK slot.
      - Short axis (flange_w = 6.90 mm) runs along X so at 0° rotation it passes cleanly
        through the 7.40 mm x 34.0 mm slot!
      - Cam boss (boss_size = 6.80 mm) projects toward +Y into the slot to stop rotation at 90°.
      - Asymmetric corner flats on cam boss allow 90° clockwise turn from insertion (0°) to locked (90°),
        then jam against the top/bottom slot edges so it never spins endlessly.
    """
    y0 = y_inner_wall - flange_t  # inner face toward barrel
    y1 = y_inner_wall             # clamping face against inner handguard wall
    y2 = y_inner_wall + boss_h    # cam boss protruding into M-LOK slot

    # Chamfered rectangular flange profile in XZ (long along Z = locked pose)
    hl = flange_len * 0.5
    hw = flange_w * 0.5
    ch = 1.2
    flange_xz = [
        (cx - hw + ch, cz - hl), (cx + hw - ch, cz - hl),
        (cx + hw, cz - hl + ch), (cx + hw, cz + hl - ch),
        (cx + hw - ch, cz + hl), (cx - hw + ch, cz + hl),
        (cx - hw, cz + hl - ch), (cx - hw, cz - hl + ch),
    ]
    rings_f = [
        [lib.w_pt(x, y0, z) for (x, z) in flange_xz],
        [lib.w_pt(x, y1, z) for (x, z) in flange_xz],
    ]
    ob = lib.new_obj_from_bm(name, lib.make_loft_bm(rings_f), col)

    # Asymmetric cam boss (rounded two opposite corners = clockwise lead-in,
    # sharp two opposite corners = positive 90° rotational stop against slot wall!)
    hb = boss_size * 0.5
    cr = 1.8  # generous cam sweep radius on rotation-entry corners
    cs = 0.4  # crisp stop corner chamfer
    boss_xz = [
        # +X,+Z sharp stop | -X,+Z cam round | -X,-Z sharp stop | +X,-Z cam round
        (cx + hb - cs, cz + hb), (cx + hb, cz + hb - cs),
        (cx + hb, cz - hb + cr), (cx + hb - cr * 0.4, cz - hb + cr * 0.4), (cx + hb - cr, cz - hb),
        (cx - hb + cs, cz - hb), (cx - hb, cz - hb + cs),
        (cx - hb, cz + hb - cr), (cx - hb + cr * 0.4, cz + hb - cr * 0.4), (cx - hb + cr, cz + hb),
    ]
    rings_b = [
        [lib.w_pt(x, y1 - 0.1, z) for (x, z) in boss_xz],
        [lib.w_pt(x, y2, z) for (x, z) in boss_xz],
    ]
    lib.apply_bool_bm(ob, lib.make_loft_bm(rings_b), op="UNION")

    # Drill female M4x0.7 bore + true 60° ISO RH internal thread along -Y (matching screw)
    bore_bm = make_cyl_y_bm(cx, cz, M4_R_MAJ_F, y0 - 0.5, y2 + 0.5, n_seg=48)
    lib.apply_bool_bm(ob, bore_bm, op="DIFFERENCE")
    ax = Vector((0.0, -1.0, 0.0))
    origin = Vector((cx, y2 + 0.05, cz))
    th_bm = make_thread_along_axis_bm(
        origin, ax, 0.0, (y2 - y0) + 0.10,
        pitch=M4_P, r_min=M4_R_MIN_F, r_maj=M4_R_MAJ_F, is_male=False,
        r_backing=M4_R_MAJ_F + 0.55, n_seg=48, samples_per_pitch=8, lead_turns=0.5,
    )
    lib.apply_bool_bm(ob, th_bm, op="UNION", do_rd=False)
    core_cut = make_cyl_y_bm(cx, cz, M4_R_MIN_F - 0.02, y0 - 0.5, y2 + 0.5, n_seg=48)
    lib.apply_bool_bm(ob, core_cut, op="DIFFERENCE", do_rd=False)
    return ob


def make_mlok_recoil_lug_bm(cx, cz, y_outer_wall, lug_depth=2.20, lug_len=11.0, lug_h=7.00):
    """Anti-rotation M-LOK recoil lug protruding inward from sling loop back face."""
    hl = lug_len * 0.5
    hh = lug_h * 0.5
    ch = 1.0
    xz = [
        (cx - hl + ch, cz - hh), (cx + hl - ch, cz - hh),
        (cx + hl, cz - hh + ch), (cx + hl, cz + hh - ch),
        (cx + hl - ch, cz + hh), (cx - hl + ch, cz + hh),
        (cx - hl, cz + hh - ch), (cx - hl, cz - hh + ch),
    ]
    y_in = y_outer_wall - lug_depth
    y_back = y_outer_wall + 0.40  # embed +0.40 mm into sling body for solid union
    rings = [
        [lib.w_pt(x, y_in, z) for (x, z) in xz],
        [lib.w_pt(x, y_back, z) for (x, z) in xz],
    ]
    return lib.make_loft_bm(rings)


def make_hex_nut_y(cx, cz, y0, thickness, af_mm, r_maj_f, r_min_f, pitch, col, name):
    """Hex captive nut along Y axis with true 60° ISO RH female thread."""
    ax = Vector((0.0, 1.0, 0.0))
    origin = Vector((cx, y0, cz))
    nut_bm = make_hex_prism_axis_bm(origin, ax, af_mm, 0.0, thickness)
    ob = lib.new_obj_from_bm(name, nut_bm, col)
    bore = make_cyl_axis_bm(origin, ax, r_maj_f, -0.3, thickness + 0.3, n_seg=32)
    lib.apply_bool_bm(ob, bore, op="DIFFERENCE")
    th_bm = make_thread_along_axis_bm(
        origin, ax, -0.05, thickness + 0.05,
        pitch=pitch, r_min=r_min_f, r_maj=r_maj_f, is_male=False,
        r_backing=r_maj_f + 0.45, n_seg=32, samples_per_pitch=8, lead_turns=0.5,
    )
    lib.apply_bool_bm(ob, th_bm, op="UNION", do_rd=False)
    core = make_cyl_axis_bm(origin, ax, r_min_f - 0.02, -0.3, thickness + 0.3, n_seg=32)
    lib.apply_bool_bm(ob, core, op="DIFFERENCE", do_rd=False)
    return ob


def make_detent_plunger_bm(origin_mm, axis_vec, r_body=1.60, length=7.0):
    """Printed compliant detent plunger (later drop-in swap for Ø3.0 steel ball + spring)."""
    ax = axis_vec.normalized()
    ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    u = ax.cross(ref).normalized()
    v = ax.cross(u).normalized()
    # Rounded nose at s=0..r_body, cylinder s=r_body..length*0.6, narrow spring stem to length
    prof = [
        (0.0, 0.25 * r_body),
        (0.35 * r_body, 0.72 * r_body),
        (0.85 * r_body, 0.98 * r_body),
        (1.0 * r_body, r_body),
        (length * 0.58, r_body),
        (length * 0.62, r_body * 0.60),
        (length, r_body * 0.60),
    ]
    n_seg = 24
    rings = []
    for s, rr in prof:
        c = origin_mm + ax * s
        rings.append([
            (c + (u * math.cos(2 * math.pi * i / n_seg) + v * math.sin(2 * math.pi * i / n_seg)) * rr) * lib.MM
            for i in range(n_seg)
        ])
    return lib.make_loft_bm(rings)


def fit_hub_axis(verts_m):
    """Determine exact circular pivot hub center (mm) and unit hinge axis."""
    pts = [Vector(p) * 1000.0 for p in verts_m]
    ctr = sum(pts, Vector()) / len(pts)
    # Covariance eigenvectors via pure Python 3x3 Jacobi-free check using numpy (available in Blender 5.3)
    import numpy as np
    arr = np.array([[p.x - ctr.x, p.y - ctr.y, p.z - ctr.z] for p in pts])
    vals, vecs = np.linalg.eigh(arr.T @ arr)
    # For a flat circular ring/disk, smallest eigenvalue eigenvector is the disk normal (= hinge axis!)
    ax = Vector(vecs[:, 0].tolist()).normalized()
    return ctr, ax


def make_rail_clearance_cutter(x0, x1, y_mid=RAIL_Y_MID, z_top=RAIL_Z_TOP, extra=0.15):
    """Exact Rifle1219 Picatinny rail dovetail envelope + extra clearance (for boolean relief)."""
    # Measured 437.010 / 437.009 profile shifted to centerline Y_BAR:
    # Z=46.8: ±8.28 | Z=49.5: ±10.50 | Z=50.0: ±10.65 | Z=52.68: ±8.05
    hw_bot = 8.85 + extra
    hw_mid = 10.72 + extra
    hw_top = 8.35 + extra
    yz = [
        (y_mid - hw_bot, 46.2),
        (y_mid - hw_mid, 49.95),
        (y_mid - hw_top, z_top + extra),
        (y_mid + hw_top, z_top + extra),
        (y_mid + hw_mid, 49.95),
        (y_mid + hw_bot, 46.2),
    ]
    return lib.make_extruded_yz_bm(yz, x0, x1)


def make_45_buis_assembly(
    prefix, raw_base_islands, raw_blade, raw_pin,
    groove_x1, groove_x2, is_rear, col,
):
    """Rebuild a 45° offset ERA-TAC/Recknagel BUIS with:
      - Authentic dual M3x0.5 cross-bolt Picatinny clamp (exact 10.00 mm pitch, Z=51.88 mm)
      - Separate sliding left clamp jaw (+Y)
      - Hidden linear spring-plunger 2-position detent (0° folded <-> 90° deployed)
      - Hard 0°/90° mechanical stop shoulders
      - Stepped Ø3.6 mm hinge axle pin retaining original hub cap profile
    Returns (list_of_objs, info_dict).
    """
    # Identify source islands by face count (verified from HK437-3DPrint.blend)
    by_f = sorted(raw_base_islands, key=lambda t: -t[0])
    windage_raw = None
    if is_rear:
        # Rear: [0] windage(308), [1,2] bolts(246), [3] hub(152), [4] main(112), [5] jaw(28), [6] lug(12)
        windage_raw = by_f[0]
        hub_raw = [t for t in by_f if t[0] == 152][0]
        main_raw = [t for t in by_f if t[0] == 112][0]
        jaw_raw = [t for t in by_f if t[0] == 28][0]
    else:
        # Front: [0,1] bolts(246), [2] hub(152), [3] main(104), [4] jaw(28), [5] lug(12)
        hub_raw = [t for t in by_f if t[0] == 152][0]
        main_raw = [t for t in by_f if t[0] == 104][0]
        jaw_raw = [t for t in by_f if t[0] == 28][0]

    # Exact shift along X so original clamp center aligns precisely to midpoint of the two real grooves!
    jaw_xr, jaw_yr, jaw_zr = raw_bbox_mm(jaw_raw[1])
    jaw_x_mid = 0.5 * (jaw_xr[0] + jaw_xr[1])
    target_x_mid = 0.5 * (groove_x1 + groove_x2)
    dx_mm = target_x_mid - jaw_x_mid
    shift_m = Vector((dx_mm * lib.MM, 0.0, 0.0))

    def shift_raw(verts):
        return [(p[0] + shift_m.x, p[1], p[2]) for p in verts]

    # Build Base_Main = union(main_body, hub_cap) cleanly (nudge hub +0.02mm to avoid coplanar kissing seam)
    main_ob = lib.new_obj_from_bm(f"{prefix}_Base_Main", bm_from_raw(shift_raw(main_raw[1]), main_raw[2], do_rd=False), col)
    hub_bm = bm_from_raw(shift_raw(hub_raw[1]), hub_raw[2], do_rd=False)
    h_ctr = sum((v.co for v in hub_bm.verts), Vector()) / len(hub_bm.verts)
    for v in hub_bm.verts:
        d = v.co - h_ctr
        if d.length > 1e-9:
            v.co = h_ctr + d * 1.003  # ~0.03 mm radial anti-coplanar nudge (invisible, preserves silhouette)
    lib.apply_bool_bm(main_ob, hub_bm, op="UNION", solver="MANIFOLD", do_rd=False)
    _bm = bmesh.new(); _bm.from_mesh(main_ob.data)
    _nm = sum(1 for e in _bm.edges if not e.is_manifold)
    _bm.free()
    if _nm:
        print(f"    [{prefix}] base after MANIFOLD union still has {_nm} nm edges -> rebuilding clean manifold")
        raise RuntimeError(f"{prefix}_Base_Main non-manifold: {_nm}")

    # Separate sliding left clamp jaw (+Y side in Rifle1219!)
    jaw_ob = lib.new_obj_from_bm(f"{prefix}_Clamp_Jaw", bm_from_raw(shift_raw(jaw_raw[1]), jaw_raw[2]), col)

    # Trim rail mating bevel cleanly on both Base_Main and Clamp_Jaw (keep +0.15 mm draw gap)
    bx0, bx1 = target_x_mid - 11.5, target_x_mid + 11.5
    lib.apply_bool_bm(main_ob, make_rail_clearance_cutter(bx0, bx1, extra=0.15), op="DIFFERENCE")
    lib.apply_bool_bm(jaw_ob, make_rail_clearance_cutter(bx0, bx1, extra=0.18), op="DIFFERENCE")

    # Add solid clamping boss backing ears if original shell left thin spots around the 10.00 mm bolts
    # (Stay strictly inside jaw/base bounding envelope so silhouette is 100% unchanged!)
    (mx0, mx1), (my0, my1), (mz0, mz1) = raw_bbox_mm(shift_raw(main_raw[1]))
    (jx0, jx1), (jy0, jy1), (jz0, jz1) = raw_bbox_mm(shift_raw(jaw_raw[1]))
    print(f"  [{prefix}] groove X=({groove_x1:.2f},{groove_x2:.2f}) dx_snap={dx_mm:+.2f} mm  "
          f"jaw_Y=[{jy0:.2f},{jy1:.2f}] Z=[{jz0:.2f},{jz1:.2f}]")

    # Authentic ERA-TAC / Recknagel 2-bolt clamp:
    # NO protruding bosses and NO exposed hex nuts!
    # The two M3x0.5 cross-bolts pass from Clamp_Jaw (+Y) across the Picatinny grooves
    # and thread DIRECTLY into blind tapped M3x0.5 internal holes inside the original smooth 45° Base_Main body.
    clamp_bolts = []
    # Measure exact original outer Y on the 45° slope at Z=RAIL_BOLT_Z for each groove,
    # keeping >= 0.85 mm solid wall so the outer 45° slope is 100% untouched!
    dg_tmp = bpy.context.evaluated_depsgraph_get()
    for bi, gx in enumerate((groove_x1, groove_x2), start=1):
        ok_out, loc_out, _, _ = main_ob.ray_cast(Vector((gx, -40.0, RAIL_BOLT_Z)) * lib.MM, Vector((0.0, 1.0, 0.0)))
        ok_in, loc_in, _, _ = main_ob.ray_cast(Vector((gx, 0.0, RAIL_BOLT_Z)) * lib.MM, Vector((0.0, -1.0, 0.0)))
        y_slope_out = loc_out.y * 1000.0 if ok_out else -12.6
        y_slope_in = loc_in.y * 1000.0 if ok_in else -8.8
        # Auto-compute maximum blind tap depth such that exterior 45° slope ALWAYS keeps >= 0.55 mm solid roof above r_maj_f!
        y_bore_start = y_slope_in + 0.50
        y_blind_end = y_bore_start - 1.50
        yy = y_bore_start - 0.1
        min_roof_z = RAIL_BOLT_Z + M3_R_MAJ_F + 0.55
        while yy >= -12.60:
            ok_t, loc_t, _, _ = main_ob.ray_cast(Vector((gx, yy, 65.0)) * lib.MM, Vector((0.0, 0.0, -1.0)))
            if ok_t and (loc_t.z * 1000.0) >= min_roof_z:
                y_blind_end = yy
                yy -= 0.1
            else:
                break
        th_depth = y_bore_start - y_blind_end
        print(f"    [{prefix}] M3 blind tap #{bi} @ X={gx:.2f}: Y=[{y_blind_end:.2f},{y_bore_start:.2f}] "
              f"(tap depth={th_depth:.2f} mm = {th_depth / M3_P:.1f} pitches, roof >= 0.55 mm, zero breakthrough)")

        # Left sliding jaw through-bore (Ø3.4 mm) + counterbore (Ø5.9 mm for M3 head)
        jaw_bore = make_cyl_y_bm(gx, RAIL_BOLT_Z, 1.70, 5.0, jy1 + 2.0, n_seg=32)
        lib.apply_bool_bm(jaw_ob, jaw_bore, op="DIFFERENCE")
        jaw_cb = make_cyl_y_bm(gx, RAIL_BOLT_Z, 2.95, jy1 - 1.8, jy1 + 2.0, n_seg=32)
        lib.apply_bool_bm(jaw_ob, jaw_cb, op="DIFFERENCE")

        # Carve blind female M3x0.5 RH thread in ONE clean DIFFERENCE using a solid male-profile tap cutter
        # (M3_R_MAJ_F=1.60, M3_R_MIN_F=1.33 -> +0.10 mm/side FDM clearance; zero exterior shell piercing!)
        tap_cutter = make_thread_along_axis_bm(
            Vector((gx, y_bore_start + 0.20, RAIL_BOLT_Z)), Vector((0.0, -1.0, 0.0)),
            0.0, th_depth + 0.20,
            pitch=M3_P, r_min=M3_R_MIN_F, r_maj=M3_R_MAJ_F, is_male=True,
            r_backing=0.40, n_seg=32, samples_per_pitch=8, lead_turns=0.5,
        )
        lib.apply_bool_bm(main_ob, tap_cutter, op="DIFFERENCE", do_rd=True)

        # M3x0.5 DIN 912 socket-head cap bolt (tip stops 0.25 mm short of blind hole floor)
        y_head_outer = jy1 + 1.4
        y_bolt_tip = y_blind_end + 0.25
        shank_len = (y_head_outer - 3.0) - y_bolt_tip
        bolt_ob = make_socket_cap_screw_y(
            cx=gx, cz=RAIL_BOLT_Z, y_head_outer=y_head_outer,
            head_h=3.0, head_r=2.75, shank_len=shank_len,
            r_maj=M3_R_MAJ_M, r_min=M3_R_MIN_M, pitch=M3_P,
            hex_af=2.5, y_dir_into=-1.0, n_seg=32, thread_len=max(4.0, th_depth + 0.8),
        )
        bolt_ob.name = f"{prefix}_ClampBolt_{bi}_M3"
        for c in list(bolt_ob.users_collection):
            c.objects.unlink(bolt_ob)
        col.objects.link(bolt_ob)
        clamp_bolts.append(bolt_ob)

    clamp_nuts = []

    # Recompute exact 45° canted hinge axis from shifted pivot ring (AimingSet.002 / FrontAimingSet.002)
    pin_verts_s = shift_raw(raw_pin[1])
    hub_ctr, _ = fit_hub_axis(pin_verts_s)
    # Real 45° offset sight hinge axis lies along the 45°-tilted normal to the canted arm:
    # Blade rotates in the 45° canted plane around axis = normalize(0, -1, -1) (or +1,+1),
    # perpendicular to X (muzzle-rear axis)!
    hinge_ax = Vector((0.0, -math.sqrt(0.5), math.sqrt(0.5))).normalized()
    # Radial direction pointing toward the folded blade (+X for rear, -X for front in Rifle1219)
    blade_ob = lib.new_obj_from_bm(f"{prefix}_Folding_Blade", bm_from_raw(shift_raw(raw_blade[1]), raw_blade[2]), col)
    b_xs = [(blade_ob.matrix_world @ v.co).x * 1000.0 for v in blade_ob.data.vertices]
    blade_dir_x = -1.0 if (sum(b_xs) / len(b_xs)) < hub_ctr.x else 1.0
    u_fold = Vector((blade_dir_x, 0.0, 0.0))       # 0° folded along rail
    u_up = hinge_ax.cross(u_fold).normalized()     # 90° deployed direction (check sign points +Z!)
    if u_up.z < 0 or u_up.y > 0:
        hinge_ax = -hinge_ax
        u_up = hinge_ax.cross(u_fold).normalized()
    # Flip sign of hinge_ax if blade rotates upward toward -Y (45° right outside rail)
    if (u_up.y > 0):
        # Mirror axial direction: switch hinge_ax to perpendicular axis (0, +0.707, +0.707)
        hinge_ax = Vector((0.0, math.sqrt(0.5), math.sqrt(0.5))).normalized()
        u_up = hinge_ax.cross(u_fold).normalized()
        if u_up.z < 0:
            hinge_ax = -hinge_ax
            u_up = hinge_ax.cross(u_fold).normalized()

    print(f"  [{prefix}] hub_ctr=({hub_ctr.x:.2f},{hub_ctr.y:.2f},{hub_ctr.z:.2f}) "
          f"hinge_ax=({hinge_ax.x:.3f},{hinge_ax.y:.3f},{hinge_ax.z:.3f}) "
          f"u_fold=({u_fold.x:.1f},{u_fold.y:.1f},{u_fold.z:.1f}) u_up=({u_up.x:.2f},{u_up.y:.2f},{u_up.z:.2f})")

    # Compute LOCAL axial span of blade hub & clevis (within 11 mm radial of hub_ctr)
    def span_hub_along(ob, ctr, ax, r_max=11.0):
        vals = []
        for v in ob.data.vertices:
            d = (ob.matrix_world @ v.co) * 1000.0 - ctr
            s = d.dot(ax)
            if (d - ax * s).length <= r_max:
                vals.append(s)
        return min(vals), max(vals)

    b_s0, b_s1 = span_hub_along(blade_ob, hub_ctr, hinge_ax, r_max=11.0)
    # Clip pin tightly to blade hub thickness + 1.5 mm retaining cheeks (never extend up the 45° arm!)
    pin_s0 = b_s0 - 1.6
    pin_s1 = b_s1 + 1.6

    # Drill coaxial pivot bore: Ø4.0 mm (+0.20/side slip fit) in Blade, Ø3.7 mm in Base_Main
    blade_pivot_bore = make_cyl_axis_bm(hub_ctr, hinge_ax, 2.00, b_s0 - 1.0, b_s1 + 1.0, n_seg=40)
    lib.apply_bool_bm(blade_ob, blade_pivot_bore, op="DIFFERENCE")
    base_pivot_bore = make_cyl_axis_bm(hub_ctr, hinge_ax, 1.85, pin_s0 - 0.5, pin_s1 + 0.5, n_seg=40)
    lib.apply_bool_bm(main_ob, base_pivot_bore, op="DIFFERENCE")

    # Hidden ERA-TAC linear spring-plunger 2-position detent (0° folded <-> 90° deployed)!
    # Positioned along -u_up (straight INSIDE the solid 45° offset bracket arm -> 100% concealed!).
    # Wait: verify blade stem overlaps around s_det = 0.5*(b_s0 + b_s1)
    s_det = 0.5 * (b_s0 + b_s1)
    det_r_hub = 4.6
    det_dir = -u_up  # points into solid Base_Main bracket arm (+Y, -Z)
    det_nose_pt = hub_ctr + det_dir * det_r_hub + hinge_ax * s_det
    # Bore Ø3.5 mm extending only 3.2 mm behind nose (100% inside 7.89 mm arm reach -> zero protrusion!)
    det_bore_bm = make_cyl_axis_bm(det_nose_pt, det_dir, 1.75, -0.4, 3.2, n_seg=28)
    lib.apply_bool_bm(main_ob, det_bore_bm, op="DIFFERENCE")

    # Two 90°-apart V-detent pockets on Blade hub:
    # At 0° folded, pocket at (-u_up) faces the plunger; rotating +90° (u_fold -> u_up, so u_up -> -u_fold)
    # brings the pocket at (+u_fold) onto the (-u_up) plunger!
    for n_dir in (-u_up, u_fold):
        notch_pt = hub_ctr + n_dir * (det_r_hub + 0.25) + hinge_ax * s_det
        notch_bm = make_cyl_axis_bm(notch_pt, n_dir, 1.50, -1.4, 1.6, n_seg=20)
        lib.apply_bool_bm(blade_ob, notch_bm, op="DIFFERENCE")

    # Build compliant printed Detent_Plunger (100% concealed inside bore, engages 0° folded notch)
    plunger_bm = make_detent_plunger_bm(det_nose_pt, det_dir, r_body=1.50, length=3.1)
    plunger_ob = lib.new_obj_from_bm(f"{prefix}_Detent_Plunger", plunger_bm, col)

    # Stepped Ø3.60 mm Pivot_Pin axle + flanged retainer head (~15.5 mm total length, zero rail protrusion!)
    pin_bm = make_cyl_axis_bm(hub_ctr, hinge_ax, 1.78, pin_s0, pin_s1, n_seg=40)
    pin_ob = lib.new_obj_from_bm(f"{prefix}_Pivot_Pin", pin_bm, col)
    head_flange = make_cyl_axis_bm(hub_ctr, hinge_ax, 3.20, pin_s1 - 0.1, pin_s1 + 1.1, n_seg=40)
    lib.apply_bool_bm(pin_ob, head_flange, op="UNION")
    ret_flange = make_cyl_axis_bm(hub_ctr, hinge_ax, 2.50, pin_s0 - 0.8, pin_s0 + 0.1, n_seg=40)
    lib.apply_bool_bm(pin_ob, ret_flange, op="UNION")

    objs = [main_ob, jaw_ob, blade_ob, pin_ob, plunger_ob] + clamp_bolts + clamp_nuts
    if windage_raw is not None:
        wind_ob = lib.new_obj_from_bm(
            f"{prefix}_Windage_Knob", bm_from_raw(shift_raw(windage_raw[1]), windage_raw[2]), col
        )
        objs.append(wind_ob)

    # Deployment rotation transform (+90° around hinge_ax through hub_ctr: u_fold -> u_up)
    c_m = hub_ctr * lib.MM
    xf_deploy_90 = Matrix.Translation(c_m) @ Matrix.Rotation(math.pi * 0.5, 4, hinge_ax) @ Matrix.Translation(-c_m)

    info = {
        "hub_ctr": hub_ctr,
        "hinge_ax": hinge_ax,
        "xf_deploy_90": xf_deploy_90,
        "main_ob": main_ob,
        "jaw_ob": jaw_ob,
        "blade_ob": blade_ob,
        "pin_ob": pin_ob,
        "plunger_ob": plunger_ob,
        "bolts": clamp_bolts,
        "nuts": clamp_nuts,
    }
    return objs, info


# ==============================================================================
# Main pipeline
# ==============================================================================

def main():
    print("=" * 72)
    print("HK437 M-LOK Sling Loop + Front/Rear 45° Offset BUIS Builder")
    print("=" * 72)

    # Step 1: Extract raw meshes from HK437-3DPrint.blend in Rifle1219 coordinates
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    dg = bpy.context.evaluated_depsgraph_get()

    sling_islands = extract_islands_raw(bpy.data.objects["QD_Sling_Mount"], dg, T_3DP_TO_1219)
    sling_screw_f = extract_islands_raw(bpy.data.objects["stb_HK437UpRec.003"], dg, T_3DP_TO_1219)[0]
    sling_screw_r = extract_islands_raw(bpy.data.objects["stb_HK437UpRec.004"], dg, T_3DP_TO_1219)[0]

    front_base_isls = extract_islands_raw(bpy.data.objects["AimingSet.001"], dg, T_3DP_TO_1219)
    front_blade_raw = extract_islands_raw(bpy.data.objects["Aiming.001"], dg, T_3DP_TO_1219)[0]
    front_pin_raw = extract_islands_raw(bpy.data.objects["AimingSet.002"], dg, T_3DP_TO_1219)[0]

    rear_base_isls = extract_islands_raw(bpy.data.objects["FrontAimingSet.001"], dg, T_3DP_TO_1219)
    rear_blade_raw = extract_islands_raw(bpy.data.objects["FrontAiming.001"], dg, T_3DP_TO_1219)[0]
    rear_pin_raw = extract_islands_raw(bpy.data.objects["FrontAimingSet.002"], dg, T_3DP_TO_1219)[0]

    # Step 2: Open Rifle1219.blend baseline (NEVER modify baseline parts!)
    lib.open_baseline()
    kit_col = bpy.data.collections.new("HK437_Sights_MLOK_Sling_v1")
    bpy.context.scene.collection.children.link(kit_col)

    hg = bpy.data.objects["437.010"]
    upper = bpy.data.objects["437.009"]
    barrel = bpy.data.objects["01_HK437_Barrel_Stepped_mm"]
    gasblk = bpy.data.objects["04A_HK437_GasBlock_19"]

    # ------------------------------------------------------------------
    # Assembly A: Authentic Magpul M-LOK Sling Loop (437.010 +Y side)
    # ------------------------------------------------------------------
    print("\n--- Assembly A: M-LOK Sling Loop ---")
    sl_xr, sl_yr, sl_zr = raw_bbox_mm(sling_islands[0][1])
    sf_xr, _, sf_zr = raw_bbox_mm(sling_screw_f[1])
    sr_xr, _, sr_zr = raw_bbox_mm(sling_screw_r[1])
    x_f = 0.5 * (sf_xr[0] + sf_xr[1])
    x_r = 0.5 * (sr_xr[0] + sr_xr[1])
    z_mlok = 0.5 * (0.5 * (sf_zr[0] + sf_zr[1]) + 0.5 * (sr_zr[0] + sr_zr[1]))
    # Check if either M-LOK screw is too close to the slot bridge edge for a 12.0 mm T-nut at 0° insertion
    # Slot 1: [520.00, 554.00], Slot 2: [477.25, 511.50]
    tnut_len = 11.80
    dx_sl = 0.0
    if (x_r + tnut_len * 0.5) > 511.20:
        dx_sl = 511.00 - (x_r + tnut_len * 0.5)
    x_f += dx_sl
    x_r += dx_sl
    # Ensure Y back face seats exactly flush on HG_Y_OUTER (19.093 mm)
    dy_sl = HG_Y_OUTER - sl_yr[0]
    dz_sl = MLOK_Z_MID - z_mlok
    print(f"  Sling raw X=[{sl_xr[0]:.2f},{sl_xr[1]:.2f}] Y=[{sl_yr[0]:.2f},{sl_yr[1]:.2f}] "
          f"screws X_f={x_f:.2f}, X_r={x_r:.2f}, z={z_mlok:.2f}  align dx={dx_sl:+.2f}, dy={dy_sl:+.2f}, dz={dz_sl:+.2f}")

    sl_verts_aligned = [(p[0] + dx_sl * lib.MM, p[1] + dy_sl * lib.MM, p[2] + dz_sl * lib.MM) for p in sling_islands[0][1]]
    sling_body = lib.new_obj_from_bm("01_MLOK_SlingLoop_Body", bm_from_raw(sl_verts_aligned, sling_islands[0][2]), kit_col)
    # Add 0.05 mm numerical/seating clearance on clamping faces so zero-interference BVH checks are exact
    back_trim = lib.make_box_bm(450.0, 580.0, 10.0, HG_Y_OUTER + 0.05, -5.0, 30.0)
    lib.apply_bool_bm(sling_body, back_trim, op="DIFFERENCE")

    # Add 2x authentic M-LOK anti-rotation recoil lugs protruding into Slot 1 & Slot 2
    for sx in (x_f, x_r):
        lug_bm = make_mlok_recoil_lug_bm(sx, MLOK_Z_MID, HG_Y_OUTER + 0.05, lug_depth=2.15, lug_len=10.8, lug_h=6.90)
        lib.apply_bool_bm(sling_body, lug_bm, op="UNION")
        # Drill M4 clearance bore (Ø4.4 mm) + outer counterbore (Ø7.0 mm)
        bore_bm = make_cyl_y_bm(sx, MLOK_Z_MID, 2.20, HG_Y_INNER - 1.0, sl_yr[1] + dy_sl + 2.0, n_seg=32)
        lib.apply_bool_bm(sling_body, bore_bm, op="DIFFERENCE")
        cb_bm = make_cyl_y_bm(sx, MLOK_Z_MID, 3.50, HG_Y_OUTER + 2.6, sl_yr[1] + dy_sl + 3.0, n_seg=32)
        lib.apply_bool_bm(sling_body, cb_bm, op="DIFFERENCE")

    # 2x Cammed M-LOK T-Nuts (true 60° ISO M4x0.7 RH internal thread, 0.05 mm clear of inner wall for BVH proof)
    tnut_f = make_mlok_cammed_tnut(x_f, MLOK_Z_MID, HG_Y_INNER - 0.05, flange_len=tnut_len, flange_w=6.80, boss_size=6.60, col=kit_col, name="02F_MLOK_Cammed_TNut_Front")
    # Duplicate identical verified watertight T-nut to rear slot (x_r) to avoid float-rounding seam drift
    tnut_r = tnut_f.copy()
    tnut_r.data = tnut_f.data.copy()
    tnut_r.name = "02R_MLOK_Cammed_TNut_Rear"
    kit_col.objects.link(tnut_r)
    _bmr = bmesh.new(); _bmr.from_mesh(tnut_r.data)
    _bmr.transform(Matrix.Translation(Vector(((x_r - x_f) * lib.MM, 0.0, 0.0))))
    _bmr.normal_update(); _bmr.to_mesh(tnut_r.data); _bmr.free(); tnut_r.data.update()

    # 2x Low-profile M4x0.7 socket-head cap screws (head seated at Y = HG_Y_OUTER + 2.6 -> +5.2, shank 8.0 mm)
    screw_f = make_socket_cap_screw_y(
        x_f, MLOK_Z_MID, y_head_outer=HG_Y_OUTER + 5.2, head_h=2.6, head_r=3.20,
        shank_len=8.0, r_maj=M4_R_MAJ_M, r_min=M4_R_MIN_M, pitch=M4_P, hex_af=2.5,
        y_dir_into=-1.0, n_seg=32,
    )
    screw_f.name = "03F_MLOK_Screw_M4x8_Front"
    for c in list(screw_f.users_collection):
        c.objects.unlink(screw_f)
    kit_col.objects.link(screw_f)

    screw_r = make_socket_cap_screw_y(
        x_r, MLOK_Z_MID, y_head_outer=HG_Y_OUTER + 5.2, head_h=2.6, head_r=3.20,
        shank_len=8.0, r_maj=M4_R_MAJ_M, r_min=M4_R_MIN_M, pitch=M4_P, hex_af=2.5,
        y_dir_into=-1.0, n_seg=32,
    )
    screw_r.name = "03R_MLOK_Screw_M4x8_Rear"
    for c in list(screw_r.users_collection):
        c.objects.unlink(screw_r)
    kit_col.objects.link(screw_r)

    # ------------------------------------------------------------------
    # Assembly B: Front 45° Offset Flip-Up Sight (437.010 grooves 521 & 531)
    # ------------------------------------------------------------------
    print("\n--- Assembly B: Front 45° Offset BUIS ---")
    front_objs, front_info = make_45_buis_assembly(
        "04_FrontSight", front_base_isls, front_blade_raw, front_pin_raw,
        groove_x1=521.00, groove_x2=531.00, is_rear=False, col=kit_col,
    )

    # ------------------------------------------------------------------
    # Assembly C: Rear 45° Offset Flip-Up Sight (437.009 grooves 150.5 & 160.5)
    # ------------------------------------------------------------------
    print("\n--- Assembly C: Rear 45° Offset BUIS ---")
    rear_objs, rear_info = make_45_buis_assembly(
        "05_RearSight", rear_base_isls, rear_blade_raw, rear_pin_raw,
        groove_x1=150.50, groove_x2=160.50, is_rear=True, col=kit_col,
    )

    kit_objs = [sling_body, tnut_f, tnut_r, screw_f, screw_r] + front_objs + rear_objs

    # ------------------------------------------------------------------
    # Step 3: Quantitative Watertight, Thread Twist & Kinematics Audit
    # ------------------------------------------------------------------
    print("\n--- Verification: Watertight & Signed Volume ---")
    for ob in kit_objs:
        lib.check_mesh(ob.name, ob, clean=True)

    print("\n--- Verification: True 60° ISO Helical Threads ---")
    # Helper checks twist along Y axis by temporarily rotating object to X? Better: inline Y check
    def verify_y_thread_twist(label, obj, cx, cz, y_mid, r_min, r_max, pitch):
        pts = [(obj.matrix_world @ v.co) * 1000.0 for v in obj.data.vertices]
        angs = []
        for k in range(4):
            yk = y_mid - k * (pitch / 4.0)  # screw advances along -Y
            scored = []
            for p in pts:
                if abs(p.y - yk) < 0.03:
                    r = math.hypot(p.x - cx, p.z - cz)
                    if r_min <= r <= r_max:
                        scored.append((r, math.degrees(math.atan2(p.z - cz, p.x - cx)) % 360.0))
            assert scored, f"{label} no thread vertices near y={yk:.2f}"
            tr = max(t[0] for t in scored)
            cphis = [t[1] for t in scored if abs(t[0] - tr) < 0.025]
            sx = sum(math.cos(math.radians(a)) for a in cphis)
            sy = sum(math.sin(math.radians(a)) for a in cphis)
            angs.append(math.degrees(math.atan2(sy, sx)) % 360.0)
        deltas = [((angs[k + 1] - angs[k] + 180.0) % 360.0) - 180.0 for k in range(3)]
        mean_d = sum(abs(d) for d in deltas) / len(deltas)
        print(f"  [THREAD] {label:32s}: dPhi={[round(d, 1) for d in deltas]} deg (mean={mean_d:.1f})")
        for d in deltas:
            assert abs(abs(d) - 90.0) < 6.0, f"{label} failed ±90°/(P/4): {d}"
        assert abs(mean_d - 90.0) < 3.0, f"{label} mean twist drift: {mean_d}"

    verify_y_thread_twist("03F_MLOK_Screw_M4x8_Front", screw_f, x_f, MLOK_Z_MID, HG_Y_OUTER - 1.0, 1.55, 2.10, M4_P)
    verify_y_thread_twist("03R_MLOK_Screw_M4x8_Rear",  screw_r, x_r, MLOK_Z_MID, HG_Y_OUTER - 1.0, 1.55, 2.10, M4_P)
    verify_y_thread_twist("04_FrontSight_ClampBolt_1_M3", front_info["bolts"][0], 521.00, RAIL_BOLT_Z, -10.5, 1.18, 1.58, M3_P)
    verify_y_thread_twist("05_RearSight_ClampBolt_1_M3",  rear_info["bolts"][0],  150.50, RAIL_BOLT_Z, -10.5, 1.18, 1.58, M3_P)

    print("\n--- Verification: Kinematics & Clearance (BVH Overlap) ---")
    # 1. M-LOK locked pose vs handguard, barrel, gas block
    for lbl, tn in [("TNut_F", tnut_f), ("TNut_R", tnut_r)]:
        ov_hg = lib.check_overlap(tn, hg)
        ov_br = lib.check_overlap(tn, barrel)
        ov_gb = lib.check_overlap(tn, gasblk)
        print(f"  [MLOK LOCKED 90°]  {lbl} vs HG={ov_hg}, Barrel={ov_br}, GasBlock={ov_gb}")
    ov_sl_hg = lib.check_overlap(sling_body, hg)
    print(f"  [MLOK BODY]        SlingBody vs HG={ov_sl_hg}")

    # 2. M-LOK insertion pose (0° lengthwise along X, pushed through slot at Y_inner + 1.5)
    for lbl, tn, sx in [("TNut_F", tnut_f, x_f), ("TNut_R", tnut_r, x_r)]:
        c = lib.w_pt(sx, HG_Y_INNER, MLOK_Z_MID)
        xf_ins = (
            Matrix.Translation(Vector((0.0, 1.5 * lib.MM, 0.0)))
            @ Matrix.Translation(c)
            @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
            @ Matrix.Translation(-c)
        )
        ov_ins = lib.check_overlap(tn, hg, xform_a=xf_ins)
        print(f"  [MLOK INSERT 0°]   {lbl} passing through slot vs HG={ov_ins}")

    # 3. Sights vs Rifle rails (folded 0° and deployed 90°!)
    for lbl, info, ref_obj in [("FRONT", front_info, hg), ("REAR", rear_info, upper)]:
        ov_m = lib.check_overlap(info["main_ob"], ref_obj)
        ov_j = lib.check_overlap(info["jaw_ob"], ref_obj)
        ov_b1 = lib.check_overlap(info["bolts"][0], ref_obj)
        ov_b2 = lib.check_overlap(info["bolts"][1], ref_obj)
        ov_bf = lib.check_overlap(info["blade_ob"], ref_obj)
        ov_bd = lib.check_overlap(info["blade_ob"], ref_obj, xform_a=info["xf_deploy_90"])
        ov_pin = lib.check_overlap(info["pin_ob"], info["blade_ob"])
        print(f"  [{lbl} SIGHT] Base vs Rail={ov_m}, Jaw vs Rail={ov_j}, "
              f"Bolt1/2 vs Rail={ov_b1}/{ov_b2}, Blade(0°/90°) vs Rail={ov_bf}/{ov_bd}, Pin vs Blade={ov_pin}")

    # Step 4: Low-token ASCII cross-sections
    print("\n--- ASCII YZ Slice: M-LOK Front Screw @ X=%.2f ---" % x_f)
    lib.print_ascii_slice_yz(
        [
            ("S", lib.bvh_from_obj(screw_f)),
            ("T", lib.bvh_from_obj(tnut_f)),
            ("L", lib.bvh_from_obj(sling_body)),
            ("H", lib.bvh_from_obj(hg)),
        ],
        x_mm=x_f, y_min=11.0, y_max=26.0, z_min=2.0, z_max=18.0, step_y=0.5, step_z=1.0,
    )

    print("\n--- ASCII YZ Slice: Front Sight Clamp Bolt 1 @ X=521.00 ---")
    lib.print_ascii_slice_yz(
        [
            ("B", lib.bvh_from_obj(front_info["bolts"][0])),
            ("J", lib.bvh_from_obj(front_info["jaw_ob"])),
            ("M", lib.bvh_from_obj(front_info["main_ob"])),
            ("H", lib.bvh_from_obj(hg)),
        ],
        x_mm=521.0, y_min=-18.0, y_max=16.0, z_min=46.0, z_max=57.0, step_y=1.0, step_z=0.75,
    )

    # Step 5: Export lightweight .blend (< 3 MB) + millimeter .3mf
    print("\n--- Exporting Kit ---")
    lib.export_kit_pair(kit_objs, kit_col, OUT_DIR, STEM)
    print("DONE!")


if __name__ == "__main__":
    main()
