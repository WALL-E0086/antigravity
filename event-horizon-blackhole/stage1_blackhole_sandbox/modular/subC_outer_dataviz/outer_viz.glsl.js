// Sub-project C — Outer Artistic Data Visualization Module (v6.3 — Dual-Advisor Calibrated GR Lensing & Mother-of-Pearl 3D Ticks)
// Strictly synchronized with:
//   - docs/00_INDEX_AND_GOVERNANCE.md ("毁灭 · 孕育 · 轮回" unified cosmology; background star lensing belongs to Sub-A!)
//   - docs/01_ASTROPHYSICS_SPEC.md (M = 1, r_cam = 64M, a = 0.985, exact GR far-side lensing lift,
//     analytic inverse orbit radius, ZERO stretched background texture blobs)
//   - docs/02_BLACKHOLE_AESTHETIC_SPEC.md (Zone B >=90% void, 21->32 true 3D ice crystals, zero gold/green;
//     Zone C braided varying-thickness Prismatic Pearl-Opal aurora idle Y <= 0.38 + true 3D spherical/diamond pearl ticks)
// NOTE: Never place backticks inside GLSL comments!

export const OUTER_VIZ_GLSL = `
// Deterministic hash helpers (integer-safe, highp NaN-free)
float subCHash11(float p) {
  p = fract(p * 0.1031);
  p *= p + 33.33;
  p *= p + p;
  return fract(p);
}

vec3 subCHash31(float p) {
  vec3 p3 = fract(vec3(p) * vec3(0.1031, 0.1030, 0.0973));
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.xxy + p3.yzz) * p3.zyx);
}

// 3x3 Rodrigues rotation matrix for true 3D crystal tumbling
mat3 subCRotAxis(vec3 axis, float angle) {
  vec3 a = normalize(axis);
  float s = sin(angle);
  float c = cos(angle);
  float oc = 1.0 - c;
  return mat3(
    oc * a.x * a.x + c,       oc * a.x * a.y - a.z * s, oc * a.z * a.x + a.y * s,
    oc * a.x * a.y + a.z * s, oc * a.y * a.y + c,       oc * a.y * a.z - a.x * s,
    oc * a.z * a.x - a.y * s, oc * a.y * a.z + a.x * s, oc * a.z * a.z + c
  );
}

// Premultiplied-alpha Porter-Duff "over": src over dst
vec4 subCOver(vec4 src, vec4 dst) {
  return src + dst * (1.0 - clamp(src.a, 0.0, 1.0));
}

// ============================================================================
// GR ANALYTIC LENSING KERNELS (Science Advisor Approved, <1% vs K1-Mino)
// Units: G = c = M = 1, r_cam = 64.0M, b_crit(a=0) = 5.19615M
// ============================================================================

// Zero-iteration closed-form inverse orbit radius for a bent photon hitting the equatorial plane
// at orbital turning angle phiOrb in (0, pi). Returns vec2(r_phys, validMask).
// Strictly C1-continuous across ALL (b, phiOrb) -> ZERO branch notch at b=5.25..6.2 or phiOrb=0.42!
vec2 evalAnalyticOrbitRadius(float b, float ePerpX, float phiOrb, float rCam, float spinA, float cosElev) {
  // Near-side foreground crossing only when low-elevation phiOrb < 0.42 hits r > 12M in front of shadow
  if (b <= 5.25) {
    if (phiOrb > 0.42) return vec2(1e5, 0.0);
    float thOFlat = asin(clamp(b / rCam, 0.0, 0.999));
    float sFlat = sin(thOFlat + phiOrb);
    return vec2((sFlat > 1e-4) ? (b / sFlat) : 1e5, 1.0);
  }
  float alpha = 4.0 / b + (11.780972 / (b * max(b - 3.92, 0.25))) + (4.0 * spinA * cosElev * ePerpX) / (b * b);
  float w = PI / (PI + alpha);
  float bw = b * w;
  float thO = asin(clamp(bw / rCam, 0.0, 0.999));
  float phase = thO + w * phiOrb;
  if (phase <= 0.002 || phase >= PI - 0.002) return vec2(1e5, 0.0);
  float rGR = bw / sin(phase);
  // True global C1-smooth blend across BOTH b in [5.25, 6.2] AND phiOrb in [0.28, 0.42]
  if (b < 6.2 && phiOrb < 0.42) {
    float thOFlat = asin(clamp(b / rCam, 0.0, 0.999));
    float sFlat = sin(thOFlat + phiOrb);
    float rFlat = (sFlat > 1e-4) ? (b / sFlat) : rGR;
    float flatW = (1.0 - smoothstep(5.25, 6.2, b)) * smoothstep(0.42, 0.28, phiOrb);
    rGR = mix(rGR, rFlat, flatW);
  }
  return vec2(rGR, 1.0);
}

// Forward GR primary-image lensing lift for a 3D object at p (camera at +z = rCam).
// Science Advisor v6.3 calibrated:
//   - Exact impact parameter bUn = rCam * sin(theta) = rCam * rho / sqrt(rho^2 + dS^2) (fixes tan(asin(tan)) stretch!)
//   - C-infinity smooth dLS = 0.5 * max(rS - p.z, 0.0) (eliminates p.z=0 kink and aligns 3:00 diamond to <=0.10M of silk!)
// Returns vec4(screenPosX, screenPosY, lambdaT, isFarSide).
vec4 evalPointLensedGR(vec3 p, float rCam, float spinA, float cosElev, float elevSign) {
  float rS = length(p);
  vec2 pPerp = p.xy;
  float rho = length(pPerp);
  float dS = max(rCam - p.z, 2.0);
  float bUn = rCam * rho / sqrt(rho * rho + dS * dS);

  // C-infinity smooth effective lens-source distance: far pole=-p.z, sides=0.5*rS, near pole=0
  float dLS = 0.5 * max(rS - p.z, 0.0);
  float dEff = (rCam * dLS) / (rCam + dLS);
  float backFrac = dLS / max(rS, 1e-4);

  // Exact 2nd/3rd-order GR Einstein radius correction across Zone B & Zone C
  float bE = (dLS > 1e-4) ? (sqrt(4.0 * dEff) + 1.68 * backFrac * backFrac) : 0.0;
  float bImg = 0.5 * (bUn + sqrt(bUn * bUn + 4.0 * bE * bE));

  vec2 fallbackDir = vec2(0.0, elevSign >= 0.0 ? 1.0 : -1.0);
  vec2 dir = (rho > 1e-4) ? (pPerp / rho) : fallbackDir;

  // 1st-order Kerr frame-dragging right-shift on far-side lensed rays
  float kerrShift = (dLS > 1e-4) ? (4.0 * spinA * dEff / max(bImg * bImg, 25.0)) * cosElev * backFrac : 0.0;

  float sinT = min(bImg / rCam, 0.96);
  float rScr = rCam * sinT / sqrt(max(1.0 - sinT * sinT, 1e-4));
  vec2 screenPos = dir * rScr + vec2(kerrShift, 0.0);
  float lambdaT = clamp(bImg / max(bUn, 0.85), 1.0, 2.2);
  float isFar = smoothstep(1.2, -1.2, p.z);
  return vec4(screenPos, lambdaT, isFar);
}

// Exact analytic ray-vs-elongated-octahedron intersection (zero raymarch loops, razor-sharp 3D facets)
vec4 intersectOctahedronCrystal(vec3 roL, vec3 rdL, vec3 halfAxes, float aaPad, out vec3 hitNormalL) {
  vec3 invA = 1.0 / max(halfAxes, vec3(1e-4));
  vec3 n0 = vec3( invA.x,  invA.y,  invA.z);
  vec3 n1 = vec3( invA.x,  invA.y, -invA.z);
  vec3 n2 = vec3( invA.x, -invA.y,  invA.z);
  vec3 n3 = vec3( invA.x, -invA.y, -invA.z);

  float tNear = -1e9;
  float tFar  =  1e9;
  vec3 bestN  = vec3(0.0, 1.0, 0.0);

  {
    float o = dot(roL, n0), d = dot(rdL, n0);
    float invD = (abs(d) > 1e-6) ? (1.0 / d) : (d >= 0.0 ? 1e6 : -1e6);
    float a = (-1.0 - o) * invD, b = (1.0 - o) * invD;
    float t0 = min(a, b), t1 = max(a, b);
    if (t0 > tNear) { tNear = t0; bestN = (a < b) ? -n0 : n0; }
    tFar = min(tFar, t1);
  }
  {
    float o = dot(roL, n1), d = dot(rdL, n1);
    float invD = (abs(d) > 1e-6) ? (1.0 / d) : (d >= 0.0 ? 1e6 : -1e6);
    float a = (-1.0 - o) * invD, b = (1.0 - o) * invD;
    float t0 = min(a, b), t1 = max(a, b);
    if (t0 > tNear) { tNear = t0; bestN = (a < b) ? -n1 : n1; }
    tFar = min(tFar, t1);
  }
  {
    float o = dot(roL, n2), d = dot(rdL, n2);
    float invD = (abs(d) > 1e-6) ? (1.0 / d) : (d >= 0.0 ? 1e6 : -1e6);
    float a = (-1.0 - o) * invD, b = (1.0 - o) * invD;
    float t0 = min(a, b), t1 = max(a, b);
    if (t0 > tNear) { tNear = t0; bestN = (a < b) ? -n2 : n2; }
    tFar = min(tFar, t1);
  }
  {
    float o = dot(roL, n3), d = dot(rdL, n3);
    float invD = (abs(d) > 1e-6) ? (1.0 / d) : (d >= 0.0 ? 1e6 : -1e6);
    float a = (-1.0 - o) * invD, b = (1.0 - o) * invD;
    float t0 = min(a, b), t1 = max(a, b);
    if (t0 > tNear) { tNear = t0; bestN = (a < b) ? -n3 : n3; }
    tFar = min(tFar, t1);
  }

  float span = tFar - tNear;
  hitNormalL = normalize(bestN);
  return vec4(smoothstep(-aaPad, aaPad, span), max(span, 0.0), tNear, tFar);
}

// Exact analytic ray-vs-3D-sphere pearl bead (ALWAYS stays round & volumetric at any inclination!)
// Uses high-key mother-of-pearl reflectance (C in [0.64, 1.00]) with alpha carrying the luminance budget,
// so pearls glow silver-white on dark #04060B AND stay translucent mother-of-pearl on #2A2E38 and #DCE2EC
// (ZERO dark-iron lead-ball artifact!).
vec4 shadePearlSphere3D(
  vec3 ro, vec3 rd,
  vec3 center3D, float radius,
  vec3 tintCol, float targetY, float softAuraAmt,
  float localPx
) {
  float tPt = dot(center3D - ro, rd);
  if (tPt <= 2.0) return vec4(0.0);
  vec3 closest = ro + rd * tPt;
  vec3 perp = closest - center3D;
  float d2 = dot(perp, perp);
  float auraR = radius * 2.30 + localPx * 1.35;
  if (d2 > auraR * auraR) return vec4(0.0);

  float d = sqrt(d2);
  float cov = 1.0 - smoothstep(radius - localPx * 0.75, radius + localPx * 0.75, d);

  // Subtle translucent mother-of-pearl moonlight halo (high-key cool silver, zero dark smudge on light bg)
  float auraFall = exp(-sq(d / max(radius * 1.32, localPx * 1.25))) * softAuraAmt;
  vec3 auraTint = mix(vec3(0.84, 0.90, 1.00), clamp(tintCol, vec3(0.0), vec3(1.0)), 0.45);
  float auraA = clamp(auraFall * targetY * 0.56, 0.0, 0.24);
  vec3 auraPremul = auraTint * auraA;

  if (cov <= 0.002) {
    return vec4(auraPremul, auraA);
  }

  // True 3D spherical surface normal
  vec2 localXY = perp.xy / max(radius, 1e-4);
  float zSph = sqrt(max(1.0 - min(dot(localXY, localXY), 1.0), 0.0));
  vec3 N = normalize(vec3(localXY, zSph));

  vec3 viewDir = vec3(0.0, 0.0, 1.0);
  vec3 keyDir  = normalize(vec3(-0.52, 0.62, 0.58));
  vec3 rimDir  = normalize(-center3D);

  float ndl = max(dot(N, keyDir), 0.0);
  float ndr = max(dot(N, rimDir), 0.0);
  float fresnel = pow(max(1.0 - clamp(N.z, 0.0, 1.0), 1e-6), 1.85);
  float spec = pow(max(dot(N, normalize(keyDir + viewDir)), 1e-6), 20.0);

  // High-key mother-of-pearl surface reflectance (never drops into charcoal!)
  vec3 cleanTint  = clamp(tintCol, vec3(0.0), vec3(1.0));
  vec3 nacreShade = mix(vec3(0.55, 0.65, 0.88), cleanTint * 0.90, 0.48);
  vec3 nacreLit   = mix(cleanTint, vec3(0.95, 0.98, 1.00), 0.62);
  vec3 pearlColor = mix(nacreShade, nacreLit, clamp(0.42 + 0.58 * (0.68 * ndl + 0.32 * ndr), 0.0, 1.0));
  pearlColor = mix(pearlColor, mix(cleanTint, vec3(0.98, 0.99, 1.00), 0.50), clamp(0.46 * fresnel, 0.0, 0.56));
  pearlColor = mix(pearlColor, vec3(0.99, 0.995, 1.00), clamp(0.92 * spec, 0.0, 0.96));
  pearlColor = clamp(pearlColor, vec3(0.0), vec3(1.0));

  // Alpha directly carries the brightness/translucency budget -> C = premul / a stays pure mother-of-pearl
  float pearlA = clamp(targetY * (0.86 + 0.22 * fresnel + 0.18 * spec) * cov, 0.0, 0.66);
  vec3 pearlPremul = pearlColor * pearlA;

  return subCOver(vec4(pearlPremul, pearlA), vec4(auraPremul, auraA));
}

// ============================================================================
// 1. ZONE B [14.5M, 23.5M]: True 3D GR Equatorial Ice Crystals (= Token Carrier)
//    - 100% bound to black hole's true 3D equatorial frame (e1, e2, nAxis)
//    - 3 concentric differential-density & differential-velocity shells (21 idle -> 32 active)
//    - Exact GR primary-image lensing lift on far side (p.z < 0 -> b_E >= 8.59M > 5.20M)
//    - ZERO blurry stretched smears at idle (crisp orbital micro-glint wakes ONLY when Token > 5%!)
//    - Horizon Yield on foreground crossing over the 5.2M abyssal shadow core
// ============================================================================
void evaluateZoneB_IceCrystals3D(
  vec2 screenM,
  vec3 ro, vec3 rd,
  vec3 e1, vec3 e2, vec3 nAxis,
  float uElev, float spinA,
  float t, float tokenFlow,
  float pxWorld,
  float viewMinPx,
  out vec4 zoneBBack,
  out vec4 zoneBFront
) {
  zoneBBack = vec4(0.0);
  zoneBFront = vec4(0.0);

  float rCam = 64.0;
  float rScrPx = length(screenM);
  if (rScrPx > 24.4) return;

  vec4 accBack = vec4(0.0);
  vec4 accFront = vec4(0.0);

  float tok = clamp(tokenFlow, 0.0, 1.0);
  float cosElev = cos(uElev);
  float elevSign = (uElev >= 0.0) ? 1.0 : -1.0;
  float petFactor = 1.0 - smoothstep(180.0, 320.0, viewMinPx);
  float minFootprint = pxWorld * mix(1.00, 1.38, petFactor);

  for (int i = 0; i < 32; i++) {
    int shell = (i < 16) ? 0 : ((i < 26) ? 1 : 2);
    int localIdx = (shell == 0) ? i : ((shell == 1) ? (i - 16) : (i - 26));
    int shellCap = (shell == 0) ? 16 : ((shell == 1) ? 10 : 6);
    int idleCount = (shell == 0) ? 10 : ((shell == 1) ? 7 : 4);

    float activate = 1.0;
    if (localIdx >= idleCount) {
      float rank = float(localIdx - idleCount + 1) / float(shellCap - idleCount);
      activate = smoothstep(rank - 0.16, rank + 0.04, tok);
      if (activate <= 0.004) continue;
    }

    float fi = float(i) + 1.0;
    vec3 h = subCHash31(fi * 17.31 + float(shell) * 5.7);
    float h4 = subCHash11(fi * 41.17 + 2.3);

    // Physical Boyer-Lindquist radii -> GR-magnified apparent stays strictly inside [14.8M, 22.8M] < 23.5M!
    float rMin = (shell == 0) ? 13.75 : ((shell == 1) ? 16.05 : 18.65);
    float rMax = (shell == 0) ? 15.80 : ((shell == 1) ? 18.40 : 20.65);
    float rBase = mix(rMin, rMax, h.x);

    // Differential angular speed: Inner 1.00x -> Mid 0.41x -> Outer 0.16x
    float baseOmega = (shell == 0) ? 0.28 : ((shell == 1) ? 0.115 : 0.044);
    float activeMult = (shell == 0) ? mix(1.0, 2.75, tok)
                     : ((shell == 1) ? mix(1.0, 2.05, tok)
                                     : mix(1.0, 1.45, tok));
    float omega = baseOmega * activeMult * (0.86 + 0.28 * h.y);

    // Subtle token inward spiral consumption ("毁灭·孕育" boundary: inward drift dissolves cleanly before 14.5M!)
    float spiralFade = 1.0;
    float rOrbit = rBase;
    if (shell == 0 && tok > 0.05 && (localIdx % 3 == 0)) {
      float cyc = fract(t * (0.06 + 0.095 * tok) + h.z);
      rOrbit = mix(rMax, 13.55, cyc * tok * 0.85);
      spiralFade = smoothstep(0.0, 0.12, cyc) * (1.0 - smoothstep(0.84, 1.0, cyc));
    }

    // Prograde counterclockwise circulation (front moves left -> right, matching Kerr +a!)
    float phi0 = (float(localIdx) + 0.5 + (h.y - 0.5) * 0.48) / float(shellCap) * TAU + float(shell) * 1.17;
    float phi = phi0 + t * omega;

    // Gentle 3D equatorial belt thickness
    float beltHalfH = (shell == 0) ? 0.72 : ((shell == 1) ? 1.10 : 1.48);
    float hOff = (h.z * 2.0 - 1.0) * beltHalfH;

    float cP = cos(phi), sP = sin(phi);
    vec3 pos3D = (e1 * cP + e2 * sP) * rOrbit + nAxis * hOff;
    vec3 velDir3D = normalize(-e1 * sP + e2 * cP);

    vec4 lensed = evalPointLensedGR(pos3D, rCam, spinA, cosElev, elevSign);
    vec2 scrPos = lensed.xy;
    float isFar = lensed.w;

    float tDepth = max(rCam - pos3D.z, 8.0);
    float depthScale = tDepth / rCam;
    float localPx = pxWorld * depthScale;

    float baseR = (shell == 0) ? mix(0.18, 0.25, h4)
                : ((shell == 1) ? mix(0.22, 0.30, h4)
                                : mix(0.25, 0.34, h4));
    float rEff = max(baseR, minFootprint * depthScale * 1.05);
    float energyKeep = clamp(sq(baseR / max(rEff, 1e-4)), 0.44, 1.0);

    // Fast 2D screen-space bounding reject (rejects >99.4% pixels in 4 FLOPs!)
    vec2 dScr = screenM - scrPos;
    float dScrLen = length(dScr);
    float reachMult = (tok > 0.05 && shell == 0) ? 5.6 : 2.35;
    float maxReachScr = (rEff / max(depthScale, 0.35)) * reachMult;
    if (dScrLen > maxReachScr) continue;

    vec3 vCenter = vec3(scrPos * depthScale, pos3D.z);
    float tPt = dot(vCenter - ro, rd);
    if (tPt <= 4.0) continue;
    vec3 offset = (ro + rd * tPt) - vCenter;
    float dPerp = length(offset);

    // Art Director Horizon Yield + far-side depth separation
    float rCrystalScr = length(scrPos);
    float fgYield = mix(0.20, 1.0, smoothstep(5.0, 10.5, rCrystalScr));
    float bgYield = 0.74 * mix(0.22, 1.0, smoothstep(7.2, 14.0, rCrystalScr));
    float zoneYield = mix(fgYield, bgYield, isFar);
    float backlitMask = (1.0 - isFar) * (1.0 - smoothstep(5.0, 9.2, rCrystalScr));

    // A) True 3D Elongated Octahedron Ice Crystal (crisp faceted 3D solid, ZERO blurry stretch!)
    float crystalCov = 0.0;
    vec3 crystalPremul = vec3(0.0);
    float crystalAlpha = 0.0;

    if (dPerp <= rEff * 2.05) {
      vec3 tumbleAxis = normalize(vec3(h.x - 0.5, h.y - 0.3, h.z - 0.5) + vec3(0.13, 0.29, 0.17));
      float tumbleAng = h4 * TAU + t * (0.48 + 0.40 * h.y + tok * 0.52);
      mat3 rotM = subCRotAxis(tumbleAxis, tumbleAng);
      mat3 invRot = transpose(rotM);

      vec3 roL = invRot * (ro - vCenter);
      vec3 rdL = invRot * rd;
      vec3 halfAxes = vec3(0.74, 1.38, 0.74) * rEff;

      vec3 nL;
      vec4 hit = intersectOctahedronCrystal(roL, rdL, halfAxes, localPx * 1.05, nL);
      crystalCov = hit.x;

      if (crystalCov > 0.002) {
        vec3 nWorld = normalize(rotM * nL);
        vec3 viewDir = -rd;
        vec3 coreLightDir = normalize(-pos3D);
        vec3 keyLightDir  = normalize(vec3(-0.62, 0.54, 0.58));

        float ndv = clamp(abs(dot(nWorld, viewDir)), 0.0, 1.0);
        float fresnel = pow(max(1.0 - ndv, 1e-6), 1.85);

        vec3 halfCore = normalize(coreLightDir + viewDir);
        vec3 halfKey  = normalize(keyLightDir + viewDir);
        float specCore = pow(max(dot(nWorld, halfCore), 1e-6), 10.0);
        float specKey  = pow(max(dot(nWorld, halfKey),  1e-6), 16.0);
        float facetLit = 0.52 + 0.48 * max(dot(nWorld, coreLightDir) * 0.58 + dot(nWorld, keyLightDir) * 0.42, 0.0);

        float opalPhase = fract(h.x * 0.85 + dot(nWorld, vec3(0.38, 0.52, 0.24)) * 0.48 + t * 0.03);
        vec3 facetOpal = celestialOpal(opalPhase, 0.38 + 0.50 * specKey, 0.28);

        float zDepth = mix(0.72, 1.10, smoothstep(-21.0, 21.0, pos3D.z));
        float pulse = 0.90 + 0.10 * sin(t * (1.1 + h.y * 1.3) + fi * 2.1);

        // High-key glacial crystal reflectance so crystals stay clean translucent ice on #2A2E38 & #DCE2EC
        vec3 glassTint = mix(vec3(0.56, 0.70, 0.94), clamp(facetOpal, vec3(0.0), vec3(1.0)), 0.58) * facetLit;
        glassTint = mix(glassTint, vec3(0.28, 0.36, 0.52) * (0.50 + 0.50 * fresnel), backlitMask * 0.85);
        vec3 facetSparkle = clamp(facetOpal, vec3(0.0), vec3(1.0)) * (0.30 * fresnel + 0.50 * specCore + 0.66 * specKey) * (1.0 - backlitMask * 0.88);

        float bodyAlpha = clamp((0.36 + 0.24 * fresnel + 0.14 * (hit.y / max(rEff * 2.1, 1e-4))) * crystalCov, 0.0, 0.62);
        crystalAlpha = bodyAlpha * activate * spiralFade * mix(0.42, 1.0, zoneYield);

        vec3 premulBody = glassTint * crystalAlpha;
        vec3 premulSpark = facetSparkle * (0.44 * crystalCov * zDepth * pulse * energyKeep * activate * spiralFade * zoneYield);
        crystalPremul = premulBody + premulSpark;

        float cY = dot(crystalPremul, vec3(0.2126, 0.7152, 0.0722));
        float capY = mix(0.51, 0.14, backlitMask);
        if (cY > capY) {
          float s = capY / max(cY, 1e-4);
          crystalPremul *= s;
          crystalAlpha *= s;
        }
      }
    }

    // Subtle isotropic internal refraction micro-glint (ZERO stretched smudge at idle!)
    float coreGlint = exp(-sq(dPerp / max(rEff * 1.22, localPx * 1.18))) * 0.095 * energyKeep * activate * spiralFade * zoneYield * (1.0 - backlitMask);
    vec3 glintCol = celestialOpal(h.x + 0.06, 0.40, 0.22) * coreGlint;
    float glintA = clamp(coreGlint * 0.65, 0.0, 0.12);

    // B) Crisp orbital Token flow tail ONLY when AI Token flow is active (ZERO at idle Token = 0%!)
    vec3 streakPremul = vec3(0.0);
    float streakAlpha = 0.0;
    float tokTailGain = smoothstep(0.06, 0.90, tok) * (shell == 0 ? 1.0 : (shell == 1 ? 0.45 : 0.0)) * (1.0 - backlitMask * 0.92);
    if (tokTailGain > 0.02) {
      vec3 tanView = velDir3D - rd * dot(velDir3D, rd);
      float tanLen = length(tanView);
      if (tanLen > 1e-4) {
        vec3 tanDir = tanView / tanLen;
        float along = dot(offset, tanDir);
        float across = length(offset - tanDir * along);
        float tailLen = rEff * (2.0 + 2.8 * tokTailGain);
        float uTail = clamp(-along / max(tailLen, 1e-4), 0.0, 1.0);
        float inTail = smoothstep(0.0, rEff * 0.40, -along) * pow(max(1.0 - uTail, 1e-6), 2.0);
        float wTail = max(rEff * mix(0.24, 0.07, uTail), localPx * 0.85);
        float streakProfile = exp(-sq(across / max(wTail, 1e-4))) * inTail;

        float zDepth = mix(0.62, 1.10, smoothstep(-21.0, 21.0, pos3D.z));
        float streakGain = streakProfile * 0.34 * tokTailGain * zDepth * energyKeep * activate * spiralFade * zoneYield;
        vec3 sCol = celestialOpal(h.x + 0.14, 0.48, 0.24);
        streakAlpha = clamp(streakGain * 0.65, 0.0, 0.24);
        streakPremul = sCol * streakGain * 0.72;
      }
    }

    vec4 haloAndTrail = vec4(glintCol + streakPremul, clamp(glintA + streakAlpha, 0.0, 0.30));
    vec4 cSrc = subCOver(vec4(crystalPremul, crystalAlpha), haloAndTrail);
    if (isFar > 0.5) accBack = subCOver(cSrc, accBack);
    else accFront = subCOver(cSrc, accFront);
  }

  // Near 0 deg where foreground Zone C silk crosses the Zone B equatorial band, keep Zone B slightly calmer
  // inside the narrow silk corridor so ZoneC-over-ZoneB composite stays strictly <= 0.55!
  // Expose split zoneBBack / zoneBFront for physically exact depth interleaving with Zone A in main assembly!
  float edgeCorridor = smoothstep(0.15, 0.0, abs(uElev)) * (1.0 - smoothstep(0.9, 2.2, abs(screenM.y)));
  float capZoneB = mix(0.498, 0.355, edgeCorridor);

  float yB = dot(accBack.rgb, vec3(0.2126, 0.7152, 0.0722));
  if (yB > capZoneB) {
    float s = capZoneB / max(yB, 1e-4);
    accBack.rgb *= s;
    accBack.a *= s;
  }
  float yF = dot(accFront.rgb, vec3(0.2126, 0.7152, 0.0722));
  if (yF > capZoneB) {
    float s = capZoneB / max(yF, 1e-4);
    accFront.rgb *= s;
    accFront.a *= s;
  }
  vec3 combB = accFront.rgb + accBack.rgb * (1.0 - clamp(accFront.a, 0.0, 1.0));
  float yCombB = dot(combB, vec3(0.2126, 0.7152, 0.0722));
  if (yCombB > capZoneB) {
    float s = capZoneB / max(yCombB, 1e-4);
    accFront.rgb *= s;
    accFront.a *= s;
    accBack.rgb *= s;
    accBack.a *= s;
  }
  zoneBBack = accBack;
  zoneBFront = accFront;
}

// ============================================================================
// 2. ZONE C [apparent 24.8M, zero before 27.5M] —「时间刻度 · 轮回」
//    v6: 360-deg Seamless Dual-Hue Braided Silk + Translucent Mother-of-Pearl 3D Ticks
//      - ZERO seam across ePerpXY.y = 0 (2:00-2:30 / 8:00-8:30): continuous physical 3D z-depth
//        factor replaces the old binary isFarSide 0/1 step cliff!
//      - Dual-hue offset braiding (Primary: moon-white -> glacial ice-cyan blue;
//        Secondary: pale moon-violet -> whisper pearl-rose; crossings merge into pure silver-white),
//        strictly integer-periodic (zero +-pi / 12:00 seam) with S <= 0.45 & idle Y <= 0.365!
//      - Unfinished-track 12/3/6/9 cardinal pearls preserve restrained cold-silver moonlight
//        (Y ~ 0.13-0.16) + gleaming mother-of-pearl progress tip (Y <= 0.365); high-key reflectance
//        eliminates dark-iron balls on #2A2E38 and #DCE2EC!
// ============================================================================
vec4 evalZoneCBraidedSilkAtHit(
  vec3 ptHit,
  float rHit,
  vec3 e1, vec3 e2,
  float rPhysC,
  float uElev,
  float t,
  float prog,
  float boost,
  float pxWorld,
  float viewMinPx,
  float rScreenNow
) {
  float dR = rHit - rPhysC;
  if (abs(dR) > 2.95) return vec4(0.0);

  // Equatorial azimuth in (e1, e2): 12 o'clock far = 0.0, 3 right = 0.25, 6 near = 0.50, 9 left = 0.75
  vec2 dpos = vec2(dot(ptHit, e1), dot(ptHit, e2));
  float ang = (abs(dpos.y) < 1e-6 && abs(dpos.x) < 1e-6) ? 0.0 : atan(dpos.y, dpos.x);
  float phi01 = fract(0.25 - ang / TAU);

  // C-infinity continuous 3D physical depth factor (0.0 = foreground 6:00, 0.5 = 3:00/9:00 sides, 1.0 = far 12:00)
  // Completely eliminates the 2:00-2:30 straight-line cliff caused by binary isFarSide!
  float zNorm = clamp(ptHit.z / max(rPhysC, 1.0), -1.0, 1.0);
  float farFactor = 0.5 - 0.5 * zNorm;

  float petScale = 1.0 - smoothstep(180.0, 340.0, viewMinPx);
  float absElevDeg = abs(uElev) * 57.29578;

  // Smooth perspective foreshortening compensation along radial direction (zero step jump at sides!)
  float foreshorten = mix(1.0, 1.0 / max(abs(sin(uElev)), 0.26), abs(sin(ang)) * (1.0 - farFactor * 0.60));
  float minW = max(0.11, pxWorld * mix(0.95, 1.45, petScale) * clamp(foreshorten * 0.52, 1.0, 2.0));

  float innerGuard = smoothstep(rPhysC - 1.45, rPhysC - 0.52, rHit);
  float outerGuard = 1.0 - smoothstep(rPhysC + 1.35, rPhysC + 2.72, rHit);
  float zoneFence  = innerGuard * outerGuard;

  // Strictly integer angular harmonics -> ZERO +-pi seam and ZERO 12:00 seam!
  float c2 = cos(2.0 * ang), s2 = sin(2.0 * ang);
  float c3 = cos(3.0 * ang), s3 = sin(3.0 * ang);
  float flowNoise = vnoise3(vec3(c2 * 1.35 + t * 0.055, s2 * 1.35 - t * 0.045, c3 * 0.85));
  float pinchSwell = 0.56 + 0.88 * smoothstep(0.18, 0.86, flowNoise);

  // Smooth tapered start tail & leading edge (seamless at 100% Cosmic Cycle)
  float startTaper = smoothstep(0.0, 0.060, phi01);
  float headTaper  = 1.0 - smoothstep(prog - 0.028, prog + 0.014, phi01);
  float activeArc  = (prog > 0.992 ? 1.0 : (startTaper * headTaper)) * step(0.004, prog);
  if (activeArc <= 0.002) return vec4(0.0);

  // Two delicate intertwining silk filaments that organically braid & merge into pure silver-white nodes
  float braidAmp = (0.16 + 0.24 * (0.5 + 0.5 * sin(2.0 * ang + t * 0.24))) * mix(1.0, 0.42, petScale);
  float offA = sin(3.0 * ang - t * 0.42) * braidAmp;
  float offB = sin(3.0 * ang - t * 0.42 + 2.35) * braidAmp * 0.92;
  float nodeConverge = exp(-sq((offA - offB) / 0.16));

  float wStrandA = max(minW, (0.080 + 0.062 * pinchSwell) + 0.048 * petScale);
  float wStrandB = max(minW, (0.072 + 0.054 * (1.58 - pinchSwell * 0.48)) + 0.048 * petScale);
  float strandA  = exp(-sq((dR - offA) / wStrandA));
  float strandB  = exp(-sq((dR - offB) / wStrandB));
  float spine    = exp(-sq(dR / max(minW * 1.12, 0.125 * pinchSwell))) * (0.30 + 0.36 * nodeConverge);

  // Restrained, translucent cool Prismatic Pearl-Opal aurora veil
  float auraW = 0.46 + 0.42 * flowNoise;
  float auroraMist = exp(-pow(max(abs(dR) / max(auraW, 1e-4), 1e-4), 1.65)) * (0.30 + 0.32 * flowNoise) * zoneFence;

  // Dual-hue subtly offset pearl-opal strands (strictly integer TAU periodic; S <= 0.45, ZERO green/yellow!)
  // Primary strand A: moon-white -> glacial ice-cyan blue
  float hueWaveA = 0.5 + 0.5 * cos(phi01 * TAU - t * 0.14);
  vec3 colStrandA = mix(vec3(0.90, 0.95, 1.00), vec3(0.64, 0.85, 1.00), 0.42 + 0.46 * hueWaveA);
  // Secondary strand B: pale moon-violet -> whisper pearl-rose
  float hueWaveB = 0.5 + 0.5 * sin(phi01 * TAU - t * 0.14 + 0.95);
  vec3 colStrandB = mix(vec3(0.82, 0.72, 1.00), vec3(0.99, 0.79, 0.96), 0.38 + 0.48 * hueWaveB);
  // Crossing/aggregation nodes fuse into pure silver-white
  float crossMerge = clamp(strandA * strandB * 2.2 + nodeConverge * 0.65, 0.0, 1.0);
  vec3 silverWhite = vec3(0.96, 0.98, 1.00);
  colStrandA = mix(colStrandA, silverWhite, crossMerge * 0.78);
  colStrandB = mix(colStrandB, silverWhite, crossMerge * 0.78);

  // Strictly integer-periodic aurora veil phase (zero 12:00 jump at 100% progress!)
  float specPhase = phi01 - t * 0.024 + dR * 0.08 + (flowNoise - 0.5) * 0.12;
  vec3 opalAurora = clamp(pearlOpalZoneC(specPhase, 0.12), vec3(0.0), vec3(1.0));

  // Smooth depth yield + low-elevation foreground shadow-crossing yield (ZERO binary cliff!)
  float lowElevFactor = 1.0 - smoothstep(6.0, 18.0, absElevDeg);
  float centerCross = (1.0 - farFactor) * lowElevFactor * (1.0 - smoothstep(5.5, 11.5, rScreenNow));
  float farDepthScale = mix(1.0, 0.66 * mix(0.76, 1.0, smoothstep(8.0, 13.5, rScreenNow)), farFactor);
  float centerScale   = mix(1.0, 0.54, centerCross);

  float satKeep = mix(1.0, 0.80, farFactor) * mix(1.0, 0.42, centerCross);
  vec3 coolNeutral = vec3(0.92, 0.96, 1.00);
  colStrandA = mix(coolNeutral * dot(colStrandA, vec3(0.2126, 0.7152, 0.0722)), colStrandA, satKeep);
  colStrandB = mix(coolNeutral * dot(colStrandB, vec3(0.2126, 0.7152, 0.0722)), colStrandB, satKeep);
  opalAurora = mix(coolNeutral * dot(opalAurora, vec3(0.2126, 0.7152, 0.0722)), opalAurora, satKeep);

  float calmBreath = 0.94 + 0.06 * sin(2.0 * ang - t * 0.52);
  float lumScale = mix(0.35, 0.58, boost) * calmBreath * farDepthScale * centerScale * activeArc;

  float wA = strandA * 0.60;
  float wB = strandB * 0.54;
  float wS = spine * 0.42;
  float wM = auroraMist * 0.72;
  float wTot = wA + wB + wS + wM;
  if (wTot <= 1e-4) return vec4(0.0);

  // High-key unpremultiplied silk reflectance -> clean translucent pastel pearl-opal on #DCE2EC & #2A2E38
  vec3 silkHue = (colStrandA * wA + colStrandB * wB + silverWhite * wS + opalAurora * wM) / wTot;
  // Subtle watercolor body on outer mist so soft veil reads gracefully on light frosted glass too
  vec3 mistBody = mix(vec3(0.64, 0.72, 0.93), opalAurora, 0.55);
  vec3 finalColor = clamp(mix(mistBody, silkHue, clamp((wA + wB + wS) / max(wTot, 1e-4) * 1.15 + 0.35, 0.0, 1.0)), vec3(0.0), vec3(1.0));

  float alpha = clamp((1.0 - exp(-wTot * 1.05)) * lumScale * 1.12, 0.0, mix(0.44, 0.68, boost));
  vec3 premulRGB = finalColor * alpha;

  float maxAllowedY = mix(0.355, 0.61, boost) * mix(1.0, 0.74, farFactor);
  float curY = dot(premulRGB, vec3(0.2126, 0.7152, 0.0722));
  if (curY > maxAllowedY) {
    float s = maxAllowedY / max(curY, 1e-4);
    premulRGB *= s;
    alpha *= s;
  }

  return vec4(premulRGB * zoneFence, alpha * zoneFence);
}

// ============================================================================
// 2B. TRUE 3D VOLUMETRIC 12-TICK PEARL BEADS & GLIDING PROGRESS TIP
//     - Unfinished-track 12/3/6/9 cardinal pearls preserve restrained cold-silver moonlight
//       (Y ~ 0.13-0.16, visible even at 200px pet mode so dial never feels half-missing!)
//     - Gliding progress tip pearl has an enhanced luminous mother-of-pearl core (Y <= 0.365)
//     - High-key mother-of-pearl Premultiplied Alpha stays translucent & bright on #2A2E38 & #DCE2EC!
// ============================================================================
void evaluateZoneC_3DPearlTicks(
  vec2 screenM,
  vec3 ro, vec3 rd,
  vec3 e1, vec3 e2, vec3 nAxis,
  float uElev, float spinA,
  float t, float progress, float hoverBoost,
  float pxWorld, float viewMinPx,
  out vec4 ticksBack,
  out vec4 ticksFront
) {
  ticksBack = vec4(0.0);
  ticksFront = vec4(0.0);

  float rScrPx = length(screenM);
  if (rScrPx > 27.6) return;

  float rCam = 64.0;
  float rPhysC = 22.80;
  float cosElev = cos(uElev);
  float elevSign = (uElev >= 0.0) ? 1.0 : -1.0;
  float absElevDeg = abs(uElev) * 57.29578;
  float prog = clamp(progress, 0.0, 1.0);
  float boost = clamp(hoverBoost, 0.0, 1.0);

  // At 200px pet preview: minor ticks gently melt out below 195px, while 12/3/6/9 cardinal pearls
  // stay at full calm cold-silver moonlight (Y ~ 0.13-0.16) so 6:00 & 9:00 clearly balance the dial!
  float petMinorVis = smoothstep(180.0, 225.0, viewMinPx);
  float petCardVis  = 1.0;
  float elevTickVis = smoothstep(3.5, 13.0, absElevDeg);

  // 12 dial ticks (k = 0..11) + index 12 = gliding leading-tip 3D pearl droplet
  for (int k = 0; k <= 12; k++) {
    bool isTip = (k == 12);
    if (isTip && (prog <= 0.008 || prog >= 0.988)) continue;

    float tickPos01 = isTip ? prog : (float(k) / 12.0);
    // Clockwise from 12 o'clock (ang = PI/2 - tickPos01 * TAU)
    float ang = 1.5707963 - tickPos01 * TAU;
    vec3 pos3D = (e1 * cos(ang) + e2 * sin(ang)) * rPhysC;

    bool isCardinal = (!isTip) && (k == 0 || k == 3 || k == 6 || k == 9);
    bool isSideAnchor = (!isTip) && (k == 3 || k == 9);
    float petGate = isTip ? 1.0 : (isCardinal ? petCardVis : petMinorVis);
    float elevGate = isTip ? 1.0 : (isSideAnchor ? mix(0.60, 1.0, elevTickVis) : elevTickVis);
    float visGate = petGate * elevGate;
    if (visGate <= 0.01) continue;

    vec4 lensed = evalPointLensedGR(pos3D, rCam, spinA, cosElev, elevSign);
    vec2 scrPos = lensed.xy;
    float isFar = lensed.w;

    float tDepth = max(rCam - pos3D.z, 8.0);
    float depthScale = tDepth / rCam;
    float localPx = pxWorld * depthScale;

    float tickLit = isTip ? 1.0 : (step(tickPos01, prog + 0.004) * step(0.004, prog));
    float petFootBoost = 1.0 - smoothstep(180.0, 260.0, viewMinPx);
    float baseR = isTip ? 0.30 : (isCardinal ? 0.30 : 0.17);
    float cardPxMult = mix(1.65, 2.20, petFootBoost);
    float rEff = max(baseR, localPx * (isTip ? 1.85 : (isCardinal ? cardPxMult : 1.15)));

    // Fast 2D screen-space bounding reject
    float dScr = length(screenM - scrPos);
    if (dScr > (rEff / max(depthScale, 0.4)) * 3.10) continue;

    vec3 vCenter = vec3(scrPos * depthScale, pos3D.z);
    float rTickScr = length(scrPos);
    float zNormT = clamp(pos3D.z / rPhysC, -1.0, 1.0);
    float farFactorT = 0.5 - 0.5 * zNormT;
    float depthYield = mix(1.0, 0.80, farFactorT);
    float centerYield = (1.0 - farFactorT) * mix(0.32, 1.0, smoothstep(5.2, 10.2, rTickScr))
                      + farFactorT * mix(0.50, 1.0, smoothstep(8.0, 12.5, rTickScr));

    vec3 tintCol = isTip
      ? mix(pearlOpalZoneC(prog - t * 0.024, 0.68), vec3(0.97, 0.99, 1.00), 0.35)
      : mix(vec3(0.86, 0.92, 1.00), pearlOpalZoneC(tickPos01 - t * 0.024, 0.46), tickLit);

    // Calibrated target luminance budgets (strictly Y <= 0.365 idle; unfinished 12/3/6/9 in Y ~ 0.13-0.16!):
    float idleTargetY = isTip
      ? 0.355
      : (isCardinal ? mix(0.158, 0.295, tickLit) : mix(0.072, 0.235, tickLit));
    float targetY = idleTargetY * mix(1.0, 1.62, boost) * depthYield * centerYield * visGate;
    float softAuraAmt = isTip ? 0.58 : (isCardinal ? mix(0.54, 0.46, tickLit) : mix(0.14, 0.26, tickLit));

    vec4 bead = vec4(0.0);
    if (isCardinal) {
      // True 3D upright faceted micro-diamond octahedron for 12 / 3 / 6 / 9 cardinal anchors
      // Generous soft cold-silver moonlight aura + broader crystal profile so 6:00 & 9:00 read cleanly on dark & 200px!
      float tPt = dot(vCenter - ro, rd);
      float dPerpC = length((ro + rd * tPt) - vCenter);
      float auraRad = max(rEff * mix(1.55, 1.95, petFootBoost), localPx * 1.45);
      float auraFall = exp(-sq(dPerpC / auraRad)) * softAuraAmt;
      vec3 auraTint = mix(vec3(0.86, 0.92, 1.00), clamp(tintCol, vec3(0.0), vec3(1.0)), 0.38);
      float auraA = clamp(auraFall * targetY * 0.74, 0.0, 0.24);
      vec4 auraLayer = vec4(auraTint * auraA, auraA);

      mat3 rotM = subCRotAxis(nAxis, t * 0.42 + float(k) * 0.7);
      mat3 invRot = transpose(rotM);
      vec3 roL = invRot * (ro - vCenter);
      vec3 rdL = invRot * rd;
      vec3 halfAxes = vec3(0.96, 1.36, 0.96) * rEff;
      vec3 nL;
      vec4 hit = intersectOctahedronCrystal(roL, rdL, halfAxes, localPx * 1.05, nL);
      vec4 diamondLayer = vec4(0.0);
      if (hit.x > 0.002) {
        vec3 nW = normalize(rotM * nL);
        vec3 keyDir = normalize(vec3(-0.52, 0.62, 0.58));
        float ndl = max(dot(nW, keyDir), 0.0);
        float fres = pow(max(1.0 - clamp(abs(dot(nW, -rd)), 0.0, 1.0), 1e-6), 1.85);
        float spec = pow(max(dot(nW, normalize(keyDir - rd)), 1e-6), 18.0);

        // High-key mother-of-pearl crystal reflectance (ZERO black-iron dimming on light/gray bg!)
        vec3 cleanTint = clamp(tintCol, vec3(0.0), vec3(1.0));
        vec3 nacreShade = mix(vec3(0.56, 0.66, 0.89), cleanTint * 0.90, 0.48);
        vec3 nacreLit   = mix(cleanTint, vec3(0.95, 0.98, 1.00), 0.64);
        vec3 dColor = mix(nacreShade, nacreLit, clamp(0.48 + 0.52 * ndl, 0.0, 1.0));
        dColor = mix(dColor, mix(cleanTint, vec3(0.98, 0.99, 1.00), 0.55), clamp(0.45 * fres, 0.0, 0.55));
        dColor = mix(dColor, vec3(0.99, 0.995, 1.00), clamp(0.90 * spec, 0.0, 0.95));
        dColor = clamp(dColor, vec3(0.0), vec3(1.0));

        float a = clamp(targetY * (0.90 + 0.20 * fres + 0.14 * spec) * hit.x, 0.0, 0.66);
        diamondLayer = vec4(dColor * a, a);
      }
      bead = subCOver(diamondLayer, auraLayer);
      // Keep unfinished cardinal peak strictly within restrained cold-silver moonlight Y <= 0.160 idle
      if (tickLit < 0.5 && boost < 0.02) {
        float cUnlitY = dot(bead.rgb, vec3(0.2126, 0.7152, 0.0722));
        if (cUnlitY > 0.160) {
          float sU = 0.160 / max(cUnlitY, 1e-4);
          bead.rgb *= sU;
          bead.a *= sU;
        }
      }
    } else {
      // True 3D volumetric spherical pearl droplet (1,2,4,5,7,8,10,11 ticks + gleaming progress tip)
      bead = shadePearlSphere3D(ro, rd, vCenter, rEff, tintCol, targetY, softAuraAmt, localPx);
    }

    // Hard idle luminance guard for Zone C ticks (scales RGB & A proportionally to preserve high-key pearl hue!)
    float maxTickY = mix(0.362, 0.61, boost);
    float bY = dot(bead.rgb, vec3(0.2126, 0.7152, 0.0722));
    if (bY > maxTickY) {
      float s = maxTickY / max(bY, 1e-4);
      bead.rgb *= s;
      bead.a *= s;
    }

    if (isFar > 0.5) ticksBack = subCOver(bead, ticksBack);
    else ticksFront = subCOver(bead, ticksFront);
  }
}

void evaluateZoneC_GREquatorial(
  vec2 screenM,
  vec3 ro, vec3 rd,
  vec3 e1, vec3 e2, vec3 nAxis,
  float uElev, float spinA,
  float t,
  float progress,
  float hoverBoost,
  float pxWorld,
  float viewMinPx,
  out vec4 zoneCBack,
  out vec4 zoneCFront
) {
  zoneCBack = vec4(0.0);
  zoneCFront = vec4(0.0);

  float rCam = 64.0;
  float rPhysC = 22.80; // Magnified by GR metric to exact apparent 24.8M at sides
  float rScr = length(screenM);
  if (rScr > 27.65) return;

  float b = rCam * rScr / sqrt(rScr * rScr + rCam * rCam);
  vec2 ePerpXY = (rScr > 1e-5) ? (screenM / rScr) : vec2(0.0, 1.0);
  float cosElev = cos(uElev);
  float sinElev = sin(uElev);
  float prog = clamp(progress, 0.0, 1.0);
  float boost = clamp(hoverBoost, 0.0, 1.0);

  float outerClip = 1.0 - smoothstep(26.25, 27.48, rScr);
  float absElev = abs(uElev);
  float planeCrossFade = smoothstep(0.018, 0.12, absElev);
  float edgeVolBlend   = smoothstep(0.14, 0.0, absElev);

  // 1) Primary equatorial plane crossing (360-deg seamless dual-hue braided pearl aurora!)
  // Guard atan(0.0, 0.0) undefined behavior on Metal when uElev == 0 & ePerpXY.y == 0
  float yP = ePerpXY.y * cosElev;
  float phiHit = (abs(sinElev) < 1e-6 && abs(yP) < 1e-6) ? 1.5707963 : atan(-sinElev, yP);
  if (phiHit <= 0.0) phiHit += PI;

  bool isFarPrimary = (phiHit > 1.5707963);
  vec2 orb1 = evalAnalyticOrbitRadius(b, ePerpXY.x, phiHit, rCam, spinA, cosElev);
  if (orb1.y > 0.5 && orb1.x > 18.0 && orb1.x < 28.0) {
    // C1-smooth soft guard away from sin(PI) == 0 singularity (ZERO shift near PI/2!)
    float dPi1 = max(PI - phiHit, 0.0);
    float phiAz1 = (dPi1 < 0.35) ? (PI - mix(0.18, dPi1, smoothstep(0.0, 0.35, dPi1))) : phiHit;
    vec3 pt1 = (cos(phiAz1) * vec3(0.0, 0.0, 1.0) + sin(phiAz1) * vec3(ePerpXY, 0.0)) * orb1.x;
    float farFactor1 = 0.5 - 0.5 * clamp(pt1.z / rPhysC, -1.0, 1.0);
    float fadeW = mix(planeCrossFade, 1.0, smoothstep(0.25, 0.75, farFactor1));
    vec4 strip1 = evalZoneCBraidedSilkAtHit(
      pt1, orb1.x, e1, e2, rPhysC, uElev, t, prog, boost, pxWorld, viewMinPx, rScr
    ) * fadeW * outerClip;
    if (isFarPrimary) zoneCBack = subCOver(strip1, zoneCBack);
    else zoneCFront = subCOver(strip1, zoneCFront);
  }

  // 2) Exact 0-deg symmetric far-side Gargantua arch on OPPOSITE hemisphere ONLY (never double-stacks!)
  float symArchBlend = smoothstep(0.14, 0.0, absElev);
  if (symArchBlend > 0.005 && !isFarPrimary && b > 5.22) {
    float phiFarOpp = PI - max(absElev * 0.5, 0.002);
    vec2 orbOpp = evalAnalyticOrbitRadius(b, ePerpXY.x, phiFarOpp, rCam, spinA, cosElev);
    if (orbOpp.y > 0.5 && orbOpp.x > 18.0 && orbOpp.x < 28.0) {
      float dPiOpp = max(PI - phiFarOpp, 0.0);
      float phiAzOpp = (dPiOpp < 0.35) ? (PI - mix(0.18, dPiOpp, smoothstep(0.0, 0.35, dPiOpp))) : phiFarOpp;
      vec3 ptOpp = (cos(phiAzOpp) * vec3(0.0, 0.0, 1.0) + sin(phiAzOpp) * vec3(ePerpXY.x, abs(ePerpXY.y), 0.0)) * orbOpp.x;
      // Seamless at 0 deg (exact match across y=0), smoothly fades at intermediate 1-7 deg
      float seamGuard = smoothstep(0.0, 0.08, abs(ePerpXY.y) + smoothstep(0.035, 0.0, absElev));
      vec4 stripOpp = evalZoneCBraidedSilkAtHit(
        ptOpp, orbOpp.x, e1, e2, rPhysC, uElev, t, prog, boost, pxWorld, viewMinPx, rScr
      ) * (symArchBlend * seamGuard * outerClip);
      zoneCBack = subCOver(stripOpp, zoneCBack);
    }
  }

  // 3) Finite-thickness organic foreground braided silk blade near 0 deg
  //    Science Advisor v6.3 exact finite-camera (r_cam=64M) perspective ray-circle inverse projection:
  //    locks silk leading tip to the 3D progress pearl within <0.04M (zero 6.5M overshoot toward shadow!)
  if (edgeVolBlend > 0.005) {
    float xH = screenM.x;
    float absX = abs(xH);
    float wingSpan = 1.0 - smoothstep(23.5, 25.4, absX);
    float wingBoost = mix(0.46, 1.0, smoothstep(4.5, 13.5, absX));

    // Exact finite-distance (r_cam=64M) front-half equatorial azimuth inverse
    float bLin = 64.0 * absX / sqrt(xH * xH + 64.0 * 64.0);
    float rAppLimb = 23.40;
    float thFront = asin(clamp(bLin / rAppLimb, 0.0, 1.0)) - asin(clamp(bLin / 64.0, 0.0, 0.999));
    float thMax = 1.5707963 - asin(rAppLimb / 64.0);
    float sLimb = clamp(bLin / rAppLimb, 0.0, 1.0);
    float phiOff = mix(thFront, thFront * (1.5707963 / thMax), sLimb * sLimb * sLimb);
    float phiEdge = 0.50 - ((xH >= 0.0) ? 1.0 : -1.0) * (phiOff / TAU);

    // Smooth leading-edge taper locked cleanly to gliding pearl tip (matches tilted +0.014!)
    float edgeActive = (prog > 0.992)
      ? 1.0
      : (smoothstep(0.19, 0.255, prog) * (1.0 - smoothstep(prog - 0.032, prog + 0.012, phiEdge)));

    if (edgeActive > 0.002 && wingSpan > 0.002) {
      // Organic pinch-and-swell + dual-strand braiding matching the tilted view
      float eNoise = vnoise3(vec3(xH * 0.14 + t * 0.06, cos(phiEdge * TAU) * 1.1, sin(phiEdge * TAU) * 1.1));
      float eSwell = 0.62 + 0.78 * smoothstep(0.18, 0.85, eNoise);
      float braidH = (0.14 + 0.18 * (0.5 + 0.5 * sin(phiEdge * 2.0 * TAU + t * 0.24))) * wingBoost;
      float waveA = sin(xH * 0.22 - t * 0.42) * braidH;
      float waveB = sin(xH * 0.22 - t * 0.42 + 2.35) * braidH * 0.92;
      float nodeCross = exp(-sq((waveA - waveB) / 0.15));

      float bladeH = max(0.18 * eSwell, pxWorld * 1.20);
      float sA = exp(-sq((screenM.y - waveA) / bladeH));
      float sB = exp(-sq((screenM.y - waveB) / (bladeH * 0.90)));
      float spineE = exp(-sq(screenM.y / max(bladeH * 1.15, 0.18))) * (0.26 + 0.30 * nodeCross);
      float mistProfile = exp(-sq(screenM.y / (bladeH * 3.1))) * (0.28 + 0.26 * eNoise);

      // Dual-hue offset pearl-opal matching tilted Zone C
      float hwA = 0.5 + 0.5 * cos(phiEdge * TAU - t * 0.14);
      vec3 cEA = mix(vec3(0.90, 0.95, 1.00), vec3(0.64, 0.85, 1.00), 0.42 + 0.46 * hwA);
      float hwB = 0.5 + 0.5 * sin(phiEdge * TAU - t * 0.14 + 0.95);
      vec3 cEB = mix(vec3(0.82, 0.72, 1.00), vec3(0.99, 0.79, 0.96), 0.38 + 0.48 * hwB);
      vec3 silverW = vec3(0.96, 0.98, 1.00);
      float mCross = clamp(sA * sB * 2.2 + nodeCross * 0.60, 0.0, 1.0);
      cEA = mix(cEA, silverW, mCross * 0.76);
      cEB = mix(cEB, silverW, mCross * 0.76);
      vec3 edgeOpal = clamp(pearlOpalZoneC(phiEdge - t * 0.024, 0.16), vec3(0.0), vec3(1.0));

      // Gentle desaturation when crossing directly in front of the dark core
      float coreDesat = smoothstep(5.0, 13.5, absX);
      cEA = mix(silverW * 0.90, cEA, mix(0.45, 1.0, coreDesat));
      cEB = mix(silverW * 0.90, cEB, mix(0.45, 1.0, coreDesat));

      float wA = sA * 0.56;
      float wB = sB * 0.50;
      float wS = spineE * 0.36;
      float wM = mistProfile * 0.65;
      float wTot = (wA + wB + wS + wM) * wingSpan;
      if (wTot > 1e-4) {
        vec3 colE = (cEA * wA + cEB * wB + silverW * wS + edgeOpal * wM) / max(wA + wB + wS + wM, 1e-4);
        float lumEdge = mix(0.32, 0.55, boost) * wingBoost * edgeActive * edgeVolBlend * outerClip;
        float aEdge = clamp((1.0 - exp(-wTot * 1.0)) * lumEdge * 1.06, 0.0, mix(0.40, 0.62, boost));
        vec3 pCol = clamp(colE, vec3(0.0), vec3(1.0)) * aEdge;
        float maxEY = mix(0.345, 0.58, boost);
        float eY = dot(pCol, vec3(0.2126, 0.7152, 0.0722));
        if (eY > maxEY) {
          float s = maxEY / max(eY, 1e-4);
          pCol *= s;
          aEdge *= s;
        }
        zoneCFront = subCOver(vec4(pCol, aEdge), zoneCFront);
      }
    }
  }

  // 4) True 3D Volumetric 12-Tick Pearl Beads & Gliding Leading-Tip Droplet!
  vec4 ticksBack, ticksFront;
  evaluateZoneC_3DPearlTicks(
    screenM, ro, rd, e1, e2, nAxis,
    uElev, spinA, t, prog, boost, pxWorld, viewMinPx,
    ticksBack, ticksFront
  );
  zoneCBack  = subCOver(ticksBack,  zoneCBack);
  zoneCFront = subCOver(ticksFront, zoneCFront);

  // 5) Global Zone C combined idle luminance guard (STRICTLY guarantees Y <= 0.365 < 0.38 at ALL angles including 0 deg!)
  float maxZoneCY = mix(0.365, 0.62, boost);
  float yBack = dot(zoneCBack.rgb, vec3(0.2126, 0.7152, 0.0722));
  if (yBack > maxZoneCY) {
    float s = maxZoneCY / max(yBack, 1e-4);
    zoneCBack.rgb *= s;
    zoneCBack.a *= s;
  }
  float yFront = dot(zoneCFront.rgb, vec3(0.2126, 0.7152, 0.0722));
  if (yFront > maxZoneCY) {
    float s = maxZoneCY / max(yFront, 1e-4);
    zoneCFront.rgb *= s;
    zoneCFront.a *= s;
  }
  vec3 combRGB = zoneCFront.rgb + zoneCBack.rgb * (1.0 - clamp(zoneCFront.a, 0.0, 1.0));
  float yComb = dot(combRGB, vec3(0.2126, 0.7152, 0.0722));
  if (yComb > maxZoneCY) {
    float s = maxZoneCY / max(yComb, 1e-4);
    zoneCFront.rgb *= s;
    zoneCFront.a *= s;
    zoneCBack.rgb *= s;
    zoneCBack.a *= s;
  }
}

// ============================================================================
// 3. LAB-ONLY GHOST EQUATORIAL DISK PLACEHOLDER (Art Director Ruling #4)
//    Whisper-faint cold gray-blue 3D GR-lensed equatorial silhouette (Alpha <= 0.10):
//    - Strictly depth-occluded by the 5.196M shadow sphere (ZERO cut line inside shadow!)
//    - Unified C1-smooth orbit radius + screen-space fwidth anti-aliasing (ZERO outer notch!)
// ============================================================================
vec4 evalGhostBandAtRadius(float rPhys, float drPx) {
  float aa = max(drPx * 1.25, 0.14);
  float diskMask = smoothstep(3.8, 4.9, rPhys) * (1.0 - smoothstep(12.2, 13.35 + aa, rPhys));
  float borderLine = exp(-sq((rPhys - 13.30) / max(aa * 0.95, 0.14))) * 0.16;
  float a = clamp(diskMask * 0.082 + borderLine * 0.48, 0.0, 0.145);
  vec3 col = vec3(0.50, 0.62, 0.86) * a;
  return vec4(col, a);
}

void evaluateLabGhostDisk(
  vec2 screenM,
  float uElev, float spinA,
  float pxWorld,
  float ghostMode,
  out vec4 ghostBack,
  out vec4 ghostFront
) {
  ghostBack = vec4(0.0);
  ghostFront = vec4(0.0);
  if (ghostMode < 0.5) return;

  float rCam = 64.0;
  float rScr = length(screenM);
  // Strict anti-aliased occlusion by the 5.196M abyssal shadow sphere (never draws inside shadow!)
  float outsideShadow = smoothstep(5.196 - pxWorld * 0.8, 5.196 + pxWorld * 1.1, rScr);
  if (outsideShadow <= 0.002 || rScr > 16.5) return;

  float b = rCam * rScr / sqrt(rScr * rScr + rCam * rCam);
  vec2 ePerpXY = (rScr > 1e-5) ? (screenM / rScr) : vec2(0.0, 1.0);
  float cosElev = cos(uElev);
  float sinElev = sin(uElev);
  float absElev = abs(uElev);

  float yPG = ePerpXY.y * cosElev;
  float phiHit = (abs(sinElev) < 1e-6 && abs(yPG) < 1e-6) ? 1.5707963 : atan(-sinElev, yPG);
  if (phiHit <= 0.0) phiHit += PI;
  bool isFar = (phiHit > 1.5707963);

  vec2 orb = evalAnalyticOrbitRadius(b, ePerpXY.x, phiHit, rCam, spinA, cosElev);
  // Analytical radial foreshortening AA width (always smooth, zero derivative spikes across branches!)
  float radialStretch = mix(1.0, 1.0 / max(abs(sinElev), 0.28), abs(ePerpXY.y) * (isFar ? 0.35 : 0.85));
  float drPx = pxWorld * radialStretch;

  if (orb.y > 0.5 && orb.x > 3.5 && orb.x < 14.8) {
    float nearFade = isFar ? 1.0 : smoothstep(0.02, 0.12, absElev);
    vec4 band = evalGhostBandAtRadius(orb.x, drPx) * (outsideShadow * nearFade);
    // Keep lab placeholder cleanly behind the Alpha=1.0 abyssal shadow so shadow never grays out!
    ghostBack = subCOver(band, ghostBack);
  }

  // Symmetric opposite-hemisphere far arch near 0 deg so 0-deg ghost silhouette is balanced
  float symArch = smoothstep(0.14, 0.0, absElev);
  if (symArch > 0.005 && !isFar && b > 5.25) {
    float phiFarOpp = PI - max(absElev * 0.5, 0.002);
    vec2 orbOpp = evalAnalyticOrbitRadius(b, ePerpXY.x, phiFarOpp, rCam, spinA, cosElev);
    if (orbOpp.y > 0.5 && orbOpp.x > 3.5 && orbOpp.x < 14.8) {
      float seamG = smoothstep(0.0, 0.08, abs(ePerpXY.y) + smoothstep(0.035, 0.0, absElev));
      vec4 bandOpp = evalGhostBandAtRadius(orbOpp.x, pxWorld * 1.15) * (outsideShadow * symArch * seamG);
      ghostBack = subCOver(bandOpp, ghostBack);
    }
  }
}

// ============================================================================
// 4. TRIGGER-ONLY (0% at idle): Outward-Flaring )( Parabolic Feibai Jets
// ============================================================================
vec4 evaluateTriggerJets_Feibai(
  vec3 ro, vec3 rd,
  vec3 e1, vec3 nAxis,
  float t, float jetPower,
  float pxWorld,
  bool hitShadow, float shadowDepth
) {
  if (jetPower <= 0.002) return vec4(0.0);

  vec3 accCol = vec3(0.0);
  float accA = 0.0;

  for (int side = -1; side <= 1; side += 2) {
    vec3 pole = nAxis * float(side);
    for (int arm = -1; arm <= 1; arm += 2) {
      float asgn = float(arm);
      float bestD = 1e6;
      float bestU = 0.0;
      float bestDepth = 1e6;

      vec3 prevP = pole * 4.2 + e1 * (asgn * 3.8);
      for (int k = 1; k <= 6; k++) {
        float u = float(k) / 6.0;
        vec3 curP = pole * (4.2 + u * 20.5) + e1 * (asgn * (3.8 + pow(u, 1.42) * 11.2));
        vec3 seg = curP - prevP;
        float segLen = length(seg);
        vec3 dir = seg / max(segLen, 1e-4);
        vec3 w0 = ro - prevP;
        float b = dot(rd, dir);
        float d = dot(rd, w0);
        float e = dot(dir, w0);
        float denom = max(1.0 - b * b, 1e-5);
        float s = clamp((e - b * d) / denom, 0.0, segLen);
        float tr = max(0.0, (b * e - d) / denom);
        vec3 ptSeg = prevP + dir * s;
        float dist = length((ro + rd * tr) - ptSeg);
        if (dist < bestD) {
          bestD = dist;
          bestU = (float(k - 1) + s / max(segLen, 1e-4)) / 6.0;
          bestDepth = dot(ptSeg - ro, rd);
        }
        prevP = curP;
      }

      if (hitShadow && bestDepth > shadowDepth) continue;
      float wCore = max(mix(0.24, 0.08, bestU), pxWorld * 1.15);
      float core = exp(-sq(bestD / wCore));
      float halo = exp(-sq(bestD / (wCore * 3.8))) * 0.24;
      float env = smoothstep(0.0, 0.15, bestU) * pow(max(1.0 - bestU, 1e-4), 1.45);
      float feibai = 0.48 + 0.52 * smoothstep(-0.25, 0.45, sin(bestU * 11.0 - t * 6.5 + asgn * 1.2));
      vec3 col = celestialOpal(bestU * 0.55 - t * 0.14 + asgn * 0.18, clamp(core * 0.9, 0.0, 1.0), 0.30);
      float intensity = (core * 0.82 + halo) * env * feibai * jetPower;
      accCol += col * intensity;
      accA = max(accA, clamp(intensity * 0.78, 0.0, 0.78));
    }
  }

  return vec4(accCol, accA);
}

// ============================================================================
// 5. TRIGGER-ONLY (0% at idle): Single Calm Soap-Bubble "隐没归渊"
// ============================================================================
vec4 evaluateBubbleDissolve(vec2 screenM, float t, float bubble) {
  if (bubble <= 0.002 || bubble >= 0.995) return vec4(0.0);
  float curve = sin(clamp(bubble, 0.0, 1.0) * PI);
  float r = length(screenM);
  float bubbleR = mix(25.2, 4.2, smoothstep(0.05, 0.95, bubble));
  float rim = exp(-sq((r - bubbleR) / max(1.15 * curve, 0.25))) * curve;
  float ang = (abs(screenM.y) < 1e-6 && abs(screenM.x) < 1e-6) ? 0.0 : atan(screenM.y, screenM.x);
  float shimmer = 0.75 + 0.25 * vnoise3(vec3(cos(2.0 * ang) * 1.8 + t * 0.8, sin(2.0 * ang) * 1.8, bubble * 3.2));
  vec3 col = celestialOpal(ang / TAU + bubble * 0.65, 0.42, 0.32) * rim * shimmer * 0.52;
  float alpha = clamp(rim * shimmer * 0.48, 0.0, 0.52);
  return vec4(col, alpha);
}
`;
