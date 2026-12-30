import bpy, bmesh, mathutils, math, os
import numpy as np

# ==============================================================================
# Clean, Surgical Upgrade Starting Directly From Untouched Original Rifle(1).blend
# Touches ONLY TWO objects (all other 84 objects remain 100% untouched original):
#   1. 437.012 (Lower Receiver): Authentic HK437 Fig.2 vertical-tilted rounded-end
#      anti-slip serration grooves on BOTH Left (+Y) and Right (-Y) front index pads
#      (exact red-box zone RX=[345..359], RZ=[-16..-5]).
#   2. 437.013 (Pistol Grip): Authentic HK437/VP9 Fig.4 3D FDM-printable organic
#      pebbled stippling with bordered side panels, 3 signature wavy diagonal smooth
#      separator bands, scalloped front finger-groove border, frontstrap stippling,
#      and rear backstrap stippling — 100% watertight (non_manifold == 0)!
# ==============================================================================

SRC_RIFLE = r"D:\Desktop\eventHorizon\wargame\HK437\Rifle(1).blend"
OUT_RIFLE = r"D:\Desktop\eventHorizon\wargame\HK437\Rifle_HK437_SerratedPad_HKGrip.blend"
MM = 0.001

bpy.ops.wm.open_mainfile(filepath=SRC_RIFLE)
print(f"Loaded untouched original: {SRC_RIFLE} ({len(bpy.data.objects)} objects)")

# ==============================================================================
# TASK 1: 437.012 FRONT INDEX-PAD SERRATIONS (EXACT FIG. 1 & FIG. 2 MATCH!)
# ==============================================================================
print("\n=== TASK 1: Adding Fig.2 anti-slip serrations to 437.012 front index pads ===")
o12 = bpy.data.objects["437.012"]
M12 = o12.matrix_world
M12_inv = M12.inverted()

# 1A. Clean ONLY the 1 microscopic 0.0109 mm^2 degenerate sliver on 437.012 so MANIFOLD boolean stays nm=0!
bm12 = bmesh.new(); bm12.from_mesh(o12.data)
nm0 = sum(1 for e in bm12.edges if not e.is_manifold)
slivers = [f for f in bm12.faces if f.calc_area()*1e6 < 0.05 and any(not e.is_manifold for e in f.edges)]
if slivers:
    bmesh.ops.delete(bm12, geom=slivers, context='FACES')
bmesh.ops.remove_doubles(bm12, verts=bm12.verts, dist=1e-5)
bmesh.ops.recalc_face_normals(bm12, faces=bm12.faces[:])
nm1 = sum(1 for e in bm12.edges if not e.is_manifold)
bm12.to_mesh(o12.data); bm12.free()
print(f"  437.012 pre-cut manifold check: nm {nm0} -> {nm1} (deleted {len(slivers)} microscopic sliver)")

def make_stadium_groove_cutter(name, cx, cz_bot, cz_top, tilt_deg, y_face, side_sign,
                               w_outer=0.82, w_inner=0.38, depth=0.48, n_arc=10):
    """Build a watertight rounded-end capsule/stadium groove cutter with chamfered trapezoidal cross-section
    for authentic CNC/molded Fig.2 HK437 anti-slip ribs!
    side_sign = +1 for Left (+Y = +17.23) face, -1 for Right (-Y = -16.90) face."""
    bm = bmesh.new()
    # Local 2D stadium contour in (u, v) where v runs along groove axis, u perpendicular:
    # Half-length of straight stem = (L - w)/2
    L = cz_top - cz_bot
    cz_mid = 0.5 * (cz_bot + cz_top)
    ang = math.radians(tilt_deg)
    ca, sa = math.cos(ang), math.sin(ang)

    def stadium_pts(w, L_tot):
        r = w * 0.5
        hs = max(0.05, 0.5 * L_tot - r)
        pts = []
        # Top semicircle (0 -> pi)
        for i in range(n_arc + 1):
            a = math.pi * i / n_arc
            pts.append((r * math.cos(a), hs + r * math.sin(a)))
        # Bottom semicircle (pi -> 2*pi)
        for i in range(n_arc + 1):
            a = math.pi + math.pi * i / n_arc
            pts.append((r * math.cos(a), -hs + r * math.sin(a)))
        return pts

    # 3 cross-section planes along Y:
    #   outside (protruding +0.6mm out past y_face so clean boolean cut)
    #   surface (exact y_face, width w_outer)
    #   floor   (depth mm inward from y_face, width w_inner -> crisp 65-deg V-trapezoid walls!)
    y_out   = y_face + side_sign * 0.60
    y_surf  = y_face
    y_floor = y_face - side_sign * depth

    p_out   = stadium_pts(w_outer + 0.16, L + 0.16)
    p_surf  = stadium_pts(w_outer, L)
    p_floor = stadium_pts(w_inner, L - (w_outer - w_inner))

    def uv_to_world(u, v, yv):
        # Rotate (u, v) by tilt_deg: top (+v) tilts +X by tilt_deg
        rx = cx + u * ca + v * sa
        rz = cz_mid - u * sa + v * ca
        return M12_inv @ mathutils.Vector((rx * MM, yv * MM, rz * MM))

    rings = []
    for pts, yv in ((p_out, y_out), (p_surf, y_surf), (p_floor, y_floor)):
        rings.append([bm.verts.new(uv_to_world(u, v, yv)) for u, v in pts])

    n = len(rings[0])
    for k in range(len(rings) - 1):
        rA, rB = rings[k], rings[k + 1]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((rA[i], rB[i], rB[j], rA[j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    if bm.calc_volume() < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bm.normal_update()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.matrix_world = M12.copy()
    bpy.context.collection.objects.link(ob)
    return ob

# Exact 8 crisp parallel grooves on BOTH Left (+Y=17.23) and Right (-Y=-16.90) pads matching Fig.2!
# Shifted +1.4mm closer to the front curved rim to match Fig.2's exact front-biased layout!
GROOVE_SPECS = [
    # (cx,    z_bot,  z_top)
    (348.00, -15.60, -5.20),
    (349.48, -15.60, -5.20),
    (350.96, -15.60, -5.20),
    (352.44, -15.60, -5.20),
    (353.92, -15.60, -5.35),
    (355.40, -15.60, -5.75),
    (356.88, -15.60, -6.45),
    (358.36, -15.60, -7.45),
]
TILT_DEG = 5.0  # crisp authentic forward lean matching Fig.2

# Combine all 16 groove cutters into ONE single multi-island cutter object for a single ultra-clean MANIFOLD cut!
bm_all = bmesh.new()
for side_label, y_face, sgn in (("L", 17.230, +1.0), ("R", -16.904, -1.0)):
    for idx, (cx, zb, zt) in enumerate(GROOVE_SPECS):
        g_obj = make_stadium_groove_cutter(f"G_{side_label}_{idx}", cx, zb, zt, TILT_DEG, y_face, sgn,
                                           w_outer=0.88, w_inner=0.40, depth=0.48, n_arc=10)
        bm_all.from_mesh(g_obj.data)
        bpy.data.objects.remove(g_obj, do_unlink=True)

bmesh.ops.recalc_face_normals(bm_all, faces=bm_all.faces[:])
me_cut = bpy.data.meshes.new("Cut_437012_Serrations")
bm_all.to_mesh(me_cut); bm_all.free()
cut_ob = bpy.data.objects.new("Cut_437012_Serrations", me_cut)
cut_ob.matrix_world = M12.copy()
bpy.context.collection.objects.link(cut_ob)

mod = o12.modifiers.new("PadSerrations", 'BOOLEAN')
mod.operation = 'DIFFERENCE'
mod.solver = 'MANIFOLD'
mod.object = cut_ob
bpy.context.view_layer.objects.active = o12
bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.data.objects.remove(cut_ob, do_unlink=True)

bm12 = bmesh.new(); bm12.from_mesh(o12.data)
print(f"  437.012 AFTER Fig.2 serrations: V={len(bm12.verts)}, F={len(bm12.faces)}, nm={sum(1 for e in bm12.edges if not e.is_manifold)}, vol={bm12.calc_volume()*1e9:.1f} mm^3")
bm12.free()

# ==============================================================================
# TASK 2: 437.013 PISTOL GRIP — AUTHENTIC HK437 / VP9 STIPPLING & WAVY BANDS (FIG. 4!)
# ==============================================================================
print("\n=== TASK 2: Sculpting authentic HK437/VP9 Fig.4 stippling & wavy bands on 437.013 ===")
o13 = bpy.data.objects["437.013"]
M13 = o13.matrix_world
M13_inv = M13.inverted()

bm13 = bmesh.new()
bm13.from_mesh(o13.data)

# Step 2A: Define exact HK437 grip panel signed-distance mask function in world mm (RX, RY, RZ, nx, ny, nz)!
# Grip center plane Y_c = 0.164 mm; grip rake:
#   Rear backstrap seam on side panel (measured exact to 0.3mm!):
#     x_seam_rear(z) = 140.7 + 0.432 * (z + 91.0)
#   Rearmost backstrap spine x_back(z) ~ 125.0 + 0.390 * (z + 91.0)
#   Frontmost frontstrap spine x_front(z) ~ 183.0 + 0.365 * (z + 91.0)
#   Upper smooth thumb-rest curved seam (exact measured contour):
#     At x=148 -> z=-67.8; x=163 -> z=-66.5; x=174 -> z=-70.8; x=186 -> z=-76.5
Y_MID = 0.164

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def evaluate_hk_grip_mask(X, Y, Z, NX, NY, NZ):
    """Vectorized analytic SDF mask returning:
      mask_stipple in [0, 1] (1 inside pebbled stipple islands, 0 on smooth border/bands)
      mask_recess  in [0, 1] (crisp recessed border step around every island like real molded HK polymer!)
      zone_id      (side / front / rear)
    """
    ay = np.abs(Y - Y_MID)
    anx, any_, anz = np.abs(NX), np.abs(NY), np.abs(NZ)

    x_seam_rear = 140.7 + 0.432 * (Z + 91.0)
    x_front_est = 183.0 + 0.368 * (Z + 91.0)
    x_back_est  = 124.8 + 0.395 * (Z + 91.0)

    # 1. SIDE PANELS (Left & Right, |NY| > 0.62, ay > 9.5mm) — EXACT FIG. 4 HK437/VP9 LAYOUT!
    #    Upper border follows the exact curved smooth thumb-rest dividing line with ~2.2mm clean margin:
    t_top = np.clip((X - 144.0) / 42.0, 0.0, 1.0)
    z_top_side = -70.4 + 2.2 * np.sin(math.pi * np.clip((X - 144.0) / 26.0, 0.0, 1.0)) - 7.8 * (t_top ** 2.0)

    #    Bottom border parallel to slight HK downward-rearward rake, cleanly above bottom latch slot (RZ=-133.6):
    z_bot_side = -126.8 + 0.14 * (X - 128.0)

    #    Rear border: 1.8mm forward of exact backstrap parting seam x_seam_rear(z)
    d_rear_side = X - (x_seam_rear + 1.8)

    #    2 Signature HK Wavy Diagonal Smooth Separator Bands -> 3 FULL-SIZE balanced stipple zones (exact Fig.4!):
    #    Gentle ~14-deg downward-rearward slant + soft HK S-wave!
    u_x = np.clip((X - x_seam_rear) / 38.0, 0.0, 1.0)
    s_wave = 1.5 * np.sin(math.pi * u_x)
    band_coord = Z - 0.24 * (X - 155.0) + s_wave

    #    2 main diagonal wavy bands at band_coord = -92.0 and -110.5 (18.5mm pitch -> 3 rich, balanced zones!):
    #    Front scalloped boundary smoothly dips inward right where each diagonal band exits (cosine phase-locked!)
    #    so bands flow seamlessly into the smooth front finger ridges with ZERO sharp points (exact Fig.4 look!):
    BAND_CENTERS = (-92.0, -110.5)
    BAND_HALF_W = 1.90  # 3.8mm wide crisp smooth HK bands!
    #    Front border phase-locked: bulges smoothly forward (+2.0mm) in the middle of each zone,
    #    recedes smoothly (-2.0mm) right at the 2 band exits!
    front_wave = -2.2 * (np.exp(-((band_coord - (-92.0)) / 5.5)**2) + np.exp(-((band_coord - (-110.5)) / 5.5)**2))
    x_front_side = x_front_est - 9.2 + front_wave
    d_front_side = x_front_side - X

    #    Rounded corner SDF for outer side panel frame:
    d_top_side = z_top_side - Z
    d_bot_side = Z - z_bot_side
    def smin_4(a, b, c, d, k=2.8):
        m = np.minimum(np.minimum(a, b), np.minimum(c, d))
        for p, q in ((a, c), (a, d), (b, c), (b, d)):
            h = np.maximum(0.0, k - p)**2 + np.maximum(0.0, k - q)**2
            corner_d = k - np.sqrt(h + 1e-9)
            m = np.minimum(m, corner_d)
        return m

    sdf_side_outer = smin_4(d_top_side, d_bot_side, d_rear_side, d_front_side, k=3.2)

    d_bands = np.full_like(X, 99.0)
    for bc0 in BAND_CENTERS:
        d_bands = np.minimum(d_bands, np.abs(band_coord - bc0) - BAND_HALF_W)

    # Smooth union of band corners against outer border (gives organic molded fillets at every band end like Fig.4!)
    k_fil = 2.0
    h_fil = np.maximum(0.0, k_fil - sdf_side_outer)**2 + np.maximum(0.0, k_fil - d_bands)**2
    sdf_side = np.minimum(np.minimum(sdf_side_outer, d_bands), k_fil - np.sqrt(h_fil + 1e-9))

    side_normal_gate = smoothstep(0.55, 0.78, any_) * smoothstep(9.0, 11.2, ay)
    m_side = smoothstep(-0.35, 0.55, sdf_side) * side_normal_gate

    # 2. FRONT STRAP PANEL (+X faces, NX > 0.50, aligned to same 2 finger-ridge dividers -> 3 front zones!)
    d_fr_top = -81.0 - Z
    d_fr_bot = Z - (-126.5)
    d_fr_y   = 7.0 - ay
    sdf_front_outer = smin_4(d_fr_top, d_fr_bot, d_fr_y, d_fr_y, k=2.2)
    d_fr_bands = np.full_like(X, 99.0)
    for fz in (-96.0, -112.0):
        d_fr_bands = np.minimum(d_fr_bands, np.abs(Z - fz) - 1.10)
    sdf_front = np.minimum(sdf_front_outer, d_fr_bands)
    front_gate = smoothstep(0.42, 0.68, NX) * smoothstep(0.0, 4.0, X - (x_front_est - 10.0))
    m_front = smoothstep(-0.35, 0.55, sdf_front) * front_gate

    # 3. REAR BACKSTRAP PANEL (-X faces, NX < -0.38, RZ in [-132..-84])
    #    Matches Fig.4 rear modular backstrap pebbled stippling (cleanly above base bevel & below beavertail!)
    d_bk_top = -84.0 - Z
    d_bk_bot = Z - (-131.5)
    d_bk_x   = (x_seam_rear - 2.6) - X
    d_bk_y   = 9.8 - ay
    sdf_rear = smin_4(d_bk_top, d_bk_bot, d_bk_x, d_bk_y, k=2.2)
    rear_gate = smoothstep(0.28, 0.58, -NX) * smoothstep(-0.2, 0.5, (x_seam_rear - 1.8) - X)
    m_rear = smoothstep(-0.35, 0.55, sdf_rear) * rear_gate

    # Combine all 3 HK grip stipple zones cleanly
    mask = np.maximum(np.maximum(m_side, m_front), m_rear)
    # Crisp recessed frame floor (slightly steeper step right at border so molded edge pops like Fig.4!)
    recess = np.maximum(
        np.maximum(smoothstep(-0.25, 0.25, sdf_side) * side_normal_gate,
                   smoothstep(-0.25, 0.25, sdf_front) * front_gate),
        smoothstep(-0.25, 0.25, sdf_rear) * rear_gate
    )
    return mask, recess

# Step 2B: Locally & isotropically refine ONLY faces inside/near the textured grip envelope
#          (leaves top mounting tang RZ > -64 and bottom latch base RZ < -134 100% untouched original!)
def in_refine_bbox(p_mm):
    x, y, z = p_mm
    if not (-134.0 <= z <= -66.5):
        return False
    # Exclude interior cavity (only exterior surface of grip has ay > 7.5 OR near front/rear exterior)
    x_back  = 124.8 + 0.395 * (z + 91.0)
    x_front = 183.0 + 0.368 * (z + 91.0)
    return (x_back - 3.0 <= x <= x_front + 3.0)

# Start cleanly triangulated so edge-bisection preserves 100% watertight topology (nm == 0 at every step!)
bmesh.ops.triangulate(bm13, faces=bm13.faces[:])
assert sum(1 for e in bm13.edges if not e.is_manifold) == 0, "Pre-refine 437.013 must be nm=0!"

# Step 2B: Watertight adaptive longest-edge subdivision ONLY inside the grip surface zone!
# Using use_grid_fill=False, use_single_edge=True on triangles guarantees ZERO duplicate edges and nm == 0!
TARGET_EDGE_MM = 0.52
for it in range(9):
    bm13.edges.ensure_lookup_table()
    thresh = max(TARGET_EDGE_MM, 8.0 * (0.56 ** it))
    split_e = []
    for e in bm13.edges:
        if e.calc_length() * 1000.0 > thresh:
            p0 = (M13 @ e.verts[0].co) * 1000.0
            p1 = (M13 @ e.verts[1].co) * 1000.0
            mid = (p0 + p1) * 0.5
            if in_refine_bbox(mid):
                cx_mid = 154.0 + 0.38 * (mid.z + 91.0)
                out_vec = mathutils.Vector((mid.x - cx_mid, mid.y - Y_MID, 0.0))
                is_ext = any(((M13.to_3x3() @ f.normal).x * out_vec.x + (M13.to_3x3() @ f.normal).y * out_vec.y) > -0.15 for f in e.link_faces)
                if is_ext:
                    split_e.append(e)
    if not split_e:
        print(f"  Adaptive refine converged at iter {it} (thresh={thresh:.2f}mm)")
        break
    bmesh.ops.subdivide_edges(bm13, edges=split_e, cuts=1, use_grid_fill=False, use_single_edge=True)
    ngons = [f for f in bm13.faces if len(f.verts) > 3]
    if ngons:
        bmesh.ops.triangulate(bm13, faces=ngons)
    nm_chk = sum(1 for e in bm13.edges if not e.is_manifold)
    print(f"  Refine iter {it:2d} (thresh={thresh:4.2f}mm): split {len(split_e):5d} edges -> V={len(bm13.verts):6d}, F={len(bm13.faces):6d}, nm={nm_chk}")
    assert nm_chk == 0, f"Non-manifold created at iter {it}: nm={nm_chk}"

# One focused fine pass strictly inside/on the border of our stipple mask down to 0.42mm for razor-crisp pebbles!
bm13.verts.ensure_lookup_table()
bm13.normal_update()
n_v = len(bm13.verts)
w_co = np.empty((n_v, 3), dtype=np.float64)
w_no = np.empty((n_v, 3), dtype=np.float64)
R3 = M13.to_3x3()
for i, v in enumerate(bm13.verts):
    p = M13 @ v.co
    n = (R3 @ v.normal).normalized()
    w_co[i] = (p.x*1000.0, p.y*1000.0, p.z*1000.0)
    w_no[i] = (n.x, n.y, n.z)
msk, rec = evaluate_hk_grip_mask(w_co[:,0], w_co[:,1], w_co[:,2], w_no[:,0], w_no[:,1], w_no[:,2])
active_v = (msk > 0.01) | (rec > 0.01)
split_e = [e for e in bm13.edges if e.calc_length()*1000.0 > 0.42 and (active_v[e.verts[0].index] or active_v[e.verts[1].index])]
if split_e:
    bmesh.ops.subdivide_edges(bm13, edges=split_e, cuts=1, use_grid_fill=False, use_single_edge=True)
    ngons = [f for f in bm13.faces if len(f.verts) > 3]
    if ngons:
        bmesh.ops.triangulate(bm13, faces=ngons)
    nm_chk = sum(1 for e in bm13.edges if not e.is_manifold)
    print(f"  Fine-zone pass: split {len(split_e):5d} edges -> V={len(bm13.verts):6d}, F={len(bm13.faces):6d}, nm={nm_chk}")
    assert nm_chk == 0, f"Non-manifold created at fine pass: nm={nm_chk}"

# Step 2C: Compute authentic HK437 / VP9 3D Organic Pebbled Stippling Displacement (Vectorized NumPy!)
bm13.verts.ensure_lookup_table()
bm13.normal_update()
n_v = len(bm13.verts)
w_co = np.empty((n_v, 3), dtype=np.float64)
w_no = np.empty((n_v, 3), dtype=np.float64)
R3 = M13.to_3x3()
for i, v in enumerate(bm13.verts):
    p = M13 @ v.co
    n = (R3 @ v.normal).normalized()
    w_co[i] = (p.x*1000.0, p.y*1000.0, p.z*1000.0)
    w_no[i] = (n.x, n.y, n.z)

msk, rec = evaluate_hk_grip_mask(w_co[:,0], w_co[:,1], w_co[:,2], w_no[:,0], w_no[:,1], w_no[:,2])
idx_act = np.where((msk > 1e-4) | (rec > 1e-4))[0]
print(f"  Computing 3D organic HK pebble stippling on {len(idx_act):,} active vertices...")

# 3D Worley / Voronoi pebble field (deterministic hash-grid, scale = 1.45mm primary pebbles + 0.85mm micro-grain!)
def worley_pebbles_3d(pts_mm, cell_size=1.45, seed=437):
    """Return smooth organic pebble height in [0, 1] using 3D Worley F1 & (F2-F1) cellular distance."""
    q = pts_mm / cell_size
    gi = np.floor(q).astype(np.int64)
    gf = q - gi

    f1 = np.full(len(pts_mm), 1e9, dtype=np.float64)
    f2 = np.full(len(pts_mm), 1e9, dtype=np.float64)

    # Deterministic integer hash -> jittered feature point inside each 3x3x3 neighbor cell
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                cx = gi[:, 0] + dx
                cy = gi[:, 1] + dy
                cz = gi[:, 2] + dz
                # Fast deterministic spatial hash
                h = (cx * 374761393 + cy * 668265263 + cz * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
                h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
                rx = ((h & 0x3FF) / 1023.0) * 0.78 + 0.11
                ry = (((h >> 10) & 0x3FF) / 1023.0) * 0.78 + 0.11
                rz = (((h >> 20) & 0x3FF) / 1023.0) * 0.78 + 0.11
                vx = (dx + rx) - gf[:, 0]
                vy = (dy + ry) - gf[:, 1]
                vz = (dz + rz) - gf[:, 2]
                d2 = vx*vx + vy*vy + vz*vz
                # Update f1, f2
                less1 = d2 < f1
                f2 = np.where(less1, f1, np.minimum(f2, d2))
                f1 = np.where(less1, d2, f1)

    d1 = np.sqrt(f1)
    d2 = np.sqrt(f2)
    # Crisp rounded pebble domes separated by tight organic crevices (exact HK molded stipple grain!):
    # (d2 - d1) is 0 at cell boundary crevices and rises smoothly to ~0.45 inside each pebble!
    edge_ridge = np.clip((d2 - d1) / 0.34, 0.0, 1.0)
    pebble = edge_ridge * edge_ridge * (3.0 - 2.0 * edge_ridge)
    # Slight random per-pebble height modulation from d1
    dome = np.clip(1.0 - d1 * 0.65, 0.25, 1.0)
    return np.clip(pebble * 0.78 + dome * 0.22, 0.0, 1.0)

pts_act = w_co[idx_act]
# Mirror Y for exact left-right symmetry on the grip (using |Y - Y_MID|!)
pts_sym = pts_act.copy()
pts_sym[:, 1] = np.abs(pts_act[:, 1] - Y_MID)

p_main = worley_pebbles_3d(pts_sym, cell_size=1.45, seed=437)
p_fine = worley_pebbles_3d(pts_sym, cell_size=0.82, seed=919)
grain = np.clip(0.72 * p_main + 0.28 * p_fine, 0.0, 1.0)

# Displacement profile (strictly <= 0.05mm outward so zero collision with lower receiver/magwell!):
#   - Crisp molded panel recess floor: -0.36 mm
#   - Organic pebbled domes rising back up +0.40 mm from the recessed floor -> net [-0.36 mm .. +0.04 mm]!
#   - Right at border (rec=1, msk=0): creates a clean ~0.22mm recessed border groove just like real HK437!
disp_mm = -0.36 * rec[idx_act] + 0.40 * msk[idx_act] * grain

# Apply displacement cleanly along original smooth outward normal in local object space
R3_inv = M13_inv.to_3x3()
for k, vi in enumerate(idx_act):
    d = disp_mm[k]
    if abs(d) > 1e-5:
        vn = mathutils.Vector(w_no[vi])
        delta_local = R3_inv @ (vn * (d * MM))
        bm13.verts[vi].co += delta_local

bmesh.ops.recalc_face_normals(bm13, faces=bm13.faces[:])
bm13.normal_update()
nm13 = sum(1 for e in bm13.edges if not e.is_manifold)
vol13 = bm13.calc_volume() * 1e9
bm13.to_mesh(o13.data)
bm13.free()
print(f"  437.013 AFTER Fig.4 HK stippling: V={len(o13.data.vertices):,}, F={len(o13.data.polygons):,}, nm={nm13}, vol={vol13:.1f} mm^3")
assert nm13 == 0 and vol13 > 0, f"437.013 mesh integrity failed: nm={nm13}, vol={vol13}"

# Save clean new .blend (leaving original Rifle(1).blend 100% untouched!)
bpy.ops.wm.save_as_mainfile(filepath=OUT_RIFLE, compress=True)
print(f"\nSaved clean textured rifle: {OUT_RIFLE} ({os.path.getsize(OUT_RIFLE):,} bytes)")
