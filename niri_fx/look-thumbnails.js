// Still frames for look cards, drawn with the same shaders as the live preview.
// A separate small context leaves the main preview's program and clock alone.
// Cards keep their drawn placeholder when WebGL is missing or interrupted.
function createLookThumbnails({ shaderFor, sample }) {
  const surface = [860, 470],
    windowSize = [600, 380],
    // Moments that show each family's movement while the window stays readable.
    moments = {
      fragments: 0.24,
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
  function render(effect, progress = moments[effect.family] ?? 0.4) {
    const program = gl.createProgram();
    for (const [type, source] of [
      [
        gl.VERTEX_SHADER,
        "attribute vec2 position;varying vec2 uv;void main(){uv=(position+1.0)*0.5;gl_Position=vec4(position,0.0,1.0);}",
      ],
      [
        gl.FRAGMENT_SHADER,
        `precision highp float;varying vec2 uv;uniform float niri_clamped_progress;uniform vec2 fx_surface;uniform vec2 fx_window;uniform sampler2D niri_tex;uniform mat3 niri_geo_to_tex;uniform float niri_random_seed;${shaderFor(effect, false)}
void main(){vec2 pixel=vec2(uv.x,1.0-uv.y)*fx_surface;gl_FragColor=close_color(vec3((pixel-(fx_surface-fx_window)*0.5)/fx_window,1.0),vec3(fx_window,1.0));}`,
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
    gl.deleteProgram(program);
    const image = document.createElement("canvas");
    image.width = canvas.width;
    image.height = canvas.height;
    image.getContext("2d").drawImage(canvas, 0, 0);
    return image;
  }
  function next() {
    timer = null;
    for (const [key, { effect, art }] of queue) {
      queue.delete(key);
      if (!art.isConnected || gl.isContextLost()) continue;
      const image = render(effect);
      if (image) {
        finished.set(key, image);
        art.replaceChildren(image);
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
        if (effect) queue.set(JSON.stringify(effect), { effect, art: target });
      }
      schedule();
    },
    { rootMargin: "160px" },
  );
  const effects = new WeakMap();
  return {
    clear() {
      visible.disconnect();
      queue.clear();
    },
    show(art, effect) {
      if (!gl || !effect) return;
      const image = finished.get(JSON.stringify(effect));
      if (image) art.replaceChildren(image);
      else {
        effects.set(art, effect);
        visible.observe(art);
      }
    },
    render,
    pending: () => queue.size,
  };
}
