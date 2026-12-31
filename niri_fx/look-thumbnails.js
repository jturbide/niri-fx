// Still frames for look cards, drawn with the same shaders as the live preview.
// Pointing at a card, or reaching it with the keyboard, plays its opening and closing.
// A separate small context leaves the main preview's program and clock alone.
// Cards keep their drawn placeholder when WebGL is missing or interrupted.
function createLookThumbnails({ shaderFor, sample, still = () => false }) {
  const surface = [860, 470],
    windowSize = [600, 380],
    // Moments that show each family's movement while the window stays readable.
    moments = {
      fragments: 0.28,
      slices: 0.4,
      elastic: 0.3,
      dissolve: 0.5,
      iris: 0.5,
      pixels: 0.45,
      wisps: 0.45,
      distortion: 0.4,
      hexagons: 0.38,
      burn: 0.45,
      glass: 0.42,
      liquid: 0.5,
      hologram: 0.5,
      curl: 0.4,
      sand: 0.42,
      ice: 0.42,
      fabric: 0.42,
      smoke: 0.45,
      butterflies: 0.42,
      portal: 0.45,
      lightning: 0.4,
      origami: 0.5,
      retro: 0.4,
    },
    finished = new Map(),
    queue = new Map();
  const canvas = document.createElement("canvas");
  canvas.width = surface[0] / 2;
  canvas.height = surface[1] / 2;
  const gl = canvas.getContext("webgl", {
    alpha: true,
    premultipliedAlpha: true,
    preserveDrawingBuffer: true,
  });
  let timer = null;
  if (gl) {
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(
      gl.ARRAY_BUFFER,
      new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]),
      gl.STATIC_DRAW,
    );
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, sample);
    for (const [name, value] of [
      [gl.TEXTURE_MIN_FILTER, gl.LINEAR],
      [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
      [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE],
      [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE],
    ])
      gl.texParameteri(gl.TEXTURE_2D, name, value);
    gl.viewport(0, 0, canvas.width, canvas.height);
  }
  // One canvas can only sit in one card, so cards never share a picture.
  function copy(source) {
    const image = document.createElement("canvas");
    image.width = source.width;
    image.height = source.height;
    image.getContext("2d").drawImage(source, 0, 0);
    return image;
  }
  function compile(effect, opening) {
    const program = gl.createProgram();
    for (const [type, source] of [
      [
        gl.VERTEX_SHADER,
        "attribute vec2 position;varying vec2 uv;void main(){uv=(position+1.0)*0.5;gl_Position=vec4(position,0.0,1.0);}",
      ],
      [
        gl.FRAGMENT_SHADER,
        `precision highp float;varying vec2 uv;uniform float niri_clamped_progress;uniform vec2 fx_surface;uniform vec2 fx_window;uniform sampler2D niri_tex;uniform mat3 niri_geo_to_tex;uniform float niri_random_seed;${shaderFor(effect, opening)}
void main(){vec2 pixel=vec2(uv.x,1.0-uv.y)*fx_surface;gl_FragColor=${opening ? "open" : "close"}_color(vec3((pixel-(fx_surface-fx_window)*0.5)/fx_window,1.0),vec3(fx_window,1.0));}`,
      ],
    ]) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      gl.attachShader(program, shader);
      gl.deleteShader(shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      gl.deleteProgram(program);
      return null;
    }
    return program;
  }
  function draw(program, progress) {
    gl.useProgram(program);
    const position = gl.getAttribLocation(program, "position");
    gl.enableVertexAttribArray(position);
    gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);
    const uniform = (name) => gl.getUniformLocation(program, name);
    gl.uniform2f(uniform("fx_surface"), ...surface);
    gl.uniform2f(uniform("fx_window"), ...windowSize);
    gl.uniform1f(uniform("niri_clamped_progress"), progress);
    gl.uniform1f(uniform("niri_random_seed"), 0.37);
    gl.uniform1i(uniform("niri_tex"), 0);
    gl.uniformMatrix3fv(uniform("niri_geo_to_tex"), false, [1, 0, 0, 0, 1, 0, 0, 0, 1]);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.drawArrays(gl.TRIANGLES, 0, 6);
  }
  function render(effect, progress = moments[effect.family] ?? 0.4) {
    const program = compile(effect, false);
    if (!program) return null;
    draw(program, progress);
    gl.deleteProgram(program);
    return copy(canvas);
  }
  function next() {
    timer = null;
    for (const [key, { effect, arts }] of queue) {
      queue.delete(key);
      const shown = arts.filter((art) => art.isConnected);
      if (!shown.length || gl.isContextLost()) continue;
      const image = render(effect);
      if (image) {
        finished.set(key, image);
        for (const art of shown) art.replaceChildren(copy(image));
      }
      break; // One shader per task keeps typing, scrolling and playback smooth.
    }
    schedule();
  }
  function schedule() {
    if (queue.size && timer === null) timer = setTimeout(next, 0);
  }
  // Only compile cards that scroll into view; the full catalog has many styles.
  const visible = new IntersectionObserver(
    (entries) => {
      for (const { isIntersecting, target } of entries) {
        if (!isIntersecting) continue;
        visible.unobserve(target);
        const effect = effects.get(target);
        if (!effect) continue;
        // Several looks can share one effect; each of their cards gets a picture.
        const key = JSON.stringify(effect),
          waiting = queue.get(key);
        if (waiting) waiting.arts.push(target);
        else queue.set(key, { effect, arts: [target] });
      }
      schedule();
    },
    { rootMargin: "160px" },
  );
  const effects = new WeakMap(),
    actions = new WeakMap();
  let playing = null;
  function stop() {
    if (!playing) return;
    clearTimeout(playing.wait);
    cancelAnimationFrame(playing.frame);
    for (const { program } of playing.steps ?? []) gl.deleteProgram(program);
    if (playing.screen) playing.screen.replaceWith(playing.rest);
    playing = null;
  }
  function start(state) {
    const rest = state.art.querySelector("canvas");
    if (!rest || gl.isContextLost()) return stop();
    const { open, close } = actions.get(state.art);
    state.steps = [];
    for (const [effect, opening] of [
      [open, true],
      [close, false],
    ]) {
      const program = effect && compile(effect, opening);
      if (program)
        state.steps.push({
          program,
          duration: opening ? effect.open_ms : effect.close_ms,
          opening,
        });
    }
    if (!state.steps.length) return stop();
    const screen = copy(canvas);
    const context = screen.getContext("2d");
    Object.assign(state, { rest, screen });
    rest.replaceWith(screen);
    // The window stays open for a moment, and away for a shorter one.
    const holds = state.steps.map(({ opening }) => (opening ? 550 : 300));
    const total = state.steps.reduce((sum, step, i) => sum + step.duration + holds[i], 0);
    const began = performance.now();
    const paint = (now) => {
      if (!screen.isConnected || gl.isContextLost()) return stop();
      let elapsed = Math.max(0, now - began) % total,
        index = 0;
      while (elapsed >= state.steps[index].duration + holds[index])
        elapsed -= state.steps[index].duration + holds[index++];
      const { program, duration } = state.steps[index];
      draw(program, Math.min(1, elapsed / duration));
      context.clearRect(0, 0, screen.width, screen.height);
      context.drawImage(canvas, 0, 0);
      state.frame = requestAnimationFrame(paint);
    };
    paint(began);
  }
  function play(card) {
    const art = card?.querySelector(".look-art");
    if (art && playing?.art === art) return;
    stop();
    if (!gl || !art || !actions.has(art) || still()) return;
    const state = { art };
    playing = state;
    // Sweeping the pointer across the list should not compile every card.
    state.wait = setTimeout(() => start(state), 120);
  }
  document.addEventListener("pointerover", (event) => {
    if (event.pointerType !== "touch") play(event.target.closest?.(".library-look"));
  });
  document.documentElement.addEventListener("pointerleave", stop);
  document.addEventListener("focusin", (event) => {
    if (event.target.matches?.(".library-look:focus-visible")) play(event.target);
  });
  document.addEventListener("focusout", stop);
  document.addEventListener("visibilitychange", () => document.hidden && stop());
  return {
    clear() {
      stop();
      visible.disconnect();
      queue.clear();
    },
    show(art, effect, { open = effect, close = effect } = {}) {
      if (!gl || !effect) return;
      actions.set(art, { open, close });
      const image = finished.get(JSON.stringify(effect));
      if (image) art.replaceChildren(copy(image));
      else {
        effects.set(art, effect);
        visible.observe(art);
      }
    },
    render,
    pending: () => queue.size,
    playing: () => !!playing?.screen,
  };
}
