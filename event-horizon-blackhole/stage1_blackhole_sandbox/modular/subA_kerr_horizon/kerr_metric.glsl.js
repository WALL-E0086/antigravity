// Sub-project A — True 3D Kerr Spacetime & Event Horizon Core (K1-Mino)
// Contract: docs/01_ASTROPHYSICS_SPEC.md & docs/05_MODULAR_ARCHITECTURE.md
// Units: G = c = M = 1 (r_s = 2M, b_crit(a=0) = 3*sqrt(3)*M = 5.1961524M)
// Algorithm: Stiffness-free u = 1/r Mino-time 2nd-order Boyer-Lindquist Velocity-Verlet
//            + ZAMO forward photon initialization (left screen -> Lz > 0 prograde)
//            + exact analytical pole crossing (zero seam, zero vortical false-trigger)
//            + adaptive horizon safety shell preserving prograde photon sphere at a = 0.998
//            + reusable KerrRay / kerrInitRay / kerrStepRay / kerrExitDir / kerrDopplerG for Sub-project B
// NOTE: Never place backticks inside GLSL comments!

export const KERR_METRIC_GLSL = `
const float KERR_R_CAM = 64.0;
const float KERR_R_ESC = 84.0;
const float KERR_ELEV_MAX = 1.483529864; // 85 deg in rad
const int   KERR_MAX_STEPS = 96;

struct RayResult {
  bool  captured;
  vec3  exitDir;
  float minR;
  float stepsUsed;
  float totalSweep;
  float lz;
};

struct KerrRay {
  float u;
  float vu;
  float mu;
  float vmu;
  float phi;
  float au;
  float amu;
  float lz;
  float q;
  float c2;
  float kConst;
  float a;
  float a2;
  float a2q;
  float rPlus;
  float uCap;
  float uEsc;
  float bScale;
  float maxU;
  float totalSweep;
  bool  captured;
};

struct KerrStepMid {
  float r;
  float mu;
  float phi;
  float dlam;
  float sigma;
};

// Exact Kerr prograde Keplerian redshift factor g(r, Lz) (docs/01 Sec 4.1)
float kerrDopplerG(float r, float lz, float spinA, float rIsco) {
  float a = clamp(spinA, 0.0, 0.998);
  float rVel = max(r, rIsco);
  float r32 = rVel * sqrt(rVel);
  float num = sqrt(max(1.0 - 3.0 / rVel + 2.0 * a / r32, 1e-4));
  float den = max(1.0 + (a - lz) / r32, 0.15);
  return num / den;
}

// Initialize a backward-Mino K1-Mino Kerr null geodesic via exact ZAMO forward-photon tetrad
// Right-handed BH frame: e1 = (1,0,0), n = (0, cos(elev), sin(elev)), e2 = cross(n, e1) = (0, sin(elev), -cos(elev))
// Camera at (0, 0, +rCam): mu0 = sin(elev), s0 = cos(elev), phi0 = -PI/2
// Left screen (screenM.x < 0) -> forward photon k^(phi) > 0 -> Lz > 0 (prograde approaching & D-wall flattening)
KerrRay kerrInitRay(vec2 screenM, float elevRad, float spinA) {
  float a = clamp(spinA, 0.0, 0.998);
  float a2 = a * a;
  float rPlus = kerrHorizon(a);
  // Adaptive safety shell: 0.015 for a <= 0.98, tightens to 0.00506 at a = 0.998 (< r_p+ = 1.0738M)
  float epsH = clamp(0.08 * (rPlus - 1.0), 0.004, 0.015);
  float uCap = 1.0 / (rPlus + epsH);
  float uEsc = 1.0 / KERR_R_ESC;

  float elev = clamp(elevRad, -KERR_ELEV_MAX, KERR_ELEV_MAX);
  float mu0 = sin(elev);
  float s0  = max(cos(elev), 1e-4);

  // Local ZAMO unit direction of forward physical photon arriving at camera from pixel screenM
  float r0 = KERR_R_CAM;
  float invD = inversesqrt(dot(screenM, screenM) + r0 * r0);
  float kr  =  r0 * invD;
  float kth =  screenM.y * invD;
  float kph = -screenM.x * invD;

  // ZAMO metric coefficients at (r0, mu0)
  float r02  = r0 * r0;
  float sig0 = r02 + a2 * mu0 * mu0;
  float del0 = r02 - 2.0 * r0 + a2;
  float r02pa2 = r02 + a2;
  float A0   = r02pa2 * r02pa2 - a2 * del0 * s0 * s0;
  float enu  = sqrt(max(sig0 * del0 / A0, 1e-12));
  float epsi = sqrt(max(A0 / sig0, 1e-12)) * s0;
  float omg0 = (2.0 * a * r0) / A0;

  // Covariant 4-momentum normalized to Killing energy E = -p_t = 1
  float eRaw = max(enu + omg0 * epsi * kph, 1e-6);
  float invE = 1.0 / eRaw;
  float lz   = (epsi * kph) * invE;
  float pr   = sqrt(sig0 / max(del0, 1e-6)) * kr * invE;
  float pth  = sqrt(sig0) * kth * invE;

  // Carter constant Q and radial/polar polynomial constants
  float q      = pth * pth + mu0 * mu0 * ((lz * lz) / (s0 * s0) - a2);
  float c2     = a2 - lz * lz - q;
  float lma    = lz - a;
  float kConst = q + lma * lma;
  float a2q    = a2 * q;

  // Initial state in backward Mino time (dlam' = -dlam_fwd > 0) with inverse radius u = 1/r
  float u0   = 1.0 / r0;
  float vu0  = (del0 * pr) / r02;
  float vmu0 = s0 * pth;
  float au0  = u0 * (c2 + u0 * (3.0 * kConst - 2.0 * a2q * u0));
  float amu0 = (c2 - 2.0 * a2 * mu0 * mu0) * mu0;
  float bScale = sqrt(max(lz * lz + abs(q), 1.0));

  KerrRay ray;
  ray.u = u0;
  ray.vu = vu0;
  ray.mu = mu0;
  ray.vmu = vmu0;
  ray.phi = -0.5 * PI;
  ray.au = au0;
  ray.amu = amu0;
  ray.lz = lz;
  ray.q = q;
  ray.c2 = c2;
  ray.kConst = kConst;
  ray.a = a;
  ray.a2 = a2;
  ray.a2q = a2q;
  ray.rPlus = rPlus;
  ray.uCap = uCap;
  ray.uEsc = uEsc;
  ray.bScale = bScale;
  ray.maxU = u0;
  ray.totalSweep = 0.0;
  ray.captured = false;
  return ray;
}

// Advance one symmetric Velocity-Verlet step in Mino time.
// Returns true while active, false once captured or cleanly landed on r_esc = 84M.
// maxDl lets Sub-project B tighten step length inside the volumetric disk without duplicating Kerr math.
bool kerrStepRay(inout KerrRay ray, float maxDl, out KerrStepMid mid) {
  mid = KerrStepMid(1.0 / max(ray.u, 1e-6), ray.mu, ray.phi, 0.0, 1.0);

  if (ray.u >= ray.uCap) {
    ray.captured = true;
    return false;
  }
  if (ray.u <= ray.uEsc && ray.vu < 0.0) {
    return false;
  }

  float r = 1.0 / max(ray.u, 1e-6);
  float dlFar  = min(0.028, 0.20 / ray.bScale);
  float dlNear = max(min(0.14 / ray.bScale, 0.055 * r / (r + 1.0)), 0.005);
  float dl = mix(dlNear, dlFar, smoothstep(14.0, 22.0, r));
  dl = min(dl, maxDl);

  // Pre-step exact truncation onto r_esc = 84M sphere (prevents u <= 0 overshoot)
  bool hitEsc = false;
  if (ray.vu < 0.0 && ray.u + ray.vu * dl <= ray.uEsc) {
    dl = max((ray.u - ray.uEsc) / max(-ray.vu, 1e-6), 1e-4);
    hitEsc = true;
  }

  // Symmetric Velocity-Verlet half-kick, drift, force eval, half-kick
  float vuHalf  = ray.vu  + 0.5 * dl * ray.au;
  float vmuHalf = ray.vmu + 0.5 * dl * ray.amu;
  float uNew    = ray.u   + dl * vuHalf;
  float muNew   = ray.mu  + dl * vmuHalf;

  if (uNew >= ray.uCap) {
    ray.maxU = max(ray.maxU, ray.uCap);
    ray.u = ray.uCap;
    ray.captured = true;
    return false;
  }

  float uSafe = max(uNew, 1e-5);
  float auNew  = uSafe * (ray.c2 + uSafe * (3.0 * ray.kConst - 2.0 * ray.a2q * uSafe));
  float amuNew = (ray.c2 - 2.0 * ray.a2 * muNew * muNew) * muNew;
  float vuNew  = vuHalf  + 0.5 * dl * auNew;
  float vmuNew = vmuHalf + 0.5 * dl * amuNew;

  // Midpoint azimuth integration: frame-dragging + exact analytical pole-crossing term
  float uMid   = 0.5 * (ray.u + uSafe);
  float rMid   = 1.0 / max(uMid, 1e-6);
  float muMid  = 0.5 * (ray.mu + muNew);
  float delMid = max(rMid * rMid - 2.0 * rMid + ray.a2, 1e-4);
  float dphiFrame = -ray.a * (2.0 * rMid - ray.a * ray.lz) / delMid * dl;

  float amuMid = (ray.c2 - 2.0 * ray.a2 * muMid * muMid) * muMid;
  float dphiMid = (ray.lz / max(1.0 - muMid * muMid, 1e-4)) * dl;
  float dphiOrb = dphiMid;
  if (abs(muMid) > 0.55 && (ray.mu * muNew > 0.0) && (muMid * amuMid < -1e-4)) {
    float dphiAnalytic;
    if (abs(ray.lz) < 1e-7) {
      bool flipped = (muMid > 0.0 && ray.vmu > 0.0 && vmuNew <= 0.0) ||
                     (muMid < 0.0 && ray.vmu < 0.0 && vmuNew >= 0.0);
      dphiAnalytic = flipped ? PI : 0.0;
    } else {
      float num = ray.lz * (muNew * ray.vmu - ray.mu * vmuNew);
      float den = ray.lz * ray.lz * ray.mu * muNew + ray.vmu * vmuNew;
      dphiAnalytic = (abs(num) + abs(den) > 1e-12) ? atan(num, den) : 0.0;
    }
    float wPole = smoothstep(0.55, 0.75, abs(muMid));
    dphiOrb = mix(dphiMid, dphiAnalytic, wPole);
  }

  float dphi = dphiFrame - dphiOrb;

  // Continuous 3D angular sweep on unit sphere S^2 (exact across poles, zero step banding)
  float mu0c = clamp(ray.mu, -1.0, 1.0);
  float mu1c = clamp(muNew,  -1.0, 1.0);
  float s0c  = sqrt(max(1.0 - mu0c * mu0c, 0.0));
  float s1c  = sqrt(max(1.0 - mu1c * mu1c, 0.0));
  float dotS = clamp(s0c * s1c * cos(dphi) + mu0c * mu1c, -1.0, 1.0);
  ray.totalSweep += sqrt(max(2.0 - 2.0 * dotS, 0.0));

  float phiMid = ray.phi + 0.5 * dphi;
  ray.phi += dphi;
  ray.u    = uSafe;
  ray.mu   = muNew; // Never clamp ray.mu inside Verlet loop
  ray.vu   = vuNew;
  ray.vmu  = vmuNew;
  ray.au   = auNew;
  ray.amu  = amuNew;
  ray.maxU = max(ray.maxU, uSafe);

  mid = KerrStepMid(rMid, muMid, phiMid, dl, rMid * rMid + ray.a2 * muMid * muMid);

  if (hitEsc || (ray.u <= ray.uEsc && ray.vu < 0.0)) {
    return false;
  }
  return true;
}

// Reconstruct asymptotic unit exit direction in world (x, y, z) from final tangent velocity
vec3 kerrExitDir(in KerrRay ray, float elevRad) {
  float elev = clamp(elevRad, -KERR_ELEV_MAX, KERR_ELEV_MAX);
  float muC  = clamp(ray.mu, -1.0, 1.0);

  // Near poles use exact Kerr identity (vmu^2 + Lz^2*mu^2) = (1 - mu^2)*(Q + a^2*mu^2)
  // to stay immune to O(1e-3) Verlet turning-point overshoot past |mu| = 1.
  float s = sqrt(max(1.0 - muC * muC, 0.0));
  float denomQ = ray.q + ray.a2 * ray.mu * ray.mu;
  if (abs(ray.mu) > 0.90 && denomQ > 1e-6) {
    s = sqrt(max((ray.vmu * ray.vmu + ray.lz * ray.lz * ray.mu * ray.mu) / denomQ, 0.0));
  }
  float sSafe = max(s, 1e-6);

  float vZ   = -ray.vu * muC + ray.u * ray.vmu;
  float vRho = -ray.vu * s   - ray.u * muC * ray.vmu / sSafe;
  float vPhi = -ray.u * ray.lz / sSafe;

  float cPhi = cos(ray.phi);
  float sPhi = sin(ray.phi);
  float vX   = vRho * cPhi - vPhi * sPhi;
  float vY   = vRho * sPhi + vPhi * cPhi;

  // Transform from BH frame (e1, e2, n) back to world (x, y, z)
  // e1 = (1,0,0), e2 = (0, sinE, -cosE), n = (0, cosE, sinE)
  float ce = cos(elev);
  float se = sin(elev);
  vec3 worldV = vec3(vX, vY * se + vZ * ce, -vY * ce + vZ * se);
  float len2 = dot(worldV, worldV);
  return (len2 > 1e-12) ? (worldV * inversesqrt(len2)) : vec3(0.0, 0.0, -1.0);
}

// High-level Sub-project A raytrace entry point (keeps exact RayResult contract)
RayResult traceKerrRay(vec2 screenM, float elevRad, float spinA) {
  KerrRay ray = kerrInitRay(screenM, elevRad, spinA);
  KerrStepMid mid;
  float used = 0.0;

  for (int i = 0; i < KERR_MAX_STEPS; i++) {
    used = float(i + 1);
    if (!kerrStepRay(ray, 1.0, mid)) break;
  }

  // If ray exhausted max steps while still plunging deep inside strong field, treat as captured
  if (!ray.captured && ray.u > 0.25 && ray.vu > 0.0) {
    ray.captured = true;
  }

  vec3 dir = ray.captured ? vec3(0.0, 0.0, -1.0) : kerrExitDir(ray, elevRad);
  float minR = 1.0 / max(ray.maxU, 1e-6);
  return RayResult(ray.captured, dir, minR, used, ray.totalSweep, ray.lz);
}
`;
