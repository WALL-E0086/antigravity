// Sub-project C — Outer Artistic Data Visualization Module (Interface Scaffold)
// Contract: docs/02_BLACKHOLE_AESTHETIC_SPEC.md
// Rules: Zone B [14.5M, 23.5M] >=90% pure void (merged 3D ice-crystal stardust = Token carrier, 16-32 idle crystals, ZERO permanent V6 fog),
//        Zone C centered at 24.8M (zero by 27.5M), Prismatic Pearl-Opal (skips neon green & muddy yellow), idle luminance Y <= 0.38!

export const OUTER_VIZ_GLSL = `
// Zone C 12-tick Prismatic Pearl-Opal progress aurora (borderless, soft outer feather, idle Y <= 0.38!)
vec4 evaluateZoneCProgress(vec2 dpos, float rc, float t, float prog) {
  if (rc < 23.4 || rc > 27.6) return vec4(0.0);
  float rCenter = 24.8;
  float dR = abs(rc - rCenter);
  float phi = atan(dpos.y, dpos.x);
  float phi01 = fract((phi + 1.5707963) / TAU);

  // 12 minimalist floating pearl micro-beads (no rigid closed wire frame!)
  float tickPhase = fract(phi01 * 12.0 + 0.5) - 0.5;
  float tickArc = abs(tickPhase) * (rCenter * TAU / 12.0);
  float tickStep = floor(phi01 * 12.0);
  float tickLit = step((tickStep + 0.5) / 12.0, prog + 0.002);
  float bead = exp(-(dR * dR + tickArc * tickArc) / 0.045) * mix(0.14, 0.34, tickLit);

  float startTaper = smoothstep(0.0, 0.075, phi01);
  float headTaper  = 1.0 - smoothstep(prog - 0.025, prog + 0.015, phi01);
  float activeArc  = (prog > 0.985 ? 1.0 : startTaper * headTaper) * step(0.005, prog);

  float innerGuard = smoothstep(23.5, 24.4, rc);
  float outerGuard = 1.0 - smoothstep(25.8, 27.4, rc);
  float silk  = exp(-sq(dR / 0.16)) * 0.34;
  float mist  = exp(-sq(dR / 0.72)) * 0.22 * innerGuard * outerGuard;

  vec3 col = pearlOpalZoneC(phi01 * 0.85 - t * 0.03 + (rc - rCenter) * 0.12, 0.32) * (silk + mist) * activeArc
           + vec3(0.88, 0.93, 1.00) * bead;
  float alpha = clamp((silk + mist) * activeArc * 0.85 + bead * 0.6, 0.0, 0.45);
  return vec4(col, alpha);
}
`;
