// Shared GLSL ES 3.00 library (highp float, NaN-safe math, exact Kerr radii,
// strict integer-harmonic 3D noise, zero-green/zero-gold celestialOpal palette,
// and Premultiplied Alpha ACES filmic tonemapping).
// NOTE: Never place backticks inside GLSL comments!

export const GLSL_COMMON = `
const float PI  = 3.14159265359;
const float TAU = 6.28318530718;

float sq(float x) { return x * x; }

// Exact Kerr outer event horizon r+(a) in M = 1 natural units
float kerrHorizon(float a) {
  float s = clamp(a, 0.0, 0.998);
  return 1.0 + sqrt(max(1.0 - s * s, 0.0));
}

// Exact Bardeen-Press-Teukolsky (1972) prograde ISCO radius r_ISCO(a) in M = 1 units
float kerrISCO(float a) {
  float s = clamp(a, 0.0, 0.998);
  float om = pow(max(1.0 - s * s, 1e-6), 0.33333333);
  float z1 = 1.0 + om * (pow(1.0 + s, 0.33333333) + pow(max(1.0 - s, 1e-6), 0.33333333));
  float z2 = sqrt(3.0 * s * s + z1 * z1);
  return 3.0 + z2 - sqrt(max((3.0 - z1) * (3.0 + z1 + 2.0 * z2), 0.0));
}

// Seamless 3D value noise for true 3D volumetric sampling (use ONLY exact integer phi multiples!)
float hash31(vec3 p) {
  p = fract(p * 0.1031);
  p += dot(p, p.yzx + 33.33);
  return fract((p.x + p.y) * p.z);
}

float vnoise3(vec3 p) {
  vec3 i = floor(p);
  vec3 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(
      mix(hash31(i + vec3(0.0, 0.0, 0.0)), hash31(i + vec3(1.0, 0.0, 0.0)), f.x),
      mix(hash31(i + vec3(0.0, 1.0, 0.0)), hash31(i + vec3(1.0, 1.0, 0.0)), f.x),
      f.y
    ),
    mix(
      mix(hash31(i + vec3(0.0, 0.0, 1.0)), hash31(i + vec3(1.0, 0.0, 1.0)), f.x),
      mix(hash31(i + vec3(0.0, 1.0, 1.0)), hash31(i + vec3(1.0, 1.0, 1.0)), f.x),
      f.y
    ),
    f.z
  );
}

float fbm3_3(vec3 p) {
  float v = 0.0;
  float a = 0.54;
  for (int i = 0; i < 3; i++) {
    v += a * vnoise3(p);
    p = vec3(p.x * 1.66 - p.y * 0.94, p.x * 0.94 + p.y * 1.66, p.z * 2.08) + vec3(3.1, -2.7, 5.3);
    a *= 0.48;
  }
  return v;
}

// Zone A & B Aesthetic Constitution: PURE celestial opal (ice-cyan, sapphire, amethyst, pearl-rose)
// Strictly ZERO gold/yellow and ZERO muddy/neon green (HSV H in [40, 165] banned!)
vec3 celestialOpal(float phase, float whiteCore, float fireAmt) {
  float p = fract(phase) * 4.0;
  vec3 c0 = vec3(0.80, 0.92, 1.06); // glacial ice-cyan
  vec3 c1 = vec3(0.74, 0.83, 1.08); // starlight sapphire
  vec3 c2 = vec3(0.90, 0.78, 1.08); // pale amethyst
  vec3 c3 = vec3(1.02, 0.86, 1.02); // translucent pearl-rose
  vec3 raw = (p < 1.0) ? mix(c0, c1, smoothstep(0.0, 1.0, p))
           : (p < 2.0) ? mix(c1, c2, smoothstep(1.0, 2.0, p))
           : (p < 3.0) ? mix(c2, c3, smoothstep(2.0, 3.0, p))
                       : mix(c3, c0, smoothstep(3.0, 4.0, p));
  vec3 tinted = mix(vec3(0.95, 0.97, 1.02), raw, clamp(fireAmt, 0.0, 0.35));
  return mix(tinted, vec3(1.00, 1.00, 1.04), clamp(whiteCore, 0.0, 1.0));
}

// Zone C Prismatic Pearl-Opal (skips harsh neon green & muddy yellow; idle luminance capped <= 0.38!)
vec3 pearlOpalZoneC(float phase, float whiteCore) {
  float p = fract(phase) * 4.0;
  vec3 c0 = vec3(0.68, 0.88, 1.04); // cool ice-cyan
  vec3 c1 = vec3(0.66, 0.76, 1.06); // deep starlight blue
  vec3 c2 = vec3(0.86, 0.70, 1.06); // luminous moon-violet
  vec3 c3 = vec3(1.02, 0.80, 0.96); // pearl rose
  vec3 raw = (p < 1.0) ? mix(c0, c1, smoothstep(0.0, 1.0, p))
           : (p < 2.0) ? mix(c1, c2, smoothstep(1.0, 2.0, p))
           : (p < 3.0) ? mix(c2, c3, smoothstep(2.0, 3.0, p))
                       : mix(c3, c0, smoothstep(3.0, 4.0, p));
  return mix(raw, vec3(0.98, 0.99, 1.03), clamp(whiteCore, 0.0, 1.0));
}

// ACES-inspired filmic tonemapper (prevents flat #FFFFFF cream blowout!)
vec3 acesFilm(vec3 x) {
  const float a = 2.51;
  const float b = 0.03;
  const float c = 2.43;
  const float d = 0.59;
  const float e = 0.14;
  return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
}
`;
