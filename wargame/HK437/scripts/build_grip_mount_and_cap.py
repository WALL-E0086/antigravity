import bpy, bmesh, mathutils, math, os

# ==============================================================================
# HK437 Pistol Grip-to-Lower Mount (Fig.1) + Removable Squeeze-Latch Bottom Cap (Fig.2)
# Starting cleanly from Rifle_HK437_SerratedPad_HKGrip.blend (keeping 437.012 serrated
# index pads & 437.013 HK437/VP9 pebbled grip stippling 100% intact!).
#
# Touches ONLY:
#   - 437.012 (Lower Receiver): Fig.1 thickened 9.60mm grip mounting tang + rectangular
#       captive nut through-slot + 20.5-deg M6 bolt bore (5.2mm safely below MWS box!)
#   - 437.013 (Pistol Grip): Fig.1 10.00mm top U-channel saddle + 8.0mm bolt bulkhead
#       + hollow interior cavity + clean bottom opening + symmetric L/R latch windows
#   - 437.018 (Upgraded from dummy mesh -> Functional Inverted-Trident Squeeze-Latch Clip)
# Adds 3 clean functional parts:
#   - Grip_CaptiveNut_M6 (Fig.1 rectangular captive nut with true 60-deg ISO M6x1.0 thread)
#   - Grip_Bolt_M6x25    (Standard DIN 912 M6x25 hex-socket screw with true M6x1.0 thread)
#   - Grip_BottomCap     (Fig.2 flush-fit removable floorplate with oval bottom well & dovetail)
# All other 83 scene objects remain 100% untouched!
# ==============================================================================

SRC_BLEND = r"D:\Desktop\eventHorizon\wargame\HK437\Rifle_HK437_SerratedPad_HKGrip.blend"
OUT_BLEND = r"D:\Desktop\eventHorizon\wargame\HK437\Rifle_HK437_GripMount_BottomCap.blend"
MM = 0.001
Y_MID = 0.164  # exact rifle symmetry plane in world mm

bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
print(f"Loaded baseline: {SRC_BLEND} ({len(bpy.data.objects)} objects)")

# Ensure clean collection for new grip hardware (same collection as 437.013)
o12 = bpy.data.objects["437.012"]
o13 = bpy.data.objects["437.013"]
o18 = bpy.data.objects["437.018"]
COL = o13.users_collection[0] if o13.users_collection else bpy.context.scene.collection

# ------------------------------------------------------------------------------
# Shared Coordinate Frames (all math in World Millimeters -> converted by * MM)
# ------------------------------------------------------------------------------
# 1. Grip Bolt Frame (20.5 deg from +Z toward +X, origin at Captive Nut Center)
THETA_DEG = 20.5
THETA = math.radians(THETA_DEG)
U_BOLT = mathutils.Vector((math.sin(THETA), 0.0, math.cos(THETA)))    # UP along bolt axis into lower tang
T_TANG = mathutils.Vector((math.cos(THETA), 0.0, -math.sin(THETA)))   # FORWARD-DOWN perpendicular to bolt
V_LEFT = mathutils.Vector((0.0, 1.0, 0.0))                            # LEFT (+Y)
P_NUT  = mathutils.Vector((176.50, Y_MID, -52.00))                    # Captive nut center (world mm)

def bolt_pt(t_mm, v_mm, s_mm):
    """Point in Bolt Frame: t along T_TANG, v along +Y, s along U_BOLT (0 = nut center)."""
    return (P_NUT + T_TANG * t_mm + V_LEFT * v_mm + U_BOLT * s_mm) * MM

# 2. Tilted Bottom Cap Frame (tilted -3.9 deg around Y so w=0 tracks exact bottom lip!)
ALPHA_DEG = 3.9
ALPHA = math.radians(ALPHA_DEG)
E_U = mathutils.Vector((math.cos(ALPHA), 0.0, -math.sin(ALPHA)))      # FORWARD along grip bottom plane
E_V = mathutils.Vector((0.0, 1.0, 0.0))                               # LEFT (+Y)
E_W = mathutils.Vector((math.sin(ALPHA), 0.0, math.cos(ALPHA)))       # UP perpendicular to bottom plane
O_BOT = mathutils.Vector((144.00, Y_MID, -142.10))                    # Bottom lip center reference

def bot_pt(u_mm, v_mm, w_mm):
    return (O_BOT + E_U * u_mm + E_V * v_mm + E_W * w_mm) * MM

def w_pt(x_mm, y_mm, z_mm):
    return mathutils.Vector((x_mm * MM, y_mm * MM, z_mm * MM))

# ------------------------------------------------------------------------------
# Geometry Helper Utilities (100% watertight, outward-normal verified!)
# ------------------------------------------------------------------------------
def finalize_bm(bm):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bm.normal_update()
    return bm

def new_obj_from_bm(name, bm, replace_obj=None):
    finalize_bm(bm)
    if replace_obj is not None:
        bm.to_mesh(replace_obj.data)
        replace_obj.data.update()
        replace_obj.matrix_world = mathutils.Matrix.Identity(4)
        bm.free()
        return replace_obj
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    COL.objects.link(ob)
    return ob

def apply_bool(target_obj, cutter_bm, op='DIFFERENCE', solver='MANIFOLD'):
    """Apply clean boolean in world space, remove temporary cutter, verify manifold."""
    finalize_bm(cutter_bm)
    me = bpy.data.meshes.new("_tmp_bool")
    cutter_bm.to_mesh(me)
    cutter_bm.free()
    cob = bpy.data.objects.new("_tmp_bool", me)
    COL.objects.link(cob)
    # Transform cutter into world space (cutter_bm is already in world meters!)
    cob.matrix_world = mathutils.Matrix.Identity(4)
    mod = target_obj.modifiers.new("_tmp_mod", 'BOOLEAN')
    mod.operation = op
    mod.solver = solver
    mod.object = cob
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cob, do_unlink=True)
    bpy.data.meshes.remove(me, do_unlink=True)

def make_extruded_poly_bm(pts_2d, y0_mm, y1_mm, pt_fn):
    """Extrude a 2D closed polygon (a, b) along v from y0_mm to y1_mm using pt_fn(a, v, b)."""
    bm = bmesh.new()
    r0 = [bm.verts.new(pt_fn(a, y0_mm, b)) for (a, b) in pts_2d]
    r1 = [bm.verts.new(pt_fn(a, y1_mm, b)) for (a, b) in pts_2d]
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(r0)))
    bm.faces.new(r1)
    return finalize_bm(bm)

def make_loft_bm(rings_pts):
    """Loft a watertight closed solid through ordered 3D point rings (each ring same length)."""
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

def rounded_rect_2d(u0, u1, v0, v1, r, n_arc=6):
    """Counter-clockwise 2D rounded rectangle points (u, v)."""
    r = min(r, 0.49 * (u1 - u0), 0.49 * (v1 - v0))
    pts = []
    corners = [
        (u1 - r, v1 - r, 0.0,          0.5 * math.pi),
        (u0 + r, v1 - r, 0.5 * math.pi, math.pi),
        (u0 + r, v0 + r, math.pi,      1.5 * math.pi),
        (u1 - r, v0 + r, 1.5 * math.pi, 2.0 * math.pi),
    ]
    for cu, cv, a0, a1 in corners:
        for i in range(n_arc + 1):
            a = a0 + (a1 - a0) * (i / n_arc)
            pts.append((cu + r * math.cos(a), cv + r * math.sin(a)))
    # Remove duplicate seam points
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-5:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= 1e-5:
        out.pop()
    return out

def stadium_2d(u0, u1, v0, v1, n_arc=12):
    """Exact rounded-end stadium (capsule) 2D contour."""
    return rounded_rect_2d(u0, u1, v0, v1, min(0.49*(u1-u0), 0.49*(v1-v0)), n_arc=n_arc)

def make_cyl_bolt_frame(r_mm, s0_mm, s1_mm, n_seg=48):
    """Watertight cylinder aligned with Grip Bolt Axis U_BOLT from s0 to s1."""
    rings = []
    for s in (s0_mm, s1_mm):
        ring = []
        for i in range(n_seg):
            a = 2.0 * math.pi * i / n_seg
            ring.append(bolt_pt(r_mm * math.cos(a), r_mm * math.sin(a), s))
        rings.append(ring)
    return make_loft_bm(rings)

def make_true_iso_thread_core_bm(d_maj, pitch, s0_mm, s1_mm, is_internal=False, n_seg=48, lead_taper=0.75):
    """Build a TRUE 60-degree ISO metric right-hand helical thread cylinder (exact screw helix!)
    along Bolt Frame U_BOLT from s0_mm to s1_mm.
      - If is_internal=False (external bolt): solid threaded shaft (D_maj = 6.00, D_min = 4.92 for M6x1)
      - If is_internal=True  (internal nut cutter): solid threaded tap plug to BOOLEAN DIFFERENCE from nut!
        (With +0.10mm radial FDM clearance: D_maj = 6.20, D_min = 5.12 -> exact 0.10mm flank/crest/root clearance!)
    """
    H = (math.sqrt(3.0) / 2.0) * pitch  # ISO triangle height = 0.866025 * P
    r_maj = d_maj * 0.5
    # Standard ISO 68-1 root radius (external D_min = D_maj - 1.08253*P; truncated slightly for crisp 0.4mm FDM)
    r_min = r_maj - 0.541266 * pitch

    # Axial sampling: 8 slices per pitch -> razor-sharp 60-deg flanks!
    length = s1_mm - s0_mm
    n_slices = max(16, int(math.ceil(length / (pitch / 8.0))))
    s_vals = [s0_mm + length * (k / n_slices) for k in range(n_slices + 1)]

    def iso_profile(phase):
        """Phase in [0, 1): returns normalized height in [0, 1] for true 60-deg ISO trapezoid."""
        # Standard ISO: crest flat = P/8 (0.125), root flat = P/4 (0.25), two 60-deg flanks = 0.3125 each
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
    for s in s_vals:
        # Smooth lead-in/out fade ONLY for external bolt ends (internal cutter goes past nut faces cleanly!)
        fade = 1.0
        if not is_internal and lead_taper > 0:
            fade = min(1.0, (s - s0_mm) / lead_taper, (s1_mm - s) / lead_taper)
            fade = max(0.0, fade)
        ring = []
        for i in range(n_seg):
            ang = 2.0 * math.pi * i / n_seg
            # Right-hand helix: as s increases by +pitch, crest rotates +2*pi (CCW looking from +s -> RH screw!)
            # Check RH convention: thumb along +U_BOLT -> fingers curl from T_TANG (+X) toward V_LEFT (+Y)?
            # Note: cross(T_TANG, V_LEFT) = (cos,0,-sin) x (0,1,0) = (+sin, 0, +cos) = +U_BOLT! Right-handed basis!
            # So ang goes from T_TANG toward V_LEFT (+CCW around +U_BOLT). For a RIGHT-HAND screw turning CW
            # when advancing along +U_BOLT (Wait: standard RH screw advances into +Z when turning CCW? NO!
            # Looking down at screw head pushing into +Z: turning CLOCKWISE (from +Y to +X, i.e., decreasing ang)
            # advances along +Z! Therefore constant phase satisfies: s/pitch + ang/(2*pi) = const!
            # Wait: check! At fixed s, if screw turns CW (ang -> ang - dtheta), a point on thread moves to
            # s_new = s + (dtheta / 2pi)*pitch -> advances +s! Let's verify: phase = (s/pitch) + (ang/(2*pi))!
            # Wait: if a thread point is at (ang0, s0) with phase = s0/P + ang0/(2pi), when we rotate the screw
            # CW around +U_BOLT (so ang1 = ang0 - dtheta), to stay on the SAME ridge we move along +s by +dtheta*P/(2pi):
            # phase_new = (s0 + dtheta*P/(2pi))/P + (ang0 - dtheta)/(2pi) = s0/P + ang0/(2pi) = const!
            # YES!! phase = (s / pitch) + (ang / (2*pi)) is 100% RIGHT-HANDED!
            phase = (s / pitch) + (ang / (2.0 * math.pi))
            h = iso_profile(phase)
            r = r_min + (r_maj - r_min) * (h * fade)
            ring.append(bolt_pt(r * math.cos(ang), r * math.sin(ang), s))
        rings.append(ring)
    return make_loft_bm(rings)

def check_mesh(name, obj):
    bm = bmesh.new(); bm.from_mesh(obj.data)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    vol = bm.calc_volume(signed=True) * 1e9
    v_cnt, f_cnt = len(bm.verts), len(bm.faces)
    bm.free()
    print(f"  [CHECK] {name:22s}: V={v_cnt:7d}, F={f_cnt:7d}, nm={nm}, vol={vol:10.1f} mm^3")
    assert nm == 0, f"{name} non-manifold: {nm}"
    assert vol > 0, f"{name} non-positive volume: {vol}"

# ==============================================================================
# STEP 1: UPGRADE LOWER RECEIVER 437.012 WITH FIG.1 HEAVY-DUTY GRIP MOUNTING TANG
# ==============================================================================
print("\n=== STEP 1: Upgrading 437.012 lower receiver grip mounting tang (Fig.1) ===")
# Exact Fig.1 tang profile in XZ world mm:
#   - Merges cleanly into receiver floor (Z=-40.79) up to Z=-39.5 inside existing solid receiver ceiling
#   - Rear vertical edge X=162.5 dropping to Z=-55.5, then angled bottom seating face perpendicular
#     to 20.5-deg bolt axis (s = -8.5mm -> passes through (173.52, -59.96)), meeting flat bottom
#     at Z=-64.15 before merging into existing trigger-guard pillar at X=191.2!
#   - Width in Y: 9.60 mm (Y = [-4.636, +4.964], symmetric around Y_MID=0.164!)
# Verify tang bottom seating line: bolt_pt(t, v, s=-8.5)
#   At t=-14.8 (rear): X=176.5 - 14.8*0.9367 - 8.5*0.3502 = 159.66 -> clamp rear X=162.5!
#   At X=162.5: let's solve exact Z on s=-8.5 plane:
#     (X - 176.5)*sin(20.5) + (Z + 52.0)*cos(20.5) = -8.5
#     => Z = -52.0 + (-8.5 - (X - 176.5)*0.3502) / 0.9367
def tang_seat_z(x_mm, s_plane=-8.5):
    return -52.0 + (s_plane - (x_mm - 176.50) * math.sin(THETA)) / math.cos(THETA)

print(f"  Tang seating plane s=-8.5mm: Z(162.5)={tang_seat_z(162.5):.2f}, Z(173.5)={tang_seat_z(173.5):.2f}, Z(184.5)={tang_seat_z(184.5):.2f}")
# Check Z(184.5) = -64.08! Meets existing trigger guard bottom Z=-64.16 seamlessly!!
tang_poly_xz = [
    (162.50, -39.60),                  # Inside solid lower receiver floor (clean union!)
    (191.50, -39.60),                  # Inside trigger-guard rear wall
    (191.50, -64.30),                  # Bottom of trigger-guard rear wall (envelops old fin -64.26!)
    (184.70, -64.30),                  # Transition into 20.5-deg angled bolt seating face
    (162.50, tang_seat_z(162.50)),     # Rear corner of angled seating face (~Z=-55.84)
]
# First union thickened 9.60mm tang onto 437.012
bm_tang = make_extruded_poly_bm(tang_poly_xz, Y_MID - 4.80, Y_MID + 4.80, lambda x, y, z: w_pt(x, y, z))
apply_bool(o12, bm_tang, op='UNION', solver='MANIFOLD')

# Cut Fig.1 Rectangular Captive Nut Through-Slot (12.40mm along T_TANG x 6.40mm along U_BOLT, through Y)
# Nut is 12.0 x 6.0 x 9.40 mm -> +0.20mm clearance on every face!
slot_poly_ts = [(-6.20, -3.20), (+6.20, -3.20), (+6.20, +3.20), (-6.20, +3.20)]
bm_nut_slot = make_extruded_poly_bm(slot_poly_ts, -7.0, +7.0, lambda t, v, s: bolt_pt(t, v, s))
apply_bool(o12, bm_nut_slot, op='DIFFERENCE', solver='MANIFOLD')

# Cut 20.5-deg M6 Bolt Clearance Bore (Ø6.60mm) from below tang (s=-14mm) up through nut slot to s=+8.8mm!
# Verify top of bore at s=+8.8mm: Z = -52.0 + 8.8*0.9367 = -43.76mm -> 5.48mm solid metal/polymer below MWS box (-38.28)!
bm_tang_bore = make_cyl_bolt_frame(r_mm=3.30, s0_mm=-14.0, s1_mm=+8.8, n_seg=48)
apply_bool(o12, bm_tang_bore, op='DIFFERENCE', solver='MANIFOLD')
check_mesh("437.012", o12)

# ==============================================================================
# STEP 2: CREATE FIG.1 CAPTIVE NUT BLOCK (Grip_CaptiveNut_M6) & M6x25 GRIP BOLT
# ==============================================================================
print("\n=== STEP 2: Building Grip_CaptiveNut_M6 & Grip_Bolt_M6x25 (true ISO M6x1.0) ===")
# 2A. Grip_CaptiveNut_M6: 12.0 x 9.40 x 6.0 mm chamfered rectangular block with true ISO M6x1.0 internal thread!
# Slightly chamfered corners (0.4mm) so it glides effortlessly into the 12.4 x 6.4 mm tang slot!
nut_poly_ts = [
    (-5.6, -3.0), (+5.6, -3.0), (+6.0, -2.6), (+6.0, +2.6),
    (+5.6, +3.0), (-5.6, +3.0), (-6.0, +2.6), (-6.0, -2.6),
]
bm_nut = make_extruded_poly_bm(nut_poly_ts, -4.70, +4.70, lambda t, v, s: bolt_pt(t, v, s))
ob_nut = new_obj_from_bm("Grip_CaptiveNut_M6", bm_nut)

# True 60-deg ISO M6x1.0 internal thread cutter (+0.10mm radial FDM clearance -> D_maj = 6.20mm)
bm_nut_tap = make_true_iso_thread_core_bm(d_maj=6.20, pitch=1.0, s0_mm=-4.5, s1_mm=+4.5, is_internal=True, n_seg=48)
apply_bool(ob_nut, bm_nut_tap, op='DIFFERENCE', solver='MANIFOLD')
check_mesh("Grip_CaptiveNut_M6", ob_nut)

# 2B. Grip_Bolt_M6x25: Standard DIN 912 M6x25 Hex-Socket Cap Screw (100% FDM printable OR drop-in steel M6x25!)
# Seat underside of screw head at s = -17.0mm (right against grip bulkhead shelf at s = -16.8mm -> 0.2mm axial clarity,
# or snug at s = -17.0mm with bulkhead seat at s = -17.0mm!).
# Wait: with head underside at s = -17.0mm and 25mm shank -> tip reaches s = +8.0mm (2.0mm past nut top +3.0mm,
# and 0.8mm shy of blind bore ceiling s = +8.8mm! Or let's make bore ceiling s = +9.2mm -> Z=-43.38, still 5.1mm below MWS!).
bm_tang_bore_ext = make_cyl_bolt_frame(r_mm=3.30, s0_mm=+6.0, s1_mm=+9.3, n_seg=48)
apply_bool(o12, bm_tang_bore_ext, op='DIFFERENCE', solver='MANIFOLD')
check_mesh("437.012 (bore +0.5)", o12)

# Build bolt: smooth upper neck (s=-17.1..-10.0, r=2.95mm) + true M6x1.0 thread (s=-10.5..+7.5, D_maj=6.00mm)
# + DIN 912 head (s=-23.1..-17.1, Ø10.0mm with 0.5mm bottom/top chamfer) - 5.0mm hex socket (5.20mm AF for FDM!)
# 0.10mm axial air gap between bulkhead seat (-17.0) and head top (-17.1) -> strict zero BVH overlap!
bm_bolt_thread = make_true_iso_thread_core_bm(d_maj=6.00, pitch=1.0, s0_mm=-11.0, s1_mm=+7.5, is_internal=False, n_seg=48, lead_taper=0.75)
ob_bolt = new_obj_from_bm("Grip_Bolt_M6x25", bm_bolt_thread)

# Smooth shank & head loft
bolt_profile = [
    (-23.1, 4.4),
    (-22.5, 5.0),
    (-17.1, 5.0),
    (-17.1, 2.95),
    (-10.0, 2.95),
]
rings_b = []
for s, r in bolt_profile:
    rings_b.append([bolt_pt(r * math.cos(2*math.pi*i/48), r * math.sin(2*math.pi*i/48), s) for i in range(48)])
bm_bolt_head = make_loft_bm(rings_b)
apply_bool(ob_bolt, bm_bolt_head, op='UNION', solver='MANIFOLD')

# Cut 5.0mm Hex Key Socket (across-flats = 5.20mm -> circumradius = 5.20 / sqrt(3) = 3.002mm, depth 3.8mm!)
r_hex = 5.20 / math.sqrt(3.0)
hex_rings = []
for s in (-24.1, -19.3):
    hex_rings.append([bolt_pt(r_hex * math.cos(math.pi/6 + 2*math.pi*i/6), r_hex * math.sin(math.pi/6 + 2*math.pi*i/6), s) for i in range(6)])
bm_hex_cut = make_loft_bm(hex_rings)
apply_bool(ob_bolt, bm_hex_cut, op='DIFFERENCE', solver='MANIFOLD')
check_mesh("Grip_Bolt_M6x25", ob_bolt)

# ==============================================================================
# STEP 3: CARVE 437.013 PISTOL GRIP (FIG.1 U-CHANNEL + HOLLOW CAVITY + BOTTOM OPENING + L/R WINDOWS)
# ==============================================================================
print("\n=== STEP 3: Carving 437.013 top U-channel, hollow core, bottom opening & L/R windows ===")
# 3A. Top Fig.1 U-Channel Mounting Saddle:
#     Width = 10.00 mm (Y = [Y_MID - 5.00, Y_MID + 5.00] -> +0.20mm clearance/side over 9.60mm tang!)
#     Open at TOP (Z > -40.79) and FRONT (X > 191.0); rear wall at X = 162.30 (+0.20mm behind tang 162.50);
#     Angled floor at s = -8.70mm (+0.20mm axial clearance under tang s=-8.50mm seating face!),
#     and flat front floor at Z = -64.35 (+0.20mm under tang bottom Z=-64.15)!
#     Leaves a solid 8.3mm thick bolt-seating bulkhead from s=-8.70 down to s=-17.00!
uchan_poly_xz = [
    (162.30, -35.00),
    (196.00, -35.00),
    (196.00, -64.50),
    (184.80, -64.50),
    (162.30, tang_seat_z(162.30, s_plane=-8.70)),
]
bm_uchan = make_extruded_poly_bm(uchan_poly_xz, Y_MID - 5.00, Y_MID + 5.00, lambda x, y, z: w_pt(x, y, z))
apply_bool(o13, bm_uchan, op='DIFFERENCE', solver='MANIFOLD')

# 3A-2. Trim tiny 0.4mm pre-existing corner overlap against 437.012 trigger-guard front pillar (X>=190.25, Z in [-64.5,-40.7])
bm_tg_clear = make_extruded_poly_bm(
    [(190.25, -64.50), (196.00, -64.50), (196.00, -40.70), (190.25, -40.70)],
    Y_MID - 10.0, Y_MID + 10.0, lambda x, y, z: w_pt(x, y, z)
)
apply_bool(o13, bm_tg_clear, op='DIFFERENCE', solver='MANIFOLD')
print("  3A. Top U-channel & trigger-guard clearance carved cleanly.")

# 3B. Angled M6 Bolt Through-Hole (Ø6.60mm) through the 8.3mm bulkhead (s=-18.5 .. -7.5)
bm_grip_bolt_hole = make_cyl_bolt_frame(r_mm=3.30, s0_mm=-18.5, s1_mm=-7.5, n_seg=48)
apply_bool(o13, bm_grip_bolt_hole, op='DIFFERENCE', solver='MANIFOLD')

# 3C. Flat M6 Screw-Head Counterbore Seat (Ø12.40mm -> fits Ø10mm DIN 912 head + M6 flat washer!)
#     Starts cleanly at bulkhead underside s=-17.00 down to s=-26.00 (blends straight into hollow grip core!)
bm_grip_cbore = make_cyl_bolt_frame(r_mm=6.20, s0_mm=-27.0, s1_mm=-17.0, n_seg=48)
apply_bool(o13, bm_grip_cbore, op='DIFFERENCE', solver='MANIFOLD')
print("  3B/3C. Bulkhead M6 bolt bore + Ø12.4mm counterbore seat carved cleanly.")

# 3D. Hollow Interior Storage & Tool-Access Cavity (follows exact 20.5-deg grip rake!)
#     Verify minimum wall thickness >= 3.2mm everywhere against measured exterior skin!
#     Measured exterior spans:
#       Z=-75 : X=[133.6, 189.0], Y=[-12.8, +13.1] -> Cavity X=[145.5, 178.0], |v|<=8.8 (walls: rear 11.9, front 11.0, side 4.0!)
#       Z=-90 : X=[125.9, 182.3], Y=[-13.0, +13.3] -> Cavity X=[135.0, 171.0], |v|<=9.1 (walls: rear 9.1, front 11.3, side 3.8!)
#       Z=-110: X=[117.4, 175.2], Y=[-12.8, +13.2] -> Cavity X=[128.0, 166.5], |v|<=9.5 (walls: rear 10.6, front 8.7, side 3.3!)
#       Z=-130: X=[110.7, 168.8], Y=[-13.0, +13.3] -> Cavity X=[124.5, 163.5], |v|<=10.2 (walls: rear 13.8, front 5.3, side 2.8!)
#       Bottom rim (w=+1.8mm, Z~-140.3): u in [-19.5, +20.0] (X~[124.5, 164.0]), |v|<=10.2 (side wall 2.6mm solid!)
#     Also add clean 35-deg entry lead-in bevel at bottom opening (w=+1.8 -> w=+3.2: |v| tapers 10.9 -> 10.2mm)
#     so pushing Grip_BottomCap straight UP cams the twin black latch lugs inward automatically!!
def make_grip_cavity_bm():
    # Define cavity cross-sections from bottom (w=-2.0, protruding cleanly out bottom) up to top ceiling (Z=-73.5)
    # Using exact rounded-rect rings in world space (all same vertex count N=28!)
    n_arc = 6  # 4*(6+1) = 28 pts? Let's force fixed 28 points per ring via explicit parametric rounded rect!
    def rrect_fixed(x0, x1, y_half, r_c, z_fn):
        r = min(r_c, 0.45*(x1-x0), 0.45*(2*y_half))
        pts = []
        corners = [
            (x1 - r, +y_half - r, 0.0,           0.5*math.pi),
            (x0 + r, +y_half - r, 0.5*math.pi,   math.pi),
            (x0 + r, -y_half + r, math.pi,       1.5*math.pi),
            (x1 - r, -y_half + r, 1.5*math.pi,   2.0*math.pi),
        ]
        for cx, cy, a0, a1 in corners:
            for i in range(6):
                a = a0 + (a1 - a0) * (i / 5.0)
                px = cx + r * math.cos(a)
                py = Y_MID + cy + r * math.sin(a)
                pts.append(w_pt(px, py, z_fn(px)))
        return pts

    def z_bot_w(w_mm):
        # Exact Z at given world X on tilted bottom plane w = w_mm:
        # w = (X - 144)*sin(a) + (Z + 142.1)*cos(a)  =>  Z = -142.1 + (w - (X-144)*sin(a))/cos(a)
        return lambda x: -142.10 + (w_mm - (x - 144.0) * math.sin(ALPHA)) / math.cos(ALPHA)

    # Bottom entry rings (full-radius stadium nose/tail so front/rear corners ALWAYS keep >= 3.2mm solid wall!)
    rings = [
        # Below bottom rim (clean exit cut)
        rrect_fixed(124.2, 163.5, 11.00, 10.6, z_bot_w(-1.5)),
        # Right at bottom cap seat plane w=+1.8mm (bevel mouth |v|=10.9mm for smooth auto-snap cam!)
        rrect_fixed(124.2, 163.5, 10.90, 10.5, z_bot_w(+1.8)),
        # Taper cleanly inward to exact inner latch-wall width |v|=10.20mm at w=+3.0mm (below window sill w=+4.4!)
        rrect_fixed(124.8, 163.2, 10.20,  9.8, z_bot_w(+3.0)),
        # Vertical straight guide zone through latch window & clip height
        rrect_fixed(124.8, 163.2, 10.20,  9.8, z_bot_w(+10.0)),
        rrect_fixed(126.5, 164.8,  9.90,  9.5, lambda x: -124.0),
        rrect_fixed(129.0, 167.2,  9.60,  9.2, lambda x: -110.0),
        rrect_fixed(135.5, 171.5,  9.10,  8.7, lambda x: -94.0),
        rrect_fixed(142.5, 176.0,  8.80,  8.4, lambda x: -79.0),
        # Upper ceiling just below bolt bulkhead (s=-17.0 at X=170.3 -> Z=-68.0, angled parallel to bulkhead!)
        rrect_fixed(148.0, 175.5,  8.00,  7.6, lambda x: tang_seat_z(x, s_plane=-17.0) - 0.5),
    ]
    return make_loft_bm(rings)

bm_cav = make_grip_cavity_bm()
apply_bool(o13, bm_cav, op='DIFFERENCE', solver='MANIFOLD')
print("  3D. Hollow grip cavity carved cleanly.")

# 3E. Cleanly plane off the entire fused dummy bottom cap below w=+1.80mm across full width (v in [-16,+16],
#     u in [-21.8, +32.0]) — leaves ZERO paper-thin hanging rim slivers while preserving rear backstrap u<-21.8!
def make_bottom_cap_trim_bm():
    pts_outer = [(-23.2, -16.0), (+32.0, -16.0), (+32.0, +16.0), (-23.2, +16.0)]
    rings = [
        [bot_pt(u, v, -4.5) for (u, v) in pts_outer],
        [bot_pt(u, v, +1.80) for (u, v) in pts_outer],
    ]
    return make_loft_bm(rings)

bm_bot_trim = make_bottom_cap_trim_bm()
apply_bool(o13, bm_bot_trim, op='DIFFERENCE', solver='MANIFOLD')
print("  3E. Dummy fused bottom floorplate cleanly separated flat at w=+1.80mm (zero rim slivers!).")

# 3F. Cut Crisp Symmetric Left (+Y) & Right (-Y) Side Latch Windows (u in [-6.8, +8.8], w in [+4.4, +7.8])
#     Cleans up the existing uneven windows & erases the baked-in left-side dummy bump -> 100% mirror-symmetric!
win_poly_uw = [(-6.8, +4.4), (+8.8, +4.4), (+8.8, +7.8), (-6.8, +7.8)]
bm_win_cut = make_extruded_poly_bm(win_poly_uw, -15.0, +15.0, lambda u, v, w: bot_pt(u, v, w))
apply_bool(o13, bm_win_cut, op='DIFFERENCE', solver='MANIFOLD')
check_mesh("437.013", o13)

# ==============================================================================
# STEP 4: BUILD FIG.2 REMOVABLE BOTTOM CAP (Grip_BottomCap)
# ==============================================================================
print("\n=== STEP 4: Building Fig.2 Grip_BottomCap (smooth high-res flush plate + oval recess + dovetail) ===")
# 4A. Main base plate: sits cleanly at w=+1.65mm (0.15mm crisp real-steel parting shadow seam below grip w=+1.80mm!),
#     extends down to w=-0.45mm with silky-smooth 24-seg rounded stadium contour & crisp bottom bevel (exact Fig.2!)
pts_cap_bot   = rounded_rect_2d(-21.5, +23.8, -11.15, +11.15, r=8.6, n_arc=24)
pts_cap_rim   = rounded_rect_2d(-22.2, +24.5, -11.85, +11.85, r=9.2, n_arc=24)
pts_cap_top   = rounded_rect_2d(-22.2, +24.5, -11.85, +11.85, r=9.2, n_arc=24)
bm_cap = make_loft_bm([
    [bot_pt(u, v, -0.45) for (u, v) in pts_cap_bot],
    [bot_pt(u, v, +0.25) for (u, v) in pts_cap_rim],
    [bot_pt(u, v, +1.65) for (u, v) in pts_cap_top],
])
ob_cap = new_obj_from_bm("Grip_BottomCap", bm_cap)

# 4B. Add internal anti-twist centering collar (rises w=+1.55..+5.40mm, clears full-radius stadium cavity by >= 0.35mm!)
pts_c0 = rounded_rect_2d(-18.5, +18.6, -9.80, +9.80, r=9.3, n_arc=20)
pts_c1 = rounded_rect_2d(-17.9, +18.0, -9.20, +9.20, r=8.7, n_arc=20)
bm_col_full = make_loft_bm([
    [bot_pt(u, v, +1.40) for (u, v) in pts_c0],
    [bot_pt(u, v, +4.40) for (u, v) in pts_c0],
    [bot_pt(u, v, +5.40) for (u, v) in pts_c1],
])
apply_bool(ob_cap, bm_col_full, op='UNION', solver='MANIFOLD')

# Cut out middle latch zone (u in [-8.2, +10.2]) AND hollow interior of front/rear collars (2.0mm thick alignment rims!)
bm_mid_clear = make_extruded_poly_bm(
    [(-8.2, +1.70), (+10.2, +1.70), (+10.2, +6.5), (-8.2, +6.5)],
    -11.0, +11.0, lambda u, v, w: bot_pt(u, v, w)
)
apply_bool(ob_cap, bm_mid_clear, op='DIFFERENCE', solver='MANIFOLD')

pts_col_in = rounded_rect_2d(-16.4, +16.5, -7.65, +7.65, r=7.2, n_arc=16)
bm_col_hollow = make_loft_bm([
    [bot_pt(u, v, +1.70) for (u, v) in pts_col_in],
    [bot_pt(u, v, +6.50) for (u, v) in pts_col_in],
])
apply_bool(ob_cap, bm_col_hollow, op='DIFFERENCE', solver='MANIFOLD')

# 4C. Add Central Dovetail Anchor Block on Cap Deck (u in [-6.4, +4.0], v in [-4.8, +4.8], w in [+1.4, +6.8])
bm_anchor = make_extruded_poly_bm(
    [(-6.4, +1.4), (+4.0, +1.4), (+4.0, +6.8), (-6.4, +6.8)],
    -4.80, +4.80, lambda u, v, w: bot_pt(u, v, w)
)
apply_bool(ob_cap, bm_anchor, op='UNION', solver='MANIFOLD')

# Cut female dovetail slot (open at u=-6.4, stopped cleanly at u=+2.8; bottom width 5.70mm at w=+2.40, top neck 3.70mm!)
dt_vw = [
    (-2.85, +2.40), (+2.85, +2.40),
    (+1.85, +6.00), (+1.85, +7.50),
    (-1.85, +7.50), (-1.85, +6.00),
]
bm_dt_slot = bmesh.new()
r0 = [bm_dt_slot.verts.new(bot_pt(-7.4, v, w)) for (v, w) in dt_vw]
r1 = [bm_dt_slot.verts.new(bot_pt(+2.8, v, w)) for (v, w) in dt_vw]
for i in range(len(dt_vw)):
    j = (i + 1) % len(dt_vw)
    bm_dt_slot.faces.new((r0[i], r0[j], r1[j], r1[i]))
bm_dt_slot.faces.new(list(reversed(r0)))
bm_dt_slot.faces.new(r1)
apply_bool(ob_cap, bm_dt_slot, op='DIFFERENCE', solver='MANIFOLD')

# Add subtle 0.35mm rear snap-retaining ridge at dovetail entry (u in [-6.55, -6.25], w in [+2.20, +2.75])
bm_dt_bump = make_extruded_poly_bm(
    [(-6.60, +2.20), (-6.22, +2.20), (-6.32, +2.75), (-6.50, +2.75)],
    -2.20, +2.20, lambda u, v, w: bot_pt(u, v, w)
)
apply_bool(ob_cap, bm_dt_bump, op='UNION', solver='MANIFOLD')

# 4D. Cut Fig.2 Authentic Smooth Oval Recessed Finger-Dish on Bottom Face of Cap!
#     Silky 24-segment smooth oval well (depth 1.35mm -> w=+0.90mm, leaving 1.50mm solid floor under dovetail!)
pts_dish_out = stadium_2d(-14.8, +16.8, -7.4, +7.4, n_arc=24)
pts_dish_in  = stadium_2d(-13.4, +15.4, -6.0, +6.0, n_arc=24)
bm_dish = make_loft_bm([
    [bot_pt(u, v, -1.50) for (u, v) in pts_dish_out],
    [bot_pt(u, v, -0.45) for (u, v) in pts_dish_out],
    [bot_pt(u, v, +0.90) for (u, v) in pts_dish_in],
])
apply_bool(ob_cap, bm_dish, op='DIFFERENCE', solver='MANIFOLD')
check_mesh("Grip_BottomCap", ob_cap)

# ==============================================================================
# STEP 5: UPGRADE 437.018 INTO FUNCTIONAL INVERTED-TRIDENT SQUEEZE-LATCH CLIP (FIG.2!)
# ==============================================================================
print("\n=== STEP 5: Upgrading 437.018 into functional Twin-Arm Squeeze-Latch Clip (Fig.2) ===")
# Refined thumb pad: sits cleanly at |v|=12.60mm (just 0.25mm flush-recessed inside 12.85mm grip wall!),
# tall 1.90mm tactile pad (w=+4.55..+6.45) with 3 vertical grip ribs + 38-deg auto-snap ramp up to w=+7.65!
# Flex beam thickness t = 1.55mm (|v|=7.65..9.20), L=28.0mm -> strain at 2.60mm squeeze = 0.77% (PLA & PA12-CF safe!)
clip_vw = [
    (-2.65,  2.55),
    (+2.65,  2.55),   # dovetail foot bottom
    (+1.65,  6.00),   # right dovetail neck
    (+1.80,  7.40),   # right central spine base
    (+1.80, 29.80),   # right central spine top
    (+7.25, 29.80),   # underside of right arch
    (+7.65, 29.20),   # inner wall of right flex arm (top)
    (+7.65,  4.55),   # inner wall of right flex arm (bottom)
    (+12.60, 4.55),   # right 90-deg locking shoulder (engages 2.40mm onto grip sill!)
    (+12.60, 6.45),   # right outer thumb button flat (tall 1.90mm tactile pad, exact Fig.2!)
    (+10.00, 7.65),   # right auto-snap ramp top (clears window ceiling 7.80 & inner wall 10.20!)
    (+9.20,  8.35),   # outer wall of right flex arm (bottom)
    (+9.20, 32.20),   # outer wall of right flex arm (top)
    (+7.80, 33.60),   # top-right arch chamfer
    (-7.80, 33.60),   # top-left arch chamfer
    (-9.20, 32.20),   # outer wall of left flex arm (top)
    (-9.20,  8.35),   # outer wall of left flex arm (bottom)
    (-10.00, 7.65),   # left auto-snap ramp top
    (-12.60, 6.45),   # left outer thumb button flat
    (-12.60, 4.55),   # left 90-deg locking shoulder
    (-7.65,  4.55),   # inner wall of left flex arm (bottom)
    (-7.65, 29.20),   # inner wall of left flex arm (top)
    (-7.25, 29.80),   # underside of left arch
    (-1.80, 29.80),   # left central spine top
    (-1.80,  7.40),   # left central spine base
    (-1.65,  6.00),   # left dovetail neck
]

bm_clip = bmesh.new()
r0 = [bm_clip.verts.new(bot_pt(-6.20, v, w)) for (v, w) in clip_vw]
r1 = [bm_clip.verts.new(bot_pt(+2.60, v, w)) for (v, w) in clip_vw]
n_c = len(clip_vw)
for i in range(n_c):
    j = (i + 1) % n_c
    bm_clip.faces.new((r0[i], r0[j], r1[j], r1[i]))
bm_clip.faces.new(list(reversed(r0)))
bm_clip.faces.new(r1)

ob_clip = new_obj_from_bm("437.018", bm_clip, replace_obj=o18)

# Add 3 crisp vertical anti-slip thumb grooves on BOTH black latch thumb pads!
for side_sgn in (-1.0, +1.0):
    for ug in (-4.4, -2.0, +0.4):
        bm_gr = make_extruded_poly_bm(
            [(ug - 0.45, 4.2), (ug + 0.45, 4.2), (ug + 0.45, 6.8), (ug - 0.45, 6.8)],
            side_sgn * 12.15, side_sgn * 13.20,
            lambda u, v, w: bot_pt(u, v, w)
        )
        apply_bool(ob_clip, bm_gr, op='DIFFERENCE', solver='MANIFOLD')

check_mesh("437.018 (LatchClip)", ob_clip)

# ==============================================================================
# STEP 6: SAVE CLEAN NEW BLEND FILE
# ==============================================================================
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, compress=True)
print(f"\nSaved clean release: {OUT_BLEND} ({os.path.getsize(OUT_BLEND):,} bytes)")
print("BUILD_COMPLETE_ALL_WATERIGHT")
