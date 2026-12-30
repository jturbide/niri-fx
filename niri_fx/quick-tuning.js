// Simple sliders and Surprise me, as pure edits of a look's opening and closing.
// Slider positions are read back from the look, so there is no hidden state to
// save, share or fall out of step with the detailed editor.
function createQuickTuning(catalog) {
  const { speed_limits: speedLimits, intensity_rules: rules, moods } = catalog.quick_tuning,
    colorFamilies = catalog.quick_tuning.color_families,
    specs = catalog.specifications,
    clamp = (value, low, high) => Math.min(high, Math.max(low, value)),
    isStyle = (value) => value !== null && typeof value === "object",
    time = { open: "open_ms", close: "close_ms" };
  const styled = (actions) => ["open", "close"].filter((action) => isStyle(actions[action]));
  const ruleFor = (effect) =>
    rules.find(
      (rule) =>
        rule.family === effect.family &&
        Object.entries(rule.when).every(([key, value]) => effect[key] === value),
    );
  function position(effect) {
    const { parameter, range } = ruleFor(effect);
    return clamp((Math.abs(effect[parameter]) - range[0]) / (range[1] - range[0]), 0, 1);
  }
  const adjustable = (actions) => styled(actions).filter((action) => ruleFor(actions[action]));
  const colored = (actions) =>
    styled(actions).filter((action) => colorFamilies.includes(actions[action].family));
  const average = (values) => values.reduce((sum, value) => sum + value, 0) / values.length;

  // Returns null for a control that none of the chosen styles can use.
  function read(actions) {
    const timed = styled(actions),
      strong = adjustable(actions),
      glowing = colored(actions);
    const longest = Math.max(...timed.map((action) => actions[action][time[action]]));
    return {
      speed: timed.length ? { actions: timed, duration: longest } : null,
      intensity: strong.length
        ? { actions: strong, value: average(strong.map((action) => position(actions[action]))) }
        : null,
      color: glowing.length
        ? {
            actions: glowing,
            hue: actions[glowing[0]].edge_hue,
            neutral: glowing.every(
              (action) =>
                actions[action].edge_saturation === 0 || actions[action].edge_brightness === 0,
            ),
          }
        : null,
    };
  }
  // Both times scale together, so a quick close stays quicker than its opening.
  function setDuration(actions, duration) {
    const next = structuredClone(actions),
      timed = styled(next);
    if (!timed.length) return next;
    const times = timed.map((action) => next[action][time[action]]),
      ratio = clamp(
        duration / Math.max(...times),
        speedLimits[0] / Math.min(...times),
        speedLimits[1] / Math.max(...times),
      );
    timed.forEach((action, index) => {
      next[action][time[action]] = clamp(Math.round(times[index] * ratio), ...speedLimits);
    });
    return next;
  }
  // Move every style toward the same end by an equal share of its remaining
  // range. Their average lands on the slider and their relative order survives.
  function setIntensity(actions, value) {
    const next = structuredClone(actions),
      strong = adjustable(next);
    if (!strong.length) return next;
    const target = clamp(value, 0, 1),
      current = average(strong.map((action) => position(next[action])));
    if (Math.abs(target - current) < 1e-9) return next;
    for (const action of strong) {
      const effect = next[action],
        { parameter, range } = ruleFor(effect),
        start = position(effect),
        end =
          target > current
            ? start + ((1 - start) * (target - current)) / (1 - current)
            : (start * target) / current,
        amount = range[0] + (range[1] - range[0]) * end,
        rounded = specs[parameter].integer ? Math.round(amount) : Number(amount.toFixed(4));
      effect[parameter] = effect[parameter] < 0 ? -rounded : rounded;
    }
    return next;
  }
  // Choosing a color on a neutral glow must show that color.
  function setHue(actions, hue) {
    const next = structuredClone(actions);
    for (const action of colored(next)) {
      next[action].edge_hue = clamp(Math.round(hue), 0, 360);
      next[action].edge_saturation = Math.max(next[action].edge_saturation, 0.6);
      next[action].edge_brightness = Math.max(next[action].edge_brightness, 0.6);
    }
    return next;
  }
  function surprise(actions, random = Math.random) {
    const pick = (list) => list[Math.min(list.length - 1, Math.floor(random() * list.length))],
      between = ([low, high]) => low + (high - low) * random();
    const same = (action, id) =>
      isStyle(actions[action]) && actions[action].family === catalog.presets[id].family;
    let name, open, close;
    // A new press should look new: avoid repeating both current families.
    for (let attempt = 0; attempt < 8; attempt++) {
      name = pick(Object.keys(moods));
      open = pick(moods[name].open);
      close = pick(moods[name].close);
      if (!same("open", open) || !same("close", close)) break;
    }
    const mood = moods[name],
      effect = (id) => ({ ...structuredClone(catalog.presets[id]), resize: false });
    let next = { ...structuredClone(actions), open: effect(open), close: effect(close) };
    const duration = between(mood.duration);
    next.open.open_ms = Math.round(duration);
    next.close.close_ms = Math.round(duration * between([0.82, 1]));
    const level = read(next).intensity;
    if (level) next = setIntensity(next, clamp(level.value + between([-0.12, 0.15]), 0.25, 0.8));
    if (mood.hues.length) next = setHue(next, between(pick(mood.hues)));
    return { mood: name, open, close, actions: next };
  }
  return { read, setDuration, setIntensity, setHue, surprise };
}
