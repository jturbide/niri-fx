// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (c) 2026 Julien Turbide
// Browser adaptation of the spring and shader in experimental/niri-pointer-wobble.patch.
// Source: https://github.com/jturbide/niri-fx/blob/main/experimental/niri-pointer-wobble.patch
// License: https://github.com/jturbide/niri-fx/blob/main/experimental/COPYING-NIRI
// The native analytical solution uses seconds and logical pixels. This public
// browser API accepts milliseconds, matching performance.now() and combo seeks.
/* exported createPointerSpring, createPointerDemo, POINTER_PREVIEW_SHADER */

// Sixteen masses linked in a grid; the one nearest the pointer follows it. This
// mirrors the native Sheet, including its fixed step and order of operations.
// How much of the bend to keep so that no spot shrinks below a fifth of its area,
// which would fold the sheet over itself. Ordinary moves keep all of it.
function unfolded([shiftX, shiftY], size) {
  let keep = 1;
  for (let row = 0; row <= 6; row++)
    for (let column = 0; column <= 6; column++) {
      const curve = (t) => {
        const s = 1 - t;
        return [
          [s * s * s, 3 * t * s * s, 3 * t * t * s, t * t * t],
          [-3 * s * s, 3 * s * s - 6 * t * s, 6 * t * s - 3 * t * t, 3 * t * t],
        ];
      };
      const [u, du] = curve(column / 6),
        [v, dv] = curve(row / 6);
      let xu = 0,
        xv = 0,
        yu = 0,
        yv = 0;
      for (let i = 0; i < 16; i++) {
        const across = du[i % 4] * v[Math.floor(i / 4)],
          down = u[i % 4] * dv[Math.floor(i / 4)];
        xu += (shiftX[i] * across) / size[0];
        xv += (shiftX[i] * down) / size[1];
        yu += (shiftY[i] * across) / size[0];
        yv += (shiftY[i] * down) / size[1];
      }
      // Solve 1 + k * trace + k * k * area = 0.2 for the smallest positive k.
      const trace = xu + yv,
        area = xu * yv - xv * yu,
        root = trace * trace - 3.2 * area,
        divisor = root < 0 ? 0 : Math.sqrt(root) - trace;
      if (divisor > 0) keep = Math.min(keep, 1.6 / divisor);
    }
  return keep;
}

function createPointerSheet(omega, damping, anchor) {
  const side = 4,
    nodes = side * side,
    step = 1 / 240,
    stiffness = omega * omega,
    friction = 2 * damping * omega;
  const nearest = (point) => {
    const [column, row] = point.map((value) =>
      Math.round(Math.min(1, Math.max(0, value)) * (side - 1)),
    );
    return row * side + column;
  };
  let offset, velocity, grabbed, remainder;
  function reset(point) {
    offset = [new Array(nodes).fill(0), new Array(nodes).fill(0)];
    velocity = [new Array(nodes).fill(0), new Array(nodes).fill(0)];
    grabbed = nearest(point);
    remainder = 0;
  }
  reset(anchor);
  function simulate() {
    for (let axis = 0; axis < 2; axis++) {
      const at = offset[axis],
        before = [...at],
        speed = velocity[axis];
      for (let i = 0; i < nodes; i++) {
        if (i === grabbed) {
          at[i] = before[i] * Math.exp(-30 * step);
          speed[i] = 0;
          continue;
        }
        const row = Math.floor(i / side),
          column = i % side;
        let pull = 0;
        if (row > 0) pull += before[i - side] - before[i];
        if (row + 1 < side) pull += before[i + side] - before[i];
        if (column > 0) pull += before[i - 1] - before[i];
        if (column + 1 < side) pull += before[i + 1] - before[i];
        speed[i] += (pull * stiffness - speed[i] * friction) * step;
        at[i] += speed[i] * step;
      }
    }
  }
  const large = ([x, y], limit) => x.some((value, i) => Math.abs(value) + Math.abs(y[i]) > limit);
  return {
    reset,
    advance(dt) {
      remainder += Math.min(dt, 2);
      while (remainder >= step) {
        simulate();
        remainder -= step;
      }
    },
    shift(delta) {
      for (let axis = 0; axis < 2; axis++)
        for (let i = 0; i < nodes; i++)
          if (i !== grabbed)
            offset[axis][i] = Math.min(1e4, Math.max(-1e4, offset[axis][i] - delta[axis]));
    },
    grab(point, scale, derivative) {
      for (let axis = 0; axis < 2; axis++)
        for (let i = 0; i < nodes; i++) {
          velocity[axis][i] = velocity[axis][i] * scale + offset[axis][i] * derivative;
          offset[axis][i] *= scale;
        }
      grabbed = nearest(point);
    },
    moving: () => large(offset, 0.05) || large(velocity, 0.5),
    // Offsets of the Bezier control points, held still under the pointer and
    // softly limited so a small window bends without folding over.
    controls(point, amount, size) {
      const weights = (value) => {
        const t = Math.min(1, Math.max(0, value)),
          s = 1 - t;
        return [s * s * s, 3 * t * s * s, 3 * t * t * s, t * t * t];
      };
      const [across, down] = point.map(weights),
        limit = Math.max(1, Math.min(...size) * 0.9);
      const shown = offset.map((values, axis) =>
        values.map((value, i) => value + velocity[axis][i] * remainder),
      );
      const held = shown.map((values) =>
        values.reduce(
          (sum, value, i) => sum + value * (across[i % side] * down[Math.floor(i / side)]),
          0,
        ),
      );
      const result = [[], []];
      for (let i = 0; i < nodes; i++) {
        const moved = shown.map((values, axis) => (values[i] - held[axis]) * amount),
          kept = 1 / Math.cbrt(1 + (Math.hypot(...moved) / limit) ** 3);
        moved.forEach((value, axis) => result[axis].push(value * kept));
      }
      const flat = unfolded(result, size);
      return result.map((values) => values.map((value) => value * flat));
    },
  };
}

function createPointerSpring(config, anchor = [0.5, 0.06], nowMs = 0, size = [600, 380]) {
  if (
    !config ||
    ![undefined, true, false].includes(config.sheet) ||
    !Number.isFinite(config.strength) ||
    config.strength < 0 ||
    config.strength > 2 ||
    !Number.isInteger(config.damping) ||
    config.damping < 10 ||
    config.damping > 100 ||
    !Number.isInteger(config.frequency) ||
    config.frequency < 2 ||
    config.frequency > 16
  )
    throw new Error("Pointer preview requires valid strength, damping and frequency settings.");
  function timestamp(value) {
    if (!Number.isFinite(value) || value < 0)
      throw new Error("Pointer preview time must be finite and nonnegative.");
    return value;
  }
  function point(value) {
    if (!Array.isArray(value) || value.length !== 2 || !value.every(Number.isFinite))
      throw new Error("Pointer anchor must contain two finite coordinates.");
    return [...value];
  }
  const omega = 2 * Math.PI * config.frequency,
    damping = config.damping / 100,
    strength = config.strength;
  let position = [0, 0],
    velocity = [0, 0],
    sampledAt = timestamp(nowMs),
    releasedAt = null,
    anchorFrom = point(anchor),
    anchorTo = [...anchorFrom],
    anchorAt = nowMs;
  const sheet = config.sheet ? createPointerSheet(omega, damping, anchorFrom) : null;

  function moving() {
    if (sheet) return sheet.moving();
    return (
      Math.abs(position[0]) + Math.abs(position[1]) > 0.01 ||
      Math.abs(velocity[0]) + Math.abs(velocity[1]) > 0.1
    );
  }
  function atAnchor(now) {
    const t = Math.min(Math.max(0, now - anchorAt) / 80, 1);
    if (t >= 1) return [...anchorTo];
    const mix = t * t * (3 - 2 * t);
    return anchorFrom.map((from, i) => from + (anchorTo[i] - from) * mix);
  }
  function envelope() {
    if (releasedAt === null) return [1, 0];
    const elapsed = Math.max(0, sampledAt - releasedAt) / 1000,
      t = Math.min(1, Math.max(0, (elapsed - 1.5) / 0.5)),
      smooth = t ** 3 * (10 - 15 * t + 6 * t ** 2),
      derivative = (-30 * t ** 2 * (1 - t) ** 2) / 0.5;
    return [1 - smooth, derivative];
  }
  function advance(now) {
    timestamp(now);
    const dt = Math.max(0, now - sampledAt) / 1000;
    sampledAt = Math.max(sampledAt, now);
    if (releasedAt !== null && now - releasedAt >= 2000) {
      position = [0, 0];
      velocity = [0, 0];
      sheet?.reset(anchorTo);
      return;
    }
    if (sheet) {
      sheet.advance(dt);
      if (!sheet.moving()) sheet.reset(anchorTo);
      return;
    }
    const decay = Math.exp(-damping * omega * dt);
    for (let i = 0; i < 2; i++) {
      const x = position[i],
        v = velocity[i];
      if (damping >= 1) {
        const b = v + omega * x;
        position[i] = (x + b * dt) * decay;
        velocity[i] = (v - omega * b * dt) * decay;
      } else {
        const rate = damping * omega,
          wd = omega * Math.sqrt(1 - damping * damping),
          sin = Math.sin(wd * dt),
          cos = Math.cos(wd * dt),
          b = (v + rate * x) / wd;
        position[i] = decay * (x * cos + b * sin);
        velocity[i] = decay * (v * cos - (rate * b + wd * x) * sin);
      }
    }
    if (!moving()) {
      position = [0, 0];
      velocity = [0, 0];
    }
  }
  function grab(nextAnchor, now) {
    const next = point(nextAnchor);
    advance(now);
    const [scale, derivative] = envelope();
    velocity = velocity.map((value, i) => value * scale + position[i] * derivative);
    position = position.map((value) => value * scale);
    sheet?.grab(next, scale, derivative);
    anchorFrom = atAnchor(now);
    anchorTo = next;
    anchorAt = now;
    releasedAt = null;
  }
  function push(delta, now) {
    timestamp(now);
    // Match native defensive handling: invalid input does not advance time or
    // alter the existing spring, and huge finite events are bounded first.
    if (!Array.isArray(delta) || delta.length !== 2 || !delta.every(Number.isFinite)) return;
    advance(now);
    if (releasedAt !== null) grab(atAnchor(now), now);
    const bounded = delta.map((value) => Math.min(1e6, Math.max(-1e6, value)));
    if (sheet) {
      sheet.shift(bounded);
      return;
    }
    velocity = velocity.map((value, i) => value - bounded[i] * omega * strength);
    const radius = Math.min(Math.hypot(...position), 64),
      maxVelocity = omega * Math.sqrt(64 ** 2 - radius ** 2),
      speed = Math.hypot(...velocity);
    if (speed > maxVelocity) velocity = velocity.map((value) => (value * maxVelocity) / speed);
  }
  function release(now) {
    advance(now);
    releasedAt = now;
  }
  function sample(now) {
    advance(now);
    const scale = envelope()[0];
    return {
      deformation: position.map((value) => value * scale),
      anchor: atAnchor(now),
      released: releasedAt !== null,
      moving: moving(),
      ...(sheet ? { controls: sheet.controls(atAnchor(now), strength * scale, size) } : {}),
    };
  }
  return Object.freeze({ push, grab, release, sample });
}

function createPointerDemo(config) {
  // Snapshot the controls before building a deterministic 120 Hz input trace.
  // Render cadence never creates input events, so GIF captures and backwards
  // combo seeks produce the same state as ordinary animation playback.
  const settings = Object.freeze({ ...config });
  createPointerSpring(settings);
  const dragMs = 1200,
    durationMs = dragMs + 2000,
    waypoints = [
      [0, 0],
      [116, 32],
      [-96, -24],
      [0, 0],
    ],
    events = [];
  let previous = [0, 0];
  for (let step = 1; step <= 144; step++) {
    const now = (step * dragMs) / 144,
      segment = Math.min(2, Math.floor(now / 400)),
      fraction = (now - segment * 400) / 400,
      offset = waypoints[segment].map(
        (from, i) => from + (waypoints[segment + 1][i] - from) * fraction,
      );
    events.push(
      Object.freeze({
        now,
        offset: Object.freeze(offset),
        delta: Object.freeze(offset.map((value, i) => value - previous[i])),
      }),
    );
    previous = offset;
  }
  Object.freeze(events);
  function sample(elapsedMs) {
    if (!Number.isFinite(elapsedMs)) throw new Error("Pointer preview time must be finite.");
    const elapsed = Math.min(durationMs, Math.max(0, elapsedMs)),
      spring = createPointerSpring(settings);
    let offset = [0, 0];
    for (const event of events) {
      if (event.now > elapsed) break;
      spring.push(event.delta, event.now);
      offset = [...event.offset];
    }
    if (elapsed >= dragMs) spring.release(dragMs);
    return {
      ...spring.sample(elapsed),
      offset,
      phase: elapsed < dragMs ? "drag" : "settle",
      elapsedMs: elapsed,
      durationMs,
    };
  }
  return Object.freeze({ durationMs, dragMs, sample });
}

// Native shader adapter: the Studio texture exactly covers its synthetic window,
// so geometry-to-texture is identity and tile alpha is one. The caller provides
// normalized destination coordinates and logical-pixel size. The deformation,
// inverse map, texture bounds and premultiplied color remain native-identical.
const POINTER_PREVIEW_SHADER = `
uniform sampler2D niri_tex;
uniform vec2 niri_pointer_anchor;
uniform vec2 niri_pointer_deformation;
uniform float niri_sheet;
uniform mat4 niri_sheet_x;
uniform mat4 niri_sheet_y;
vec2 displacement(vec2 uv, vec2 shift) {
    vec2 relative = uv - niri_pointer_anchor;
    float weight = min(dot(relative, relative), 1.0);
    return shift * weight;
}
// The sheet is a bicubic Bezier surface; column r of each matrix is grid row r.
vec4 weights(float t) {
    float s = 1.0 - t;
    return vec4(s * s * s, 3.0 * t * s * s, 3.0 * t * t * s, t * t * t);
}
vec4 slopes(float t) {
    float s = 1.0 - t;
    return vec4(-3.0 * s * s, 3.0 * s * s - 6.0 * t * s, 6.0 * t * s - 3.0 * t * t, 3.0 * t * t);
}
// Find the point of the sheet that lands on dest. Newton's method converges in a
// few steps because the offsets are smooth and softly limited. Points past the
// edge keep the nearest edge offset, which carries shadows along with the window.
vec2 unbend(vec2 dest, vec2 size) {
    vec2 at = dest, miss = vec2(0.0);
    size = max(size, vec2(1.0));
    for (int i = 0; i < 7; i++) {
        vec2 on = clamp(at, 0.0, 1.0);
        vec4 u = weights(on.x), v = weights(on.y);
        vec4 x = niri_sheet_x * v, y = niri_sheet_y * v;
        miss = (at - dest) * size + vec2(dot(u, x), dot(u, y));
        vec4 du = slopes(on.x), dv = slopes(on.y);
        vec2 inside = vec2(on.x == at.x ? 1.0 : 0.0, on.y == at.y ? 1.0 : 0.0);
        vec2 across = vec2(size.x, 0.0) + vec2(dot(du, x), dot(du, y)) * inside.x;
        vec2 down = vec2(0.0, size.y) + vec2(dot(u, niri_sheet_x * dv), dot(u, niri_sheet_y * dv)) * inside.y;
        float area = across.x * down.y - across.y * down.x;
        // A nearly folded spot has no reliable direction: take a small step.
        area = max(area, 0.08 * size.x * size.y);
        vec2 move = vec2(miss.x * down.y - miss.y * down.x, across.x * miss.y - across.y * miss.x) / area;
        at -= clamp(move, vec2(-0.35), vec2(0.35));
    }
    // No source: the sheet does not cover this pixel.
    return dot(miss, miss) > 9.0 ? vec2(-9.0) : at;
}
vec4 pointer_color(vec2 coords, vec2 size) {
    vec2 dest = coords;
    float limit = min(64.0, min(size.x, size.y) * 0.12);
    float magnitude = length(niri_pointer_deformation);
    vec2 shift = niri_pointer_deformation * min(1.0, limit / max(magnitude, 0.0001));
    shift /= max(size, vec2(1.0));
    vec2 source = dest;
    for (int i = 0; i < 5; i++) {
        source = dest - displacement(source, shift);
    }
    if (niri_sheet > 0.5) source = unbend(dest, size);
    vec2 uv = source;
    vec4 color = texture2D(niri_tex, uv);
    if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) color = vec4(0.0);
    return color;
}
`;
