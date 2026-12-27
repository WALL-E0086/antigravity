// Sub-project B — True 3D Volumetric Accretion Disk Module (Interface Scaffold)
// Contract: docs/01_ASTROPHYSICS_SPEC.md & docs/02_BLACKHOLE_AESTHETIC_SPEC.md
// Rules: True 3D volumetric radiative transfer (ZERO s=0 flat plane), ZERO gold/yellow, ZERO green (HSV H in [40,165] banned),
//        Zone A core [r_ISCO, 7.5M] + dark-veined nebula [7.5M, 13.5M] -> zero by 14.5M, Premultiplied Alpha output.

export const DISK_VOLUME_GLSL = `
// True 3D volumetric height profile H(r) in M=1 natural units
float diskHalfHeight(float r, float rIsco) {
  float t = clamp((r - rIsco) / max(13.5 - rIsco, 1.0), 0.0, 1.0);
  return mix(0.28, 1.15, pow(max(t, 1e-4), 0.72));
}

// Placeholder 3D volumetric emission + absorption sample (returns vec4(emissiveRGB, sigmaT))
// Sub-project B replaces this with full multi-scale macro ink-flame tearing + dark-veined nebula radiative transfer!
vec4 sampleVolumetricDisk(float r, float yBH, float phi, float rIsco, float spinPhase, float dopplerG) {
  if (r < rIsco * 0.95 || r > 14.5) return vec4(0.0);
  float H = diskHalfHeight(r, rIsco);
  if (abs(yBH) > 2.6 * H) return vec4(0.0);

  float vEnv = exp(-sq(yBH / max(H, 0.08)));
  float coreMask = smoothstep(rIsco - 0.15, rIsco + 0.65, r) * (1.0 - smoothstep(6.2, 8.2, r));
  float nebMask  = smoothstep(6.6, 8.2, r) * (1.0 - smoothstep(12.2, 14.4, r));

  // Strict integer phi harmonic (1.0 * phi -> ZERO atan seam!)
  float phiFlow = phi - spinPhase * 0.35;
  float n3 = fbm3_3(vec3(cos(phiFlow) * 1.4, sin(phiFlow) * 1.4, log(max(r, 0.5)) * 3.8 + yBH * 0.65));

  float gArt = pow(clamp(mix(0.65, dopplerG, 0.85), 0.35, 1.85), 2.3);
  vec3 coreCol = celestialOpal(phi / TAU + r * 0.06, 0.72, 0.24) * coreMask * (0.45 + 0.95 * n3) * gArt;
  vec3 nebCol  = mix(vec3(0.06, 0.09, 0.18), vec3(0.28, 0.38, 0.58), n3) * nebMask * 0.45 * mix(0.55, 1.15, clamp(gArt * 0.5, 0.0, 1.0));

  float sigmaT = (coreMask * 0.42 + nebMask * (0.24 + 0.32 * (1.0 - n3))) * vEnv;
  return vec4((coreCol + nebCol) * vEnv, sigmaT);
}
`;
