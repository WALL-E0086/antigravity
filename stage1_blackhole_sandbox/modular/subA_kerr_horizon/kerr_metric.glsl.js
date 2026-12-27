// Sub-project A — Kerr Spacetime & Event Horizon Core (K1-Mino Interface Module)
// Status: Scaffold v0 (Schwarzschild M=1 baseline harness ready for K1-Mino Kerr upgrade in Sub-project A session)
// Contract: docs/01_ASTROPHYSICS_SPEC.md (G = c = M = 1, r_cam = 64M, r_esc = 84M, MAX_STEPS = 96, highp)

export const KERR_METRIC_GLSL = `
struct RayResult {
  bool  captured;
  vec3  exitDir;
  float minR;
  float stepsUsed;
};

// Placeholder M=1 Schwarzschild geodesic (a_GR = -3.0 * h^2 * x / r^5) for Sub-project A harness verification.
// Sub-project A replaces this body with exact K1-Mino (2nd-order Mino-time Boyer-Lindquist Velocity-Verlet
// + ZAMO forward photon initialization + analytical pole atan fix) while keeping the exact RayResult contract!
RayResult traceKerrRay(vec2 screenM, float elevRad, float spinA) {
  float rCam = 64.0;
  float rEsc = 84.0;
  float rPlus = kerrHorizon(spinA);

  vec3 x = vec3(0.0, 0.0, rCam);
  vec3 v = normalize(vec3(screenM.x, screenM.y, -rCam));
  vec3 hvec = cross(x, v);
  float h2 = dot(hvec, hvec);

  bool captured = false;
  float minR = rCam;
  float used = 0.0;

  for (int i = 0; i < 96; i++) {
    used = float(i + 1);
    float r2 = max(dot(x, x), 1e-6);
    float r = sqrt(r2);
    minR = min(minR, r);
    if (r <= rPlus + 0.015) { captured = true; break; }
    if (r > rEsc && dot(x, v) > 0.0) break;

    float dt = clamp(0.16 * r, 0.04, 2.20);
    vec3 acc = -3.0 * h2 * x / (r2 * r2 * r);
    v += acc * (0.5 * dt);
    x += v * dt;
    r2 = max(dot(x, x), 1e-6);
    r = sqrt(r2);
    acc = -3.0 * h2 * x / (r2 * r2 * r);
    v += acc * (0.5 * dt);
  }
  return RayResult(captured, normalize(v), minR, used);
}
`;
