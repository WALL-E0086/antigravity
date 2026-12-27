// Event Horizon (视界) — Modular Single Source of Truth Contract (M = 1 natural units)
// Strictly synchronized with docs/01_ASTROPHYSICS_SPEC.md, docs/02_BLACKHOLE_AESTHETIC_SPEC.md & docs/05_MODULAR_ARCHITECTURE.md

export const CONTRACT = Object.freeze({
  version: 'M0.1-scaffold',
  units: 'G = c = M = 1 (r_s = 2M, b_crit(a=0) = 5.19615M)',

  // Science Advisor locked Kerr parameters (K1-Mino)
  kerr: Object.freeze({
    defaultSpin: 0.985,
    minSpin: 0.0,
    maxSpin: 0.998,
    bCritSchwarzschild: 3.0 * Math.sqrt(3.0), // 5.1961524227
    rCam: 64.0,
    rEsc: 84.0,
    maxSteps: 96,
    horizonEps: 0.015,
    elevMinDeg: -85.0,
    elevMaxDeg: 85.0,
    defaultElevDeg: 14.0,
    defaultRollDeg: -14.0,
    defaultViewHalfRadiusM: 28.0,
  }),

  // Black Hole Art Director locked 3-Zone Golden Negative-Space Radii (in M)
  zones: Object.freeze({
    zoneACoreOuterM: 7.5,
    zoneANebulaOuterM: 13.5,
    zoneAZeroM: 14.5,
    zoneBInnerM: 14.5,
    zoneBOuterM: 23.5,
    zoneCRingCenterM: 24.8,
    zoneCZeroM: 27.5,
    zoneBIdleStarMin: 16,
    zoneBIdleStarMax: 32,
  }),

  // Mandatory 3-background non-black Alpha verification presets
  backgrounds: Object.freeze([
    { id: 'void',  label: '深空黑 #04060B', hex: '#04060B', rgb: [4 / 255, 6 / 255, 11 / 255] },
    { id: 'gray',  label: '中性灰 #2A2E38', hex: '#2A2E38', rgb: [42 / 255, 46 / 255, 56 / 255] },
    { id: 'light', label: '浅磨砂 #DCE2EC', hex: '#DCE2EC', rgb: [220 / 255, 226 / 255, 236 / 255] },
  ]),

  // Mandatory 6 standard inspection elevation angles (Art Director 8-Gate Checklist)
  standardAnglesDeg: Object.freeze([14, 23, 40, 0, -15, 70]),

  // Mandatory 200x200 CSS px desktop pet squint-test size
  petPreviewPx: 200,
});

/** Exact Kerr outer event horizon radius r+(a) in M=1 units. */
export function computeHorizon(a) {
  const s = Math.max(0.0, Math.min(0.998, a));
  return 1.0 + Math.sqrt(Math.max(0.0, 1.0 - s * s));
}

/** Exact Bardeen-Press-Teukolsky (1972) prograde ISCO radius r_ISCO(a) in M=1 units. */
export function computeISCO(a) {
  const s = Math.max(0.0, Math.min(0.998, a));
  const oneMinusA2 = Math.max(1e-9, 1.0 - s * s);
  const z1 = 1.0 + Math.cbrt(oneMinusA2) * (Math.cbrt(1.0 + s) + Math.cbrt(1.0 - s));
  const z2 = Math.sqrt(3.0 * s * s + z1 * z1);
  return 3.0 + z2 - Math.sqrt(Math.max(0.0, (3.0 - z1) * (3.0 + z1 + 2.0 * z2)));
}
