import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hk437_lib as lib

# ==============================================================================
# HK437 Folding Stock Catch — Eagle-Beak Deflector + Hidden SCAR Snap-Hook (v2)
#
# Authentic visual silhouette:
#   - ZERO protruding arm above the ejection port (Z >= 18 mm stays 100% clean!).
#   - ZERO intrusion into the ejection port opening (Z in [6, 18] stays 100% open!).
#   - Preserves 437.001's exact real-steel brass deflector & downward triangular
#     "eagle beak" silhouette (repaired from baseline nm=4 -> watertight nm=0).
#   - Tucks a slim, sloped SCAR-style compliant cantilever snap-hook directly
#     behind the eagle beak along 437.009's flat lower right wall (Y = -18.76 mm,
#     Z in [1.9, 4.7] mm — hidden in the crease below the Z = 6.0 ejection port).
#
# Alignment note (discovered & verified against Rifle1219.blend):
#   - Current Rifle1219.blend Stock.004 hinge pin tilts +7.16 deg in +X, pitching
#     Ring down to Z = [-26.7, -17.5] mm (18.2 mm BELOW 437.001's eagle beak!).
#   - At Stock.004 hinge tilt = +3.00 deg (+X forward tilt -> -10.9 deg folded
#     stock pitch), Ring lands dead level with 437.001's eagle beak:
#       * D-hole at Z = 0.0 mm: X = [253.0, 259.5], Y = [-28.5, -23.5] mm
#       * Ring Z_max slope: 3.11 mm (X=238) -> 1.43 mm (X=256) -> 1.20 mm (X=258)
#       * Downward C-hook jaw at X = [254.2, 257.6], Y = [-25.65, -23.70],
#         tip Z = 0.05 mm -> 1.38 mm positive engagement inside Ring D-hole!
#
# Deliverables (exports/stock_catch_beak_v2/):
#   1. 01_Deflector_WithHiddenSnapHook  (monolithic 437.001 fixed + hidden hook)
#   2. 02_HiddenSnapHook_DropIn_Only    (standalone glue-on hook for existing 437.001)
# ==============================================================================

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_DIR, "exports", "stock_catch_beak_v2")
os.makedirs(OUT_DIR, exist_ok=True)

# Verified Stock.004 hinge alignment (tilt = +3.00 deg forward in +X)
HINGE_TILT_DEG = 3.00
HINGE_ORIGIN_MM = Vector((95.88, -20.12, 7.46))

# Wall coordinate (verified dead-flat across X=[234, 258], Z=[-2.0, 3.5] mm)
Y_WALL = -18.76

# Hidden cantilevered C-hook parameters (mm, 1:1 Rifle1219.blend world frame)
X_ROOT_0 = 233.50   # Root tucked inside 437.001 rear/beak body
X_ROOT_1 = 239.00   # Anchor front face (5.50 mm solid root; L_flex = 18.60 mm)
X_ARM_1  = 257.60   # Front tip of cantilever arm (aligned with jaw front)

X_JAW_0  = 254.20   # C-hook jaw rear face (centered in Ring D-hole [253.0, 259.5])
X_JAW_1  = 257.60   # C-hook jaw front face (3.40 mm wide)

# Sloped cantilever arm tracking Ring Z_max (+0.65 mm clearance all the way!)
# At X=239.0 -> Z_bot=3.20, Z_top=4.70 (1.30 mm below Z=6.0 ejection port!)
# At X=257.6 -> Z_bot=2.10, Z_top=3.60 (0.67 mm above Ring Z_max=1.43 at X=256!)
Z_ARM_BOT_0 = 3.20
Z_ARM_BOT_1 = 2.10
ARM_THICK   = 1.50
Z_JAW_TIP   = 0.05  # 1.38 mm positive catch inside Ring bar [Z=-2.08..1.43]

Y_ARM_IN    = -19.50  # >= 0.74 mm clear of 437.009 wall (-18.76 mm)
Y_ARM_OUT   = -25.65  # >= 0.85 mm clear of Ring outer bar / >= 2.0 mm clear of StockFB
Y_JAW_IN    = -23.70  # Clears Ring inner bar (Y <= -22.8 mm) at 180 deg

# Drop-in root anchor (for standalone 02_HiddenSnapHook_DropIn_Only)
Y_ROOT_OUT  = -22.80
Z_ROOT_BOT  = 1.80
Z_ROOT_TOP  = 4.70


def z_arm_bot(x):
    t = (x - X_ROOT_1) / (X_ARM_1 - X_ROOT_1)
    t = max(0.0, min(1.0, t))
    return Z_ARM_BOT_0 + t * (Z_ARM_BOT_1 - Z_ARM_BOT_0)


def stock_fold_xf_tilted(deg, tilt_deg=HINGE_TILT_DEG):
    origin = HINGE_ORIGIN_MM * lib.MM
    rad = math.radians(tilt_deg)
    axis = Vector((math.sin(rad), 0.0, math.cos(rad))).normalized()
    return (
        Matrix.Translation(origin)
        @ Matrix.Rotation(math.radians(deg), 4, axis)
        @ Matrix.Translation(-origin)
    )


def add_prism_xz(bm, xz_pts, y0, y1):
    """Extrude a convex/simple XZ polygon from y0 to y1 (mm)."""
    v0 = [bm.verts.new(lib.w_pt(x, y0, z)) for (x, z) in xz_pts]
    v1 = [bm.verts.new(lib.w_pt(x, y1, z)) for (x, z) in xz_pts]
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    n = len(xz_pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))


def add_prism_yz(bm, yz_pts, x0, x1):
    """Extrude a simple YZ polygon from x0 to x1 (mm)."""
    v0 = [bm.verts.new(lib.w_pt(x0, y, z)) for (y, z) in yz_pts]
    v1 = [bm.verts.new(lib.w_pt(x1, y, z)) for (y, z) in yz_pts]
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)
    n = len(yz_pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))


def make_obj_from_bm(name, bm, col):
    lib.finalize_bm(bm, do_rd=True)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    lib.clean_concave_ngons(obj, do_rd=True)
    return obj


def build_hidden_hook_obj(name, col, for_union=False):
    """Build the hidden sloped cantilever arm + anchor root + SCAR C-hook jaw."""
    # 1. Anchor pad (slightly embedded into 437.001 when unioned, flush to wall when drop-in)
    bm_pad = bmesh.new()
    y_in = Y_WALL - (0.04 if not for_union else 0.02)
    y_out = -22.20 if for_union else Y_ROOT_OUT
    pad_xz = [
        (X_ROOT_0, Z_ROOT_BOT),
        (X_ROOT_1, Z_ARM_BOT_0 - 0.15),
        (X_ROOT_1, Z_ARM_BOT_0 + ARM_THICK),
        (X_ROOT_0, Z_ROOT_TOP),
    ]
    add_prism_xz(bm_pad, pad_xz, y_in, y_out)
    pad_obj = make_obj_from_bm(f"_tmp_{name}_pad", bm_pad, col)

    # 2. Sloped compliant cantilever leaf arm (smooth chamfered front tip)
    bm_arm = bmesh.new()
    zb0 = Z_ARM_BOT_0
    zb1 = Z_ARM_BOT_1
    zt0 = zb0 + ARM_THICK
    zt1 = zb1 + ARM_THICK
    arm_xz = [
        (X_ROOT_1 - 0.80, zb0 + 0.05),
        (X_ARM_1 - 0.35, zb1),
        (X_ARM_1, zb1 + 0.30),
        (X_ARM_1, zt1 - 0.25),
        (X_ARM_1 - 0.35, zt1),
        (X_ROOT_1 - 0.80, zt0),
    ]
    add_prism_xz(bm_arm, arm_xz, Y_ARM_IN, Y_ARM_OUT)
    arm_obj = make_obj_from_bm(f"_tmp_{name}_arm", bm_arm, col)

    # 3. Root fillet bridge connecting pad outer face -> arm inner edge seamlessly
    bm_fil = bmesh.new()
    fil_xz = [
        (X_ROOT_0 + 1.00, Z_ARM_BOT_0),
        (X_ROOT_1 + 1.20, z_arm_bot(X_ROOT_1 + 1.20)),
        (X_ROOT_1 + 1.20, z_arm_bot(X_ROOT_1 + 1.20) + ARM_THICK),
        (X_ROOT_0 + 1.00, Z_ARM_BOT_0 + ARM_THICK),
    ]
    add_prism_xz(bm_fil, fil_xz, Y_ARM_IN - 0.20, Y_ARM_OUT + 0.10)
    fil_obj = make_obj_from_bm(f"_tmp_{name}_fil", bm_fil, col)

    # 4. Downward SCAR-style C-hook jaw (yz profile extruded X_JAW_0..X_JAW_1)
    #    - -Y closing ramp (~36 deg) -> smooth effortless fold-to-close CLICK
    #    - +Y retention face (~58 deg) -> positive hold against swing-open
    bm_jaw = bmesh.new()
    z_top_jaw = z_arm_bot(0.5 * (X_JAW_0 + X_JAW_1)) + 0.45
    z_mid_tip = Z_JAW_TIP + 0.25
    jaw_yz = [
        (Y_JAW_IN, z_top_jaw),                 # inner top root
        (Y_JAW_IN, Z_JAW_TIP + 0.75),          # inner shoulder
        (Y_JAW_IN - 0.55, Z_JAW_TIP),          # retention nose inner edge (~58 deg)
        (Y_JAW_IN - 0.85, Z_JAW_TIP),          # flat bottom wear pad (0.30 mm)
        (Y_ARM_OUT, z_mid_tip + 0.80),         # -Y closing ramp (~36 deg)
        (Y_ARM_OUT, z_top_jaw),                # outer top root
    ]
    add_prism_yz(bm_jaw, jaw_yz, X_JAW_0, X_JAW_1)
    jaw_obj = make_obj_from_bm(f"_tmp_{name}_jaw", bm_jaw, col)

    # Union sub-parts cleanly into one watertight solid
    res = pad_obj
    for part in (fil_obj, arm_obj, jaw_obj):
        lib.apply_bool_obj(res, part, op="UNION", solver="MANIFOLD")
        bpy.data.objects.remove(part, do_unlink=True)
    res.name = name
    res.data.name = name
    lib.clean_concave_ngons(res, do_rd=True)
    return res


def build_repaired_deflector_copy(src_obj, name, col):
    """Clone 437.001, bake world transform, and seal its 4 baseline nm edges -> nm=0."""
    obj = src_obj.copy()
    obj.data = src_obj.data.copy()
    obj.name = name
    obj.data.name = name
    col.objects.link(obj)
    lib.bake_world_transform(obj)

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    # Delete the single stray sliver face (area < 0.1 mm2 attached to a 3-face edge)
    # and the single loose wire edge (0 link faces) — do NOT merge_by_distance at 1e-5
    # because 437.001's front tab meets the main body along a crisp coplanar seam.
    stray_faces = set()
    for e in bm.edges:
        if len(e.link_faces) == 3:
            for f in e.link_faces:
                if f.calc_area() < 1e-7 and sum(1 for fe in f.edges if len(fe.link_faces) == 1) == 2:
                    stray_faces.add(f)
    if stray_faces:
        bmesh.ops.delete(bm, geom=list(stray_faces), context="FACES")
    loose_edges = [e for e in bm.edges if len(e.link_faces) == 0]
    if loose_edges:
        bmesh.ops.delete(bm, geom=loose_edges, context="EDGES")
    loose_verts = [v for v in bm.verts if len(v.link_edges) == 0]
    if loose_verts:
        bmesh.ops.delete(bm, geom=loose_verts, context="VERTS")

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    lib.clean_concave_ngons(obj, do_rd=False)
    return obj


def estimate_bending_stress_mpa():
    L = X_ARM_1 - X_ROOT_1  # 18.60 mm
    h = ARM_THICK           # 1.50 mm
    delta = 1.45            # deflection to clear Ring top face during fold
    petg = 3.0 * 2100.0 * h * delta / (2.0 * L * L)
    pla = 3.0 * 2400.0 * h * delta / (2.0 * L * L)
    return L, h, delta, petg, pla


def main():
    lib.open_baseline()

    src_def = bpy.data.objects["437.001"]
    upper = bpy.data.objects["437.009"]
    lower = bpy.data.objects["437.028"]
    action = bpy.data.objects["437.002"]
    ring = bpy.data.objects["Ring"]
    stock_up = bpy.data.objects["StockUp"]
    stock_fb = bpy.data.objects["StockFB"]

    kit_col = bpy.data.collections.new("HK437_StockCatch_Beak_v2")
    bpy.context.scene.collection.children.link(kit_col)

    # Build 02 (standalone drop-in hook)
    hook_drop = build_hidden_hook_obj("02_HiddenSnapHook_DropIn_Only", kit_col, for_union=False)

    # Build 01 (monolithic watertight 437.001 + hidden snap-hook)
    defl_mono = build_repaired_deflector_copy(src_def, "01_Deflector_WithHiddenSnapHook", kit_col)
    hook_tmp = build_hidden_hook_obj("_tmp_hook_for_union", kit_col, for_union=True)
    lib.apply_bool_obj(defl_mono, hook_tmp, op="UNION", solver="MANIFOLD", do_rd=False)
    bpy.data.objects.remove(hook_tmp, do_unlink=True)
    lib.clean_concave_ngons(defl_mono, do_rd=False)

    # Stress check
    L, h, delta, s_petg, s_pla = estimate_bending_stress_mpa()
    print(f"\n=== CANTILEVER STRESS CHECK ===")
    print(f"  L={L:.2f} mm, h={h:.2f} mm, delta={delta:.2f} mm -> PETG={s_petg:.1f} MPa, PLA+={s_pla:.1f} MPa")

    # Mesh verification
    print("\n=== MESH INTEGRITY ===")
    lib.check_mesh(defl_mono.name, defl_mono, clean=False)
    lib.check_mesh(hook_drop.name, hook_drop, clean=True)

    # Static BVH clearances at 180 deg folded (tilt = +3.00 deg)
    xf180 = stock_fold_xf_tilted(180.0)
    print(f"\n=== CLEARANCES @ TILT={HINGE_TILT_DEG:.2f} deg, FOLD=180 deg ===")
    for o in (defl_mono, hook_drop):
        print(
            f"  {o.name:34s} | vs upper={lib.check_overlap(o, upper):3d}"
            f" | vs lower={lib.check_overlap(o, lower):3d}"
            f" | vs action={lib.check_overlap(o, action):3d}"
            f" | vs Ring@180={lib.check_overlap(o, ring, None, xf180):3d}"
            f" | vs StockUp@180={lib.check_overlap(o, stock_up, None, xf180):3d}"
            f" | vs StockFB@180={lib.check_overlap(o, stock_fb, None, xf180):3d}"
        )

    # Fold sweep kinematics (160..182 deg)
    print(f"\n=== FOLD SWEEP (02 vs Ring, tilt={HINGE_TILT_DEG:.2f} deg) ===")
    for deg in (160, 165, 168, 170, 172, 174, 176, 178, 179, 180, 181, 182):
        xf = stock_fold_xf_tilted(float(deg))
        print(
            f"  deg={deg:3d}: 01<->Ring={lib.check_overlap(defl_mono, ring, None, xf):3d}"
            f"  02<->Ring={lib.check_overlap(hook_drop, ring, None, xf):3d}"
            f"  01<->StockFB={lib.check_overlap(defl_mono, stock_fb, None, xf):3d}"
        )

    # ASCII YZ cross-section right through the jaw & Ring D-hole (X = 256.0 mm)
    print("\n=== YZ SECTION @ X=256.0 mm (A=01_Deflector+Hook, B=437.009, C=Ring@180, D=StockFB@180) ===")
    lib.print_ascii_slice_yz(
        [
            ("A", lib.bvh_from_obj(defl_mono)),
            ("B", lib.bvh_from_obj(upper)),
            ("C", lib.bvh_from_obj(ring, xf180)),
            ("D", lib.bvh_from_obj(stock_fb, xf180)),
        ],
        256.0, -30.0, -17.0, -2.5, 5.5,
    )

    # Check positive catch depth along Z at (X=256, Y=-24.6) vs Ring apex bar (X=256, Y=-21.5)
    ring_apex = [
        (xf180 @ ring.matrix_world @ v.co) * 1000.0
        for v in ring.data.vertices
        if 254.0 <= (xf180 @ ring.matrix_world @ v.co).x * 1000.0 <= 258.0
        and -23.0 <= (xf180 @ ring.matrix_world @ v.co).y * 1000.0 <= -19.5
    ]
    z_ring_max = max(p.z for p in ring_apex)
    z_ring_min = min(p.z for p in ring_apex)
    print(f"\n=== POSITIVE RETENTION CHECK (X=256 mm) ===")
    print(f"  Ring inner bar Z = [{z_ring_min:.2f}, {z_ring_max:.2f}] mm")
    print(f"  Jaw tip Z        = {Z_JAW_TIP:.2f} mm -> catch depth = {z_ring_max - Z_JAW_TIP:.2f} mm")

    # Export single lightweight .blend + single multi-object .3mf (mm)
    lib.export_kit_pair(
        [defl_mono, hook_drop],
        kit_col,
        OUT_DIR,
        "HK437_StockCatch_EagleBeak_v2_Kit",
    )


if __name__ == "__main__":
    main()
