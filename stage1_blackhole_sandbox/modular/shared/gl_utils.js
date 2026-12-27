// Shared zero-dependency WebGL2 harness for Event Horizon modular labs
// Enforces highp float, Premultiplied Alpha canvas output, FPS telemetry,
// 3-background switcher, 6 standard inspection angles, and 200x200px pet preview toggle.

import { CONTRACT } from './contract.js';

export const FULLSCREEN_QUAD_VS = `#version 300 es
precision highp float;
const vec2 POS[4] = vec2[4](
  vec2(-1.0, -1.0),
  vec2( 1.0, -1.0),
  vec2(-1.0,  1.0),
  vec2( 1.0,  1.0)
);
out vec2 vUv;
void main() {
  vec2 p = POS[gl_VertexID];
  vUv = p * 0.5 + 0.5;
  gl_Position = vec4(p, 0.0, 1.0);
}
`;

export function createWebGL2Context(canvas) {
  const gl = canvas.getContext('webgl2', {
    alpha: true,
    antialias: false,
    depth: false,
    stencil: false,
    premultipliedAlpha: true,
    preserveDrawingBuffer: true,
    powerPreference: 'high-performance',
  });
  if (!gl) throw new Error('WebGL2 is not available in this browser.');
  return gl;
}

export function compileProgram(gl, vsSource, fsSource) {
  const compile = (type, src) => {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      const log = gl.getShaderInfoLog(sh) || 'Unknown shader error';
      gl.deleteShader(sh);
      throw new Error(log);
    }
    return sh;
  };
  const vs = compile(gl.VERTEX_SHADER, vsSource);
  const fs = compile(gl.FRAGMENT_SHADER, fsSource);
  const prog = gl.createProgram();
  gl.attachShader(prog, vs);
  gl.attachShader(prog, fs);
  gl.linkProgram(prog);
  gl.deleteShader(vs);
  gl.deleteShader(fs);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
    const log = gl.getProgramInfoLog(prog) || 'Unknown link error';
    gl.deleteProgram(prog);
    throw new Error(log);
  }
  return prog;
}

export function createFpsTracker(onUpdate) {
  let frames = 0;
  let last = performance.now();
  return (now) => {
    frames++;
    if (now - last >= 400) {
      const fps = Math.round((frames * 1000) / (now - last));
      frames = 0;
      last = now;
      onUpdate(fps);
    }
  };
}

export function attachCameraControls(canvas, state, onChange) {
  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  canvas.addEventListener('pointerdown', (e) => {
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    const dx = e.clientX - lastX;
    const dy = e.clientY - lastY;
    lastX = e.clientX;
    lastY = e.clientY;
    state.rollDeg += dx * 0.25;
    state.elevDeg = Math.max(
      CONTRACT.kerr.elevMinDeg,
      Math.min(CONTRACT.kerr.elevMaxDeg, state.elevDeg + dy * 0.25)
    );
    onChange();
  });
  const end = () => { dragging = false; };
  canvas.addEventListener('pointerup', end);
  canvas.addEventListener('pointercancel', end);
  canvas.addEventListener('wheel', (e) => {
    e.preventDefault();
    state.elevDeg = Math.max(
      CONTRACT.kerr.elevMinDeg,
      Math.min(CONTRACT.kerr.elevMaxDeg, state.elevDeg + Math.sign(e.deltaY) * 2.5)
    );
    onChange();
  }, { passive: false });
}

export function resizeCanvas(canvas, maxDpr = 1.75) {
  const rect = canvas.getBoundingClientRect();
  const dpr = Math.min(window.devicePixelRatio || 1, maxDpr);
  const w = Math.max(1, Math.round(rect.width * dpr));
  const h = Math.max(1, Math.round(rect.height * dpr));
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
  }
  return { w, h, dpr };
}

export function applyLabTheme(stageEl, bgId) {
  const bg = CONTRACT.backgrounds.find((b) => b.id === bgId) || CONTRACT.backgrounds[0];
  stageEl.style.backgroundColor = bg.hex;
  return bg;
}
