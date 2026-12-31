// Looks-first presentation over the same validated documents as Studio.
// Selecting a card previews it and prepares a read-only plan. Only Apply writes,
// and optional actions are never inferred from a family capability.
function createFxLibrary({
  catalog,
  getDocument,
  companions,
  select: selectDocument,
  preview,
  edit,
  favorites,
  favorite,
  thumbnails,
}) {
  const element = (id) => document.getElementById(id);
  const core = createEffectCore(catalog);
  const native = catalog.connection?.target === "native";
  const nativeOptions = catalog.connection?.native;
  let nativeListing = null,
    nativeRestoreAvailable = false,
    nativeSetupChanged = false,
    sessionSetupChanged = false,
    sessionMessage = "";
  const sharedBase = nativeOptions?.shared === true;
  const sharedSelectionChanged = () =>
    nativeSetupChanged ||
    (!!nativeListing && sharedBase !== (nativeListing.shared_state?.selected === true));
  const title = (id) => id.replaceAll("-", " ").replace(/\b\w/g, (c) => c.toUpperCase());
  const styles = Object.fromEntries(
    Object.entries(catalog.presets).map(([id, effect]) => [
      id,
      {
        schema: catalog.schema,
        name: title(id),
        effect,
      },
    ]),
  );
  const builtins = { ...styles, ...catalog.profiles };
  const actionNames = {
    open: "Open",
    close: "Close",
    resize: "Resize",
    movement: "Move",
    swap: "Swap",
  };
  // Stock Niri has no move or swap hooks. Such choices can still be previewed,
  // saved and exported, but the page never presents them as ready to apply.
  const movementReady = native || catalog.connection?.movement_ready === true;
  const needsSession = (action) => ["movement", "swap"].includes(action) && !movementReady;
  const capabilityFor = (action) => (action === "swap" ? "movement" : action);
  let browseAction = "combo";
  let customs = {},
    managed = {},
    warnings = [],
    pendingProfile = null,
    review = null,
    busy = false,
    revision = 0,
    listingReady = false,
    listingError = null,
    reviewTimer = null,
    reviewRequest = 0,
    autoReviewWanted = true;
  function select(doc, action, play = false) {
    selectDocument(doc, action);
    if (play && (action === "combo" || Object.hasOwn(actionNames, action))) preview(action);
  }
  function readBrowserProfiles() {
    customs = {};
    warnings = [];
    try {
      const saved = JSON.parse(localStorage.getItem("nirifx-my-profiles") || "{}");
      if (!saved || typeof saved !== "object" || Array.isArray(saved))
        throw new Error("Invalid browser library");
      for (const [id, doc] of Object.entries(saved)) {
        try {
          const normalized = core.normalizePreset(doc);
          if (id !== profileId(normalized.name)) throw new Error("Profile name mismatch");
          customs[id] = normalized;
        } catch {
          warnings.push(
            "A saved browser profile could not be read. Export your valid profiles before clearing browser storage.",
          );
        }
      }
    } catch {
      warnings.push("Browser profiles could not be read. JSON import and export remain available.");
    }
  }
  if (!catalog.connection) readBrowserProfiles();
  function profileId(name) {
    return (
      "custom-" +
      name
        .toLowerCase()
        .replace(/[ _-]+/g, "-")
        .replace(/-$/, "")
    );
  }
  const sameDocument = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  function selectedSaved() {
    return Object.entries(managed).find(([, entry]) => sameDocument(entry.document, getDocument()));
  }
  const isStyle = (value) => value !== null && typeof value === "object";
  const actionMode = (value) => (isStyle(value) ? "style" : value === "off" ? "off" : "preserve");
  const remembered = {};
  let rememberedPointer = null;
  const normalized = (effect) => ({ ...effect, resize: false });
  const equal = (a, b) =>
    isStyle(a) && isStyle(b) && Object.keys(catalog.defaults).every((key) => a[key] === b[key]);
  const fragmentChoices = catalog.fragment_presets;
  const fragmentControls = catalog.fragment_controls;
  const fragmentDefaults = Object.fromEntries(
    Object.entries(fragmentControls).map(([key, control]) => [key, control.default]),
  );
  const fragmentMatch = (settings) =>
    settings &&
    Object.entries(fragmentChoices).find(([, choice]) =>
      Object.keys(fragmentControls).every((key) => choice.settings[key] === settings[key]),
    );
  const fragmentActive = (doc) =>
    !!doc.fragment_motion &&
    isStyle(doc.actions?.movement) &&
    core.fragmentMotionEligible(doc.actions.movement);
  function chooseFragment(id) {
    const doc = profile();
    if (Object.hasOwn(fragmentChoices, id)) {
      doc.actions.movement = structuredClone(fragmentChoices[id].effect);
      doc.fragment_motion = structuredClone(fragmentChoices[id].settings);
    } else if (id === "custom") {
      doc.fragment_motion ||= structuredClone(fragmentDefaults);
    } else delete doc.fragment_motion;
    doc.schema = doc.fragment_motion ? catalog.profile_schema : 3;
    browseAction = "movement";
    if (element("library-collection").value === "customs")
      element("library-collection").value = "recommended";
    select(core.normalizePreset(doc), "movement", true);
    element("fragment-tuning").open = id === "custom";
  }
  function sessionName(bundle, fallback) {
    if (!bundle) return fallback;
    const item = nativeListing?.bundles.find((row) => row.bundle_id === bundle);
    if (item?.status === "unavailable") return "Unavailable selection";
    return item?.customization?.document?.name || "NiriFX session";
  }
  for (const [id, choice] of Object.entries(fragmentChoices)) {
    const option = document.createElement("option");
    option.value = id;
    option.textContent = choice.name;
    element("native-fragment-preset").append(option);
  }
  const customFragment = document.createElement("option");
  customFragment.value = "custom";
  customFragment.textContent = "Custom response";
  element("native-fragment-preset").append(customFragment);
  element("native-fragments").hidden = false;
  element("native-fragment-preset").onchange = () =>
    chooseFragment(element("native-fragment-preset").value);
  const fragmentLabels = {
    batches: "Response groups",
    delay_near_ms: "Delay near the grab",
    delay_far_ms: "Delay far from the grab",
    delay_jitter: "Delay variation",
    response_near_ms: "Catch-up time near the grab",
    response_far_ms: "Catch-up time far from the grab",
    response_jitter: "Catch-up variation",
    distance_exponent: "Distance response curve",
    max_lag: "Maximum separation",
    pin_radius: "Attached area around the grab",
    press_spread: "Spread when pressed",
    press_response_ms: "Press response time",
    rotation_mode: "Rotation follows",
    rotation_degrees: "Maximum rotation",
    rotation_response_ms: "Rotation response time",
    rotation_speed: "Speed for maximum rotation",
    tilt: "Maximum tilt",
    release_ms: "Return time after release",
  };
  for (const [key, control] of Object.entries(fragmentControls)) {
    const label = document.createElement("label"),
      input = document.createElement(control.kind === "choice" ? "select" : "input");
    input.id = "fragment-response-" + key;
    label.htmlFor = input.id;
    label.textContent = fragmentLabels[key] + (control.unit ? " (" + control.unit + ")" : "");
    if (control.kind === "choice") {
      for (const value of control.choices) {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = title(value);
        input.append(option);
      }
    } else {
      input.type = "number";
      input.min = control.minimum;
      input.max = control.maximum;
      input.step = control.kind === "integer" ? "1" : "any";
      if (control.exclusive_min) input.title = "Must be greater than " + control.minimum;
    }
    input.onchange = () => {
      const doc = profile();
      if (!doc.fragment_motion) return;
      try {
        if (!input.value.trim()) throw new Error("Enter a value for " + fragmentLabels[key] + ".");
        doc.fragment_motion[key] = control.kind === "choice" ? input.value : Number(input.value);
        select(core.normalizePreset(doc), "movement");
        element("error").textContent = "";
      } catch (error) {
        syncFragments(getDocument());
        element("error").textContent = error.message;
      }
    };
    element("fragment-fields").append(label, input);
  }
  const actionEffects = (doc) =>
    doc.actions
      ? { swap: null, ...doc.actions }
      : {
          open: normalized(doc.effect),
          close: normalized(doc.effect),
          resize: doc.effect.resize ? normalized(doc.effect) : null,
          movement: null,
          swap: null,
        };
  function profile() {
    const doc = getDocument();
    return {
      kind: "profile",
      schema: doc.fragment_motion ? catalog.profile_schema : 3,
      name: doc.name,
      actions: structuredClone(actionEffects(doc)),
      ...(doc.motion ? { motion: structuredClone(doc.motion) } : {}),
      ...(doc.pointer ? { pointer: structuredClone(doc.pointer) } : {}),
      ...(doc.fragment_motion ? { fragment_motion: structuredClone(doc.fragment_motion) } : {}),
    };
  }
  const companionNames = { resize: "resize", movement: "move", swap: "swap", pointer: "drag" };
  function missingCompanions(doc) {
    const suggested = doc.actions && companions();
    return Object.keys(suggested || {}).filter(
      (key) => (key === "pointer" ? doc.pointer : doc.actions[key]) == null,
    );
  }
  element("add-companions").onclick = () => {
    const doc = profile(),
      suggested = companions();
    for (const key of missingCompanions(doc))
      if (key === "pointer") doc.pointer = { ...suggested.pointer };
      else doc.actions[key] = { ...suggested[key], resize: false };
    select(core.normalizePreset(doc), "combo");
    element("status").textContent =
      "Added. Move, swap and drag play in the NiriFX session; normal Niri uses the rest.";
  };
  const actionLabels = {
    open: "Choose an opening style",
    close: "Choose a closing style",
    resize: "Choose a resize style",
    movement: "Choose a move style",
    swap: "Choose a swap style",
    combo: "Choose your look",
  };
  function chooseBrowseAction(action) {
    browseAction = action;
    if (action !== "combo" && element("library-collection").value === "customs")
      element("library-collection").value = "recommended";
    syncBrowse();
    cards();
    if (action !== "combo") preview(action);
  }
  for (const [action, label] of Object.entries({ combo: "Whole look", ...actionNames })) {
    const button = document.createElement("button");
    button.dataset.libraryAction = action;
    const caption = document.createElement("strong");
    caption.textContent = label;
    const selection = document.createElement("small");
    button.append(caption, selection);
    button.onclick = () => chooseBrowseAction(action);
    element("library-actions").append(button);
  }
  function styleName(effect) {
    return title(
      Object.keys(styles).find((id) => equal(normalized(styles[id].effect), effect)) ||
        effect.family,
    );
  }
  function syncBrowse() {
    const doc = getDocument(),
      actions = actionEffects(doc);
    for (const button of element("library-actions").children) {
      const action = button.dataset.libraryAction;
      button.setAttribute("aria-pressed", String(action === browseAction));
      button.querySelector("small").textContent =
        action === "combo"
          ? doc.name
          : action === "movement" && fragmentActive(doc)
            ? (fragmentMatch(doc.fragment_motion)?.[1].name || "Custom") + " response"
            : isStyle(actions[action])
              ? styleName(actions[action])
              : actions[action] === "off"
                ? "Off"
                : needsSession(action)
                  ? "Needs the NiriFX session"
                  : "Not changed";
    }
    element("library-heading").textContent = actionLabels[browseAction];
    element("library-action-choices").hidden = browseAction === "combo";
    for (const choice of ["preserve", "off"])
      element("library-" + choice).setAttribute(
        "aria-pressed",
        String(actionMode(actions[browseAction]) === choice),
      );
    element("library-action-help").textContent =
      browseAction === "combo"
        ? "Pick the part you want to change, then choose its style below. Everything else stays the same."
        : browseAction === "swap"
          ? native && !nativeOptions.swap_supported
            ? "Preview and save a separate swap style here. Applying it requires an updated NiriFX compositor; this retained build shares the Move setting."
            : "For Swap window left/right commands. Preserve keeps the underlying swap setting, which follows Move when unset. Dragging and column reordering use Move."
          : browseAction === "movement"
            ? "Start with Gentle, Tear or Cascade, then drag the sample window to try its response. Editing the material keeps your response settings. Desktop use requires the NiriFX session."
            : "Click a style to preview it. Your other choices stay the same.";
  }
  for (const choice of ["preserve", "off"])
    element("library-" + choice).onclick = () => {
      const doc = profile();
      doc.actions[browseAction] = choice === "off" ? "off" : null;
      select(doc, browseAction, true);
    };
  element("library-replay").onclick = () => preview(browseAction);
  function selectOptions(select, action, effect) {
    const option = (value, text) => {
      const node = document.createElement("option");
      node.value = value;
      node.textContent = text;
      select.append(node);
    };
    if (!select.options.length) {
      option("", "Choose a style");
      for (const [id, doc] of Object.entries(styles))
        if (
          ["open", "close"].includes(action) ||
          catalog.families[doc.effect.family][capabilityFor(action)]
        )
          option(id, doc.name);
    }
    select.querySelector('[value="custom"]')?.remove();
    const match = Object.keys(styles).find((id) => equal(normalized(styles[id].effect), effect));
    if (isStyle(effect) && !match) {
      const combo = Object.values(catalog.profiles).find((doc) =>
        equal(doc.actions[action], effect),
      );
      option("custom", combo ? combo.name + " · " + actionNames[action] : "Custom settings");
    }
    select.value = match || (isStyle(effect) ? "custom" : "");
  }
  for (const [action, label] of Object.entries(actionNames)) {
    const row = document.createElement("div");
    row.className = "combo-row";
    const caption = document.createElement("label");
    caption.htmlFor = "combo-" + action + "-mode";
    caption.textContent = label;
    const mode = document.createElement("select");
    mode.id = "combo-" + action + "-mode";
    mode.setAttribute("aria-label", label + " behavior");
    for (const [value, text] of [
      ["preserve", "Preserve"],
      ["style", "NiriFX Style"],
      ["off", "Off"],
    ]) {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = text;
      mode.append(option);
    }
    mode.onchange = () => {
      const doc = profile();
      doc.actions[action] =
        mode.value === "style"
          ? { ...(remembered[action] || catalog.presets.balanced), resize: false }
          : mode.value === "off"
            ? "off"
            : null;
      select(doc, action, true);
    };
    const picker = document.createElement("select");
    picker.id = "combo-" + action;
    picker.setAttribute("aria-label", label + " style");
    const tune = document.createElement("button");
    tune.id = "combo-" + action + "-tune";
    tune.textContent = "Tune";
    tune.setAttribute("aria-label", "Customize " + label);
    tune.onclick = () => edit(action);
    picker.onchange = () => {
      const doc = profile(),
        id = picker.value;
      if (id === "custom") return;
      doc.actions[action] = id ? normalized(styles[id].effect) : null;
      select(doc, action, true);
    };
    row.append(caption, mode, picker, tune);
    element("combo-actions").append(row);
  }
  // Pointer wobble has its own native spring contract. It is profile metadata,
  // never an inferred fifth shader action or a timed preview.
  let pointerConsentValue = null;
  const pointerReady =
    catalog.connection?.target === "standalone" &&
    catalog.connection.pointer?.activation_ready === true &&
    catalog.connection.pointer?.target_supported === true;
  for (const [id, preset] of Object.entries(catalog.pointer_presets)) {
    const option = document.createElement("option");
    option.value = id;
    option.textContent = preset.name;
    element("combo-pointer").append(option);
  }
  const pointerCustom = document.createElement("option");
  pointerCustom.value = "custom";
  pointerCustom.textContent = "Custom settings";
  element("combo-pointer").append(pointerCustom);
  const pointerKeys = ["strength", "damping", "frequency"];
  const pointerMatch = (settings) =>
    Object.entries(catalog.pointer_presets).find(([, preset]) =>
      [...pointerKeys, "sheet"].every((key) => preset.settings[key] === settings[key]),
    );
  function syncPointer(doc) {
    const settings = doc.pointer;
    if (settings?.strength > 0) rememberedPointer = { ...settings };
    element("combo-pointer-mode").value = !settings
      ? "preserve"
      : settings.strength === 0
        ? "off"
        : "style";
    element("combo-pointer").disabled = !settings || settings.strength === 0;
    const match = settings && pointerMatch(settings);
    element("combo-pointer").value = !settings
      ? ""
      : settings.strength === 0
        ? "disabled"
        : match?.[0] || "custom";
    element("pointer-description").textContent = !settings
      ? native
        ? sharedBase
          ? "Preserve whole-window wobble from your shared Niri configuration."
          : "Preserve whole-window wobble from this session's original saved baseline."
        : "Preserve the underlying desktop or shell whole-window wobble configuration."
      : settings.strength === 0
        ? "Disable whole-window wobble when these settings are applied."
        : match
          ? match[1].description
          : "Your custom spring response.";
    const movement = actionEffects(doc).movement;
    element("pointer-movement-note").hidden = !doc.fragment_motion;
    element("pointer-movement-note").textContent = element("pointer-movement-note").hidden
      ? ""
      : movement === "off"
        ? "Move is Off: fragment dragging and timed Move effects are disabled. Your fragment response is saved. Pointer wobble remains a separate choice."
        : (fragmentActive(doc)
            ? "Your continuous fragments take priority over whole-window wobble. "
            : "Your fragment response is saved but inactive for this Move choice. ") +
          "Pointer wobble Off does not stop continuous fragments. Set Move to Off to disable fragment dragging and timed Move effects.";
    for (const key of pointerKeys) {
      const input = element("pointer-" + key);
      input.min = catalog.pointer_limits[key][0];
      input.max = catalog.pointer_limits[key][1];
      input.value = (settings || catalog.pointer_defaults)[key];
      input.disabled = !settings || settings.strength === 0;
    }
    const sheet = element("pointer-sheet");
    sheet.checked = !!settings?.sheet;
    sheet.disabled = !settings || settings.strength === 0;
    const summary = !settings
      ? "Preserve"
      : settings.strength === 0
        ? "Off"
        : match?.[1].name || "custom";
    element("editor-pointer-summary").textContent =
      "Pointer wobble: " + summary + ". Try it from the Library or Preview combo.";
    element("try-pointer").disabled = !settings || settings.strength <= 0;
    element("pointer-export-note").hidden = element("pointer-kdl").hidden =
      !settings && !doc.actions?.movement && !doc.actions?.swap && !doc.fragment_motion;
    const consentValue = JSON.stringify(settings || null);
    if (pointerConsentValue !== consentValue) element("activate-pointer").checked = false;
    pointerConsentValue = consentValue;
    element("activate-pointer-label").hidden = !settings || !pointerReady;
    element("activate-pointer-text").textContent =
      settings?.strength === 0 ? "Apply pointer wobble disabled" : "Apply pointer wobble";
    return summary;
  }
  element("combo-pointer-mode").onchange = () => {
    const doc = profile(),
      mode = element("combo-pointer-mode").value;
    if (mode === "preserve") delete doc.pointer;
    else
      doc.pointer =
        mode === "off"
          ? { ...(doc.pointer || rememberedPointer || catalog.pointer_defaults), strength: 0 }
          : { ...(rememberedPointer || catalog.pointer_defaults) };
    select(core.normalizePreset(doc), "open");
  };
  element("combo-pointer").onchange = () => {
    const doc = profile(),
      id = element("combo-pointer").value;
    if (!id) delete doc.pointer;
    else if (id === "disabled")
      doc.pointer = { ...(doc.pointer || catalog.pointer_defaults), strength: 0 };
    else if (id === "custom") doc.pointer = { ...(doc.pointer || catalog.pointer_defaults) };
    else doc.pointer = { ...catalog.pointer_presets[id].settings };
    select(core.normalizePreset(doc), "open");
    element("pointer-tuning").open = id === "custom";
  };
  for (const key of pointerKeys)
    element("pointer-" + key).onchange = () => {
      const doc = profile();
      if (!doc.pointer) return;
      try {
        const value = element("pointer-" + key).value.trim();
        if (!value) throw new Error("Enter a value for " + key + ".");
        doc.pointer = core.normalizePointer({ ...doc.pointer, [key]: Number(value) });
        select(core.normalizePreset(doc), "open");
        element("error").textContent = "";
      } catch (error) {
        syncPointer(getDocument());
        element("error").textContent = error.message;
      }
    };
  element("pointer-sheet").onchange = () => {
    const doc = profile();
    if (!doc.pointer) return;
    doc.pointer = core.normalizePointer({
      ...doc.pointer,
      sheet: element("pointer-sheet").checked,
    });
    select(core.normalizePreset(doc), "open");
  };
  element("edit-pointer").onclick = () => {
    view(false);
    element("combo-options").open = true;
    element("pointer-settings").scrollIntoView({ block: "nearest" });
    element(element("combo-pointer").disabled ? "combo-pointer-mode" : "combo-pointer").focus();
  };
  for (const [id, collection] of Object.entries(catalog.collections)) {
    const option = document.createElement("option");
    option.value = id;
    option.textContent = collection.label;
    element("library-collection").append(option);
  }
  function cards() {
    const results = element("library-results"),
      scroll = results.scrollTop;
    const focused = results.contains(document.activeElement)
      ? { ...document.activeElement.dataset }
      : null;
    const group = element("library-collection").value,
      search = element("library-search").value.trim().toLowerCase(),
      entries =
        group === "customs"
          ? customs
          : group === "favorites"
            ? { ...builtins, ...customs }
            : builtins;
    const fits = (doc) =>
      browseAction === "combo"
        ? !!doc.actions || group === "customs"
        : !doc.actions &&
          (!["resize", "movement", "swap"].includes(browseAction) ||
            catalog.families[doc.effect.family][capabilityFor(browseAction)]);
    // A collection with nothing for this action would only be a dead end.
    for (const option of element("library-collection").options)
      if (Object.hasOwn(catalog.collections, option.value))
        option.hidden =
          option.value !== group &&
          !catalog.collections[option.value].styles.some((id) => fits(builtins[id]));
    const list = Object.entries(entries).filter(([id, doc]) => {
      if (!fits(doc)) return false;
      const effects = Object.values(actionEffects(doc)).filter(isStyle),
        text = [
          doc.name,
          id,
          catalog.profile_descriptions[id],
          ...effects.map((effect) => effect.family),
        ]
          .join(" ")
          .toLowerCase();
      if (search && !text.includes(search)) return false;
      if (search && group === "recommended") return true;
      if (group === "recommended" && ["movement", "swap"].includes(browseAction))
        return catalog.collections.movement.styles.includes(id);
      if (group === "recommended")
        return (
          Object.hasOwn(catalog.recommended_profiles, id) ||
          Object.hasOwn(catalog.recommended, id) ||
          Object.hasOwn(catalog.action_companions, id)
        );
      if (group === "favorites") return favorites().includes(id);
      return (
        !Object.hasOwn(catalog.collections, group) || catalog.collections[group].styles.includes(id)
      );
    });
    if (group === "recommended" || (group === "all" && browseAction === "combo")) {
      const order = Object.keys(catalog.recommended_profiles);
      list.sort(
        ([a], [b]) =>
          (order.includes(a) ? order.indexOf(a) : order.length) -
          (order.includes(b) ? order.indexOf(b) : order.length),
      );
    }
    // Keep fragments first across single styles; retain the curated ordering
    // inside other collections. Filtering never changes a user's current look.
    if (group === "all" && browseAction !== "combo")
      list.sort(
        ([, a], [, b]) =>
          Number(actionEffects(b).open?.family === "fragments") -
          Number(actionEffects(a).open?.family === "fragments"),
      );
    thumbnails?.clear();
    element("library-results").replaceChildren();
    const continuous =
      browseAction === "movement" && ["recommended", "all"].includes(group)
        ? Object.entries(fragmentChoices).filter(([id, choice]) =>
            [id, choice.name, "continuous fragments"].join(" ").toLowerCase().includes(search),
          )
        : [];
    element("library-empty").hidden = list.length + continuous.length > 0;
    element("library-empty").textContent = search
      ? "No looks match your search. Try another word or collection."
      : group === "customs"
        ? "Nothing saved yet. Choose a look, open Customize, then select Save to My looks."
        : group === "favorites"
          ? "No favorites yet. Select the star on a look to keep it here."
          : "No looks here for this action. Try another collection.";
    element("library-warning").textContent = [...new Set(warnings)].join(" ");
    for (const [id, choice] of continuous) {
      const button = document.createElement("button");
      button.className = "library-look";
      button.dataset.fragment = id;
      button.setAttribute(
        "aria-pressed",
        String(
          fragmentMatch(getDocument().fragment_motion)?.[0] === id &&
            equal(actionEffects(getDocument()).movement, choice.effect),
        ),
      );
      const name = document.createElement("strong");
      name.textContent = choice.name;
      const detail = document.createElement("small");
      detail.textContent = "Continuous fragments · " + choice.description;
      const art = document.createElement("span");
      art.className = "look-art";
      art.dataset.family = button.dataset.family = choice.effect.family;
      art.setAttribute("aria-hidden", "true");
      thumbnails?.show(art, choice.effect);
      button.append(art, name, detail);
      button.onclick = () => chooseFragment(id);
      element("library-results").append(button);
    }
    for (const [id, doc] of list) {
      const button = document.createElement("button");
      button.className = "library-look";
      button.dataset.style = id;
      button.setAttribute(
        "aria-pressed",
        String(
          browseAction === "combo"
            ? sameDocument(doc, getDocument())
            : !(browseAction === "movement" && fragmentActive(getDocument())) &&
                equal(actionEffects(getDocument())[browseAction], normalized(doc.effect)),
        ),
      );
      const name = document.createElement("strong");
      name.textContent = doc.name;
      const detail = document.createElement("small"),
        a = actionEffects(doc);
      detail.textContent = doc.actions
        ? catalog.profile_descriptions[id] ||
          `${isStyle(a.open) ? title(a.open.family) : title(actionMode(a.open))} opening · ${isStyle(a.close) ? title(a.close.family) : title(actionMode(a.close))} closing`
        : title(doc.effect.family) +
          (browseAction === "movement"
            ? " · Move material"
            : browseAction === "swap"
              ? " · Timed swap"
              : "");
      if (doc.fragment_motion)
        detail.textContent +=
          " · " + (fragmentMatch(doc.fragment_motion)?.[1].name || "Custom") + " fragment response";
      if (id.startsWith("custom-") && !Object.hasOwn(managed, id))
        detail.textContent += " · from shell";
      const art = document.createElement("span");
      art.className = "look-art";
      art.dataset.family = button.dataset.family = a.open?.family || doc.effect?.family || "custom";
      art.setAttribute("aria-hidden", "true");
      thumbnails?.show(
        art,
        // Pictures show a closing window, so a look is pictured by its closing.
        [a.close, a.open, a.resize, a.movement, a.swap].find(isStyle),
        doc.actions && (isStyle(a.open) || isStyle(a.close))
          ? { open: isStyle(a.open) && a.open, close: isStyle(a.close) && a.close }
          : undefined,
      );
      button.append(art, name, detail);
      button.onclick = () => {
        if (browseAction === "combo") select(core.normalizePreset(doc), "combo", true);
        else {
          const chosen = profile();
          chosen.actions[browseAction] = normalized(doc.effect);
          select(chosen, browseAction, true);
        }
      };
      const star = document.createElement("button");
      star.dataset.favorite = id;
      star.innerHTML =
        '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3l-5.6 2.9 1.1-6.2L3 9.6l6.2-.9z" /></svg>';
      star.setAttribute("aria-pressed", String(favorites().includes(id)));
      star.setAttribute(
        "aria-label",
        (favorites().includes(id) ? "Remove favorite " : "Favorite ") + doc.name,
      );
      star.onclick = () => {
        favorite(id);
        cards();
      };
      const row = document.createElement("div");
      row.className = "combo-row";
      row.append(button, star);
      element("library-results").append(row);
    }
    const everyLook = Object.values(builtins).filter(fits).length + Object.keys(continuous).length;
    element("library-see-all").hidden = group !== "recommended" || !!search;
    element("library-see-all").textContent =
      `See all ${everyLook} ${browseAction === "combo" ? "looks" : "styles"}`;
    const saved = selectedSaved();
    for (const id of ["copy-profile", "rename-profile", "remove-profile"])
      element(id).hidden = !saved;
    if (focused) {
      // Rebuilding cards must not strand keyboard users or jump a long catalog
      // back to its beginning after a selection or favorite changes.
      const key = ["style", "fragment", "favorite"].find((key) => focused[key]);
      if (key)
        [...results.querySelectorAll("button")]
          .find((button) => button.dataset[key] === focused[key])
          ?.focus({ preventScroll: true });
    }
    results.scrollTop = scroll;
  }
  function view(editor) {
    element("library-panel").hidden = false;
    element("library-actions").hidden = editor;
    element("action-picker").hidden = editor || element("customization-panel").hidden;
    element("action-customization").hidden = editor;
    element("editor-panel").hidden = !editor;
    element("show-library").setAttribute("aria-pressed", String(!editor));
    element("show-editor").setAttribute("aria-pressed", String(editor));
    document.documentElement.dataset.workspace = editor ? "editor" : "library";
    if (editor) {
      element("customization-panel").hidden = false;
      element("workspace-customize").setAttribute("aria-expanded", "true");
    }
  }
  function customize() {
    element("customization-panel").hidden = false;
    view(false);
    element("workspace-customize").setAttribute("aria-expanded", "true");
  }
  element("show-library").onclick = () => {
    view(false);
    sync();
  };
  element("show-editor").onclick = () => view(true);
  element("library-search").oninput = cards;
  element("library-see-all").onclick = () => {
    element("library-collection").value = "all";
    element("library-collection").onchange();
    element("library-results").scrollTop = 0;
    element("library-collection").focus({ preventScroll: true });
  };
  element("library-collection").onchange = () => {
    if (element("library-collection").value === "customs") browseAction = "combo";
    syncBrowse();
    cards();
  };
  function sameStyle() {
    const doc = profile(),
      chosen = element("combo-same").value,
      effect = Object.hasOwn(styles, chosen)
        ? normalized(styles[chosen].effect)
        : Object.values(doc.actions).find(isStyle) || normalized(catalog.presets.balanced);
    const unsupported = [];
    for (const action of Object.keys(actionNames)) {
      if (!isStyle(doc.actions[action])) continue;
      if (
        ["resize", "movement", "swap"].includes(action) &&
        !catalog.families[effect.family][capabilityFor(action)]
      ) {
        unsupported.push(actionNames[action]);
        continue;
      }
      doc.actions[action] = { ...effect };
    }
    select(doc, "open", true);
    if (unsupported.length)
      element("status").textContent =
        `${title(effect.family)} does not support ${unsupported.join(" and ")}. Their selected styles were kept.`;
  }
  element("combo-same").onchange = sameStyle;
  element("combo-mode").onchange = () => {
    if (element("combo-mode").value === "same") sameStyle();
    else element("combo-same").disabled = true;
  };
  element("combo-name").onchange = () => {
    const doc = getDocument();
    try {
      select(core.normalizePreset({ ...doc, name: element("combo-name").value.trim() }), "open");
      element("error").textContent = "";
    } catch (error) {
      element("combo-name").value = doc.name;
      element("error").textContent = error.message;
    }
  };
  const quick = createQuickTuning(catalog),
    quickLimits = catalog.quick_tuning.speed_limits,
    // Equal slider steps feel equal when each one scales the time by a share.
    speedToTime = (value) =>
      quickLimits[1] * Math.pow(quickLimits[0] / quickLimits[1], Number(value) / 100),
    timeToSpeed = (duration) =>
      (100 * Math.log(duration / quickLimits[1])) / Math.log(quickLimits[0] / quickLimits[1]),
    hueNames = [
      [15, "Red"],
      [42, "Orange"],
      [68, "Yellow"],
      [160, "Green"],
      [200, "Cyan"],
      [252, "Blue"],
      [290, "Violet"],
      [345, "Pink"],
      [361, "Red"],
    ],
    quickLabels = {
      intensity: (value) => Math.round(value) + "%",
      speed: (value) => (speedToTime(value) / 1000).toFixed(2) + " s",
      color: (value) => hueNames.find(([end]) => value < end)[1],
    },
    quickEdits = {
      intensity: (actions, value) => quick.setIntensity(actions, value / 100),
      speed: (actions, value) => quick.setDuration(actions, speedToTime(value)),
      color: (actions, value) => quick.setHue(actions, value),
    };
  function quickValue(control, text) {
    element("quick-" + control + "-value").textContent = text;
    element("quick-" + control).setAttribute("aria-valuetext", text);
  }
  for (const [control, change] of Object.entries(quickEdits)) {
    const input = element("quick-" + control);
    input.oninput = () => {
      input.style.setProperty("--hue", input.value);
      quickValue(control, quickLabels[control](Number(input.value)));
    };
    input.onchange = () => {
      const doc = profile();
      doc.actions = change(doc.actions, Number(input.value));
      select(doc, "combo", true);
    };
  }
  function syncQuick(actions) {
    const state = quick.read(actions),
      only = (names) =>
        names.length === 2 ? "" : names[0] === "open" ? " · opening" : " · closing";
    element("quick-intensity").disabled = !state.intensity;
    element("quick-intensity").value = state.intensity ? state.intensity.value * 100 : 0;
    quickValue(
      "intensity",
      state.intensity
        ? quickLabels.intensity(state.intensity.value * 100) + only(state.intensity.actions)
        : "Not used here",
    );
    element("quick-speed").disabled = !state.speed;
    element("quick-speed").value = state.speed ? timeToSpeed(state.speed.duration) : 0;
    quickValue(
      "speed",
      state.speed
        ? (state.speed.duration / 1000).toFixed(2) + " s" + only(state.speed.actions)
        : "Not used here",
    );
    element("quick-color-control").hidden = !state.color;
    if (state.color) {
      element("quick-color").value = state.color.hue;
      element("quick-color").style.setProperty("--hue", state.color.hue);
      quickValue(
        "color",
        (state.color.neutral ? "Neutral" : quickLabels.color(state.color.hue)) +
          only(state.color.actions),
      );
    }
  }
  let surpriseStatus = null;
  element("surprise-look").onclick = () => {
    const doc = profile(),
      result = quick.surprise(doc.actions);
    doc.actions = result.actions;
    doc.name = title(result.mood) + " surprise";
    select(core.normalizePreset(doc), "combo", true);
    element("status").textContent = surpriseStatus =
      `${title(result.open)} opening, ${title(result.close)} closing. ` +
      "Your other choices stay the same. Use Undo to go back.";
  };
  function invalidate({ schedule = true } = {}) {
    revision++;
    reviewRequest++;
    clearTimeout(reviewTimer);
    reviewTimer = null;
    review = null;
    autoReviewWanted = schedule;
    element("apply-selection").disabled = true;
    element("apply-selection").textContent = "Apply look";
    element("review-selection").hidden = true;
    element("cancel-review").hidden = true;
    element("review-files").replaceChildren();
    element("review-notes").textContent = "";
    element("review-file-details").hidden = true;
    element("apply-review").hidden = false;
    element("review-summary").textContent = !catalog.connection
      ? "This page previews looks without changing your desktop. Download one, or apply it from the installed Studio."
      : schedule
        ? "Getting this look ready…"
        : "Choose or customize a look to prepare your next change.";
    if (!listingReady && listingError) {
      reviewFailed(new Error(listingError));
      return;
    }
    scheduleReview();
  }
  function syncFragments(doc) {
    const response = doc.fragment_motion,
      match = fragmentMatch(response),
      movement = actionEffects(doc).movement;
    element("native-fragment-preset").value = response ? match?.[0] || "custom" : "";
    let description = response
      ? (match ? match[1].description : "Your custom fragment response.") + " "
      : "Timed movement uses the selected material without a continuous fragment response. ";
    if (response && !fragmentActive(doc))
      description +=
        movement === "off"
          ? "Move is Off. The response stays saved and becomes active again with a compatible Move style. "
          : movement === null
            ? "Move is Preserve. The response stays saved; the underlying desktop movement is used. "
            : "This material does not support continuous fragments. The response stays saved and becomes active again with a compatible Move style. ";
    description +=
      "Try fragment dragging previews an active response on a sample window. Desktop use requires the NiriFX session. JSON and My looks keep the complete recipe.";
    element("native-fragment-description").textContent = description;
    for (const key of Object.keys(fragmentControls)) {
      const input = element("fragment-response-" + key);
      input.value = (response || fragmentDefaults)[key];
      input.disabled = !response;
    }
    return response
      ? (match?.[1].name || "Custom") + (fragmentActive(doc) ? "" : " (saved, inactive)")
      : "Timed";
  }
  function sync() {
    invalidate();
    const doc = getDocument(),
      actions = actionEffects(doc),
      selectedStyles = Object.values(actions).filter(isStyle),
      sharedStyle = selectedStyles[0] || remembered.open || normalized(catalog.presets.balanced),
      same = selectedStyles.every((effect) => equal(sharedStyle, effect));
    // A customized look keeps its name until it is saved; say that it differs.
    const original = Object.values(builtins).find((look) => look.name === doc.name);
    element("selection-name").textContent =
      doc.name + (original && !sameDocument(original, doc) ? " (edited)" : "");
    syncPointer(doc);
    syncFragments(doc);
    syncQuick(actions);
    // The pairing note describes one result; any later change makes it stale.
    if (surpriseStatus && element("status").textContent === surpriseStatus)
      element("status").textContent = "";
    surpriseStatus = null;
    const selectedActions =
      isStyle(actions.open) && isStyle(actions.close)
        ? ["Opening + closing"]
        : Object.entries({ open: "Opening", close: "Closing" }).map(([action, label]) =>
            isStyle(actions[action])
              ? label
              : actions[action] === "off"
                ? label + " off"
                : label + " not changed",
          );
    const optionalActions = ["resize", "movement", "swap"].filter(
      (action) => actions[action] !== null,
    );
    for (const action of optionalActions)
      selectedActions.push(actionNames[action] + (actions[action] === "off" ? " off" : ""));
    if (doc.pointer)
      selectedActions.push("Pointer wobble" + (doc.pointer.strength === 0 ? " off" : ""));
    if (fragmentActive(doc)) selectedActions.push("Fragment dragging");
    if (doc.motion) selectedActions.push("Workspace and overview timing");
    if (optionalActions.length < 3 || !doc.pointer)
      selectedActions.push("Everything else stays as it is");
    // Offer the switch only where the running compositor can use it.
    const offerMovement =
      !native && movementReady && (actions.movement !== null || actions.swap !== null);
    element("activate-movement-label").hidden = !offerMovement;
    if (!offerMovement) element("activate-movement").checked = false;
    element("selection-actions").textContent = selectedActions.join(" · ");
    // A coordinated look suggests matching parts. They join only on request.
    const missing = missingCompanions(doc);
    element("add-companions").hidden = !missing.length;
    if (missing.length)
      element("add-companions").textContent =
        "Add matching " +
        new Intl.ListFormat("en", { type: "conjunction", style: "long" })
          .format(missing.map((key) => companionNames[key]))
          .replace(", and ", " and ");
    element("combo-name").value = doc.name;
    element("combo-mode").value = same ? "same" : "mixed";
    selectOptions(element("combo-same"), "open", sharedStyle);
    element("combo-same").disabled = !same;
    for (const action of Object.keys(actionNames)) {
      const value = actions[action],
        style = isStyle(value);
      if (style) remembered[action] = { ...value };
      element("combo-" + action + "-mode").value = actionMode(value);
      selectOptions(element("combo-" + action), action, style ? value : remembered[action]);
      element("combo-" + action).disabled = !style;
      element("combo-" + action + "-tune").disabled = !style;
    }
    syncBrowse();
    cards();
    scheduleReview();
  }
  async function post(path, body) {
    const response = await fetch(path, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-NiriFX-Token": catalog.connection.token,
      },
      body: JSON.stringify(body),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    return data;
  }
  async function listing() {
    listingReady = false;
    listingError = null;
    if (!catalog.connection) {
      managed = Object.fromEntries(
        Object.entries(customs).map(([id, document]) => [
          id,
          { document, expected: JSON.stringify(document) },
        ]),
      );
      cards();
      listingReady = true;
      return;
    }
    const response = await fetch("/library?token=" + encodeURIComponent(catalog.connection.token));
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    customs = data.customs;
    managed = data.managed;
    warnings = data.warnings;
    element("restore-selection").disabled = !data.restore;
    element("active-look").textContent = (native ? "Next login: " : "Active: ") + data.active_name;
    if (native) {
      nativeListing = data.native;
      nativeRestoreAvailable = data.restore;
      const live = nativeListing.live;
      element("native-session-help").textContent = sharedSelectionChanged()
        ? "Your selected setup changed. Save or export any draft edits, then close and reopen Studio to continue with that setup."
        : sharedBase
          ? "Normal Niri settings are shared with this setup. Sessions already using the shared files reload them automatically; other NiriFX sessions use them at the next login."
          : live?.ready
            ? "Apply your choices directly to this desktop and keep them for your next NiriFX login."
            : "Choose your effects here and select them for your next NiriFX login.";
      const selection = nativeListing.selection;
      element("native-base").textContent = sharedBase
        ? "Editing shared settings. Preserve follows your normal Niri configuration beneath the NiriFX effects."
        : "Editing bundle: " +
          nativeListing.base_bundle +
          ". Preserve inherits original baseline " +
          nativeListing.baseline_bundle +
          ".";
      element("native-selected").textContent =
        "Next login: " + sessionName(selection.selected, "Stock Niri");
      element("native-rollback").textContent =
        "Retained rollback: " +
        (Object.hasOwn(selection, "previous")
          ? sessionName(selection.previous, "Stock Niri")
          : "No previous selection");
      const running = nativeListing.running;
      element("native-running").textContent =
        "Running: " +
        (running.status === "matched"
          ? sharedBase
            ? "NiriFX; loaded effects not independently confirmed"
            : live && !live.ready
              ? "NiriFX; effects not confirmed"
              : sessionName(live?.loaded_bundle || running.bundle_id, "NiriFX session")
          : running.status === "external"
            ? "Another Niri session"
            : running.status === "offline"
              ? "No session detected"
              : "Not verified");
      element("native-running-detail").textContent =
        "Advertised running session: " +
        running.status +
        (running.bundle_id ? " · " + running.bundle_id : "") +
        ". " +
        running.detail +
        (live?.detail ? " " + live.detail : "");
      element("native-bundles").textContent =
        "Next-login bundle: " +
        (selection.selected || "None") +
        ". Retained rollback bundle: " +
        (Object.hasOwn(selection, "previous") ? selection.previous || "None" : "No history") +
        ".";
      element("native-reopen").disabled = !nativeListing.reopen;
      element("native-reopen-note").textContent = nativeListing.reopen
        ? "Reopen the saved choices without selecting or activating them."
        : nativeListing.recipe
          ? "This recipe uses another baseline. Relaunch Studio with that bundle as --native-base to edit it."
          : "This bundle has no editable recipe. Preserve keeps its existing configuration.";
      const selectedShared = nativeListing.shared_state?.selected === true;
      element("native-share").hidden = !nativeOptions.shared_config_configured || selectedShared;
      element("native-recovery").hidden = !nativeListing.recovery_available;
      element("native-shared-settings").hidden = false;
      element("native-config-mode").textContent = selectedShared
        ? "Normal Niri settings are shared"
        : "Using a saved copy of Niri settings";
      const sharedSource = nativeOptions.shared_config_path;
      element("native-shared-source").textContent = sharedSource
        ? `Normal Niri configuration: ${sharedSource}`
        : "No normal Niri configuration was connected when Studio opened.";
      element("native-shared-help").textContent = selectedShared
        ? "The selected NiriFX setup follows your normal settings. NiriFX manages separate effect files. Frozen recovery selects a saved copy for the next login while keeping your normal settings."
        : !nativeOptions.shared_config_configured
          ? "Changes made through your shell or normal Niri files do not reach this saved copy. Reopen Studio with your normal configuration to review sharing."
          : nativeListing.recipe
            ? "Changes made through your shell or normal Niri files do not reach this saved copy. Share settings to keep both sessions in sync. Review the connected files before applying; your unsaved draft is not used."
            : "Changes made through your shell or normal Niri files do not reach this saved copy. Choose your effects and apply them first, then review sharing the saved settings. Your unsaved draft is not used.";
      updateNativeButtons();
    }
    // Refreshing the list must not re-enable controls fenced by session setup.
    if (sessionSetupChanged) updateNativeButtons();
    cards();
    listingReady = true;
    scheduleReview();
  }
  function updateNativeButtons() {
    element("apply-selection").disabled = busy || !review;
    element("review-selection").disabled = busy;
    if (sessionSetupChanged) {
      for (const id of [
        "review-selection",
        "restore-selection",
        "apply-selection",
        "native-reopen",
        "native-share",
        "native-recovery",
      ])
        element(id).disabled = true;
      element("active-look").hidden = false;
      element("active-look").textContent = sessionMessage;
      return;
    }
    if (!native || !nativeListing) return;
    const changed = sharedSelectionChanged();
    element("review-selection").disabled = busy || changed;
    element("restore-selection").disabled = busy || changed || !nativeRestoreAvailable;
    element("apply-selection").disabled = busy || !review || (changed && !review.recovery);
    element("native-reopen").disabled = busy || changed || !nativeListing.reopen;
    element("native-share").disabled =
      busy || changed || !nativeListing.recipe || element("native-share").hidden;
    element("native-recovery").disabled = busy || element("native-recovery").hidden;
  }
  async function operation(work) {
    if (busy) return;
    busy = true;
    if (!review) autoReviewWanted = true;
    clearTimeout(reviewTimer);
    reviewTimer = null;
    reviewRequest++;
    element("library-actions").inert =
      element("library-panel").inert =
      element("editor-panel").inert =
      element("customization-panel").inert =
      element("preview-panel").inert =
      element("activation-controls").inert =
        true;
    element("error").textContent = "";
    for (const id of [
      "review-selection",
      "store-profile",
      "copy-profile",
      "rename-profile",
      "remove-profile",
      "restore-selection",
      "apply-selection",
      "native-reopen",
      "native-share",
      "native-recovery",
    ])
      element(id).disabled = true;
    try {
      await work();
    } catch (error) {
      invalidate({ schedule: false });
      reviewFailed(error);
    } finally {
      await listing().catch((error) => {
        reviewFailed(error);
      });
      busy = false;
      element("library-actions").inert =
        element("library-panel").inert =
        element("editor-panel").inert =
        element("customization-panel").inert =
        element("preview-panel").inert =
        element("activation-controls").inert =
          false;
      element("review-selection").disabled =
        element("store-profile").disabled =
        element("copy-profile").disabled =
        element("rename-profile").disabled =
        element("remove-profile").disabled =
          false;
      updateNativeButtons();
      scheduleReview();
    }
  }
  function currentSelection() {
    const doc = core.normalizePreset(getDocument()),
      actions = actionEffects(doc);
    return native
      ? { document: doc }
      : {
          document: doc,
          allow_resize: !!actions.resize,
          allow_movement:
            !!actions.movement &&
            catalog.connection.target === "standalone" &&
            element("activate-movement").checked,
          allow_pointer: !!doc.pointer && pointerReady && element("activate-pointer").checked,
        };
  }
  function canReview() {
    return (
      catalog.connection &&
      listingReady &&
      !busy &&
      !sessionSetupChanged &&
      !sharedSelectionChanged()
    );
  }
  function scheduleReview() {
    clearTimeout(reviewTimer);
    reviewTimer = null;
    if (!autoReviewWanted || review || !canReview()) return;
    reviewTimer = setTimeout(() => {
      reviewTimer = null;
      prepareReview();
    }, 250);
  }
  function reviewFailed(error) {
    review = null;
    if (!listingReady) listingError = error.message;
    element("review-file-details").hidden = true;
    element("error").textContent = error.message;
    element("review-summary").textContent =
      "This look is ready to preview. Its desktop changes could not be checked yet.";
    element("review-selection").hidden = false;
    element("review-selection").disabled = busy || sessionSetupChanged || sharedSelectionChanged();
    element("review-selection").textContent = "Check again";
    element("apply-selection").disabled = true;
  }
  async function prepareReview() {
    if (!canReview()) return;
    clearTimeout(reviewTimer);
    reviewTimer = null;
    autoReviewWanted = false;
    review = null;
    const reviewedRevision = revision,
      request = ++reviewRequest;
    element("apply-selection").disabled = true;
    element("review-selection").hidden = true;
    element("review-file-details").hidden = true;
    element("review-summary").textContent = "Getting this look ready…";
    element("error").textContent = "";
    try {
      const selection = currentSelection();
      const plan = await post("/review", selection);
      // A slower earlier request must never authorize a newer selection. The
      // exact normalized document and explicit consents are checked as well as
      // the revision, including edits from keyboard or imported documents.
      if (
        request !== reviewRequest ||
        revision !== reviewedRevision ||
        !canReview() ||
        !sameDocument(selection, currentSelection())
      )
        return;
      review = { selection, expected: plan.plan_sha256, revision: reviewedRevision };
      showReview(
        plan,
        (native && plan.activation === "config-written"
          ? "Update shared settings: "
          : native && plan.activation !== "live-and-next-login"
            ? "Select for next login: "
            : native
              ? "Apply "
              : "Ready to apply ") +
          selection.document.name +
          ". ",
      );
      updateNativeButtons();
    } catch (error) {
      if (request !== reviewRequest || revision !== reviewedRevision) return;
      reviewFailed(error);
    }
  }
  element("review-selection").onclick = async () => {
    if (busy || sessionSetupChanged || sharedSelectionChanged()) return;
    element("review-selection").disabled = true;
    try {
      if (!listingReady) await listing();
      await prepareReview();
    } catch (error) {
      reviewFailed(error);
    } finally {
      element("review-selection").disabled =
        busy || sessionSetupChanged || sharedSelectionChanged();
    }
  };
  function showReview(plan, message) {
    const chosen = actionEffects(getDocument());
    const leftOut = ["movement", "swap"]
      .filter((action) => needsSession(action) && isStyle(chosen[action]))
      .map((action) => actionNames[action]);
    const live = native && plan.activation === "live-and-next-login";
    const shared = native && plan.activation === "config-written";
    element("apply-selection").textContent = review?.shared
      ? "Share settings"
      : review?.recovery
        ? "Use recovery"
        : review?.rollback
          ? "Restore previous"
          : "Apply look";
    element("review-summary").textContent =
      message +
      (native
        ? shared
          ? "Update the shared configuration files. Sessions already using these files reload automatically; other NiriFX sessions use them at the next login. Studio cannot independently confirm what the running desktop loaded."
          : live
            ? "Update this desktop and your next NiriFX login. Your previous selection stays available for rollback."
            : "Your current desktop stays unchanged. The previous selection stays available for rollback."
        : (leftOut.length
            ? leftOut.join(" and ") + " effects need the NiriFX session and will not be applied. "
            : "") + "You can undo this at any time.");
    element("review-file-details").hidden = false;
    element("review-file-details").open = false;
    element("review-notes").hidden = !plan.notes.length;
    element("review-notes").textContent = plan.notes.join(" ");
    element("review-files").replaceChildren();
    for (const file of plan.changes) {
      const row = document.createElement("li");
      row.textContent = file.action + ": " + file.path;
      element("review-files").append(row);
    }
    if (!plan.changes.length && !live)
      element("review-summary").textContent = shared
        ? "Shared configuration files already match these choices. Running settings have not been independently confirmed."
        : native
          ? "This next-login selection is already stored. The running session stays unchanged."
          : "This look is already applied.";
    element("apply-review").hidden = false;
    element("cancel-review").hidden = !(review?.shared || review?.recovery || review?.rollback);
    if (review?.shared || review?.recovery || review?.rollback)
      document.dispatchEvent(new Event("nirifx:review"));
  }
  function nativeResultMessage(result, { adopted, recovered }) {
    if (recovered)
      return "Selected frozen recovery for your next NiriFX login. Normal Niri settings were not changed. Save any draft edits, then close and reopen Studio.";
    if (adopted)
      return "Shared saved configuration files updated. Sessions already using these files reload automatically; other NiriFX sessions use them at the next login. The running desktop has not been independently confirmed. Your draft is unchanged. Save or export it, then close and reopen Studio.";
    if (result.activation === "config-written")
      return "Updated shared configuration files. Sessions already using these files reload automatically; other NiriFX sessions use them at the next login. The running desktop has not been independently confirmed.";
    if (result.live?.status === "applied")
      return "Applied to this desktop and saved for your next NiriFX login.";
    if (result.live && ["failed", "unconfirmed", "unavailable"].includes(result.live.status))
      return "Saved for next login. The desktop update was not confirmed. " + result.live.detail;
    return result.selection?.selected === null
      ? "No managed version is selected. Your current session stays unchanged. Choose stock Niri at the next login."
      : "Selected for next login. Your current session stays unchanged. Log out when ready and choose NiriFX.";
  }
  element("apply-selection").onclick = () =>
    operation(async () => {
      if (!review) throw new Error("Wait for this look's desktop changes to be checked.");
      if (
        review.selection &&
        (review.revision !== revision || !sameDocument(review.selection, currentSelection()))
      )
        throw new Error("Your look changed. Check its desktop changes again before applying.");
      const adopted = review.shared,
        recovered = review.recovery;
      const result = adopted
        ? await post("/shared-apply", { expected: review.expected })
        : recovered
          ? await post("/recovery-apply", { expected: review.expected })
          : review.rollback
            ? await post("/rollback-apply", { expected: review.expected })
            : await post("/apply", { selection: review.selection, expected: review.expected });
      if (adopted || recovered) nativeSetupChanged = true;
      invalidate({ schedule: false });
      const message = native
        ? nativeResultMessage(result, { adopted, recovered })
        : "Applied. Use Undo last apply to return to your earlier settings.";
      element("status").textContent = message;
      element("review-summary").textContent = message;
    });
  element("cancel-review").onclick = () => invalidate({ schedule: false });
  element("native-share").onclick = () =>
    operation(async () => {
      const reviewedRevision = revision;
      const plan = await post("/shared-review", {});
      if (revision !== reviewedRevision)
        throw new Error("Selection changed. Review sharing again.");
      review = { shared: true, expected: plan.plan_sha256 };
      showReview(plan, "Share saved settings. Your unsaved Studio draft is not used or changed. ");
    });
  element("native-recovery").onclick = () =>
    operation(async () => {
      const reviewedRevision = revision;
      const plan = await post("/recovery-review", {});
      if (revision !== reviewedRevision)
        throw new Error("Selection changed. Review recovery again.");
      review = { recovery: true, expected: plan.plan_sha256 };
      showReview(
        plan,
        "Select frozen recovery for the next login. Your normal Niri settings and unsaved Studio draft stay unchanged. ",
      );
    });
  function suggestedCopy(name) {
    for (let index = 1; ; index++) {
      const suffix = " copy" + (index > 1 ? " " + index : "");
      const candidate = name.slice(0, 48 - suffix.length).trimEnd() + suffix;
      if (!Object.hasOwn(customs, profileId(candidate))) return candidate;
    }
  }
  function profileDialog(action) {
    if (busy) return;
    const saved = selectedSaved();
    if (["rename", "remove"].includes(action) && !saved) return;
    let document;
    try {
      document = core.normalizePreset(getDocument());
    } catch (error) {
      element("error").textContent = error.message;
      return;
    }
    pendingProfile = { action, document, saved, entries: structuredClone(managed) };
    const input = element("profile-save-name");
    input.value = action === "copy" ? suggestedCopy(document.name) : document.name;
    input.required = action !== "remove";
    element("profile-dialog-name").hidden = action === "remove";
    element("profile-dialog-error").textContent = "";
    updateProfileDialog();
    element("profile-dialog").showModal();
    if (action !== "remove") input.select();
  }
  function updateProfileDialog() {
    const { action, document, entries } = pendingProfile;
    const exists = Object.hasOwn(entries, profileId(element("profile-save-name").value.trim()));
    element("profile-dialog-title").textContent =
      action === "remove"
        ? "Remove " + document.name + "?"
        : action === "rename"
          ? "Rename saved look"
          : action === "copy"
            ? "Save a copy"
            : "Save to My looks";
    element("profile-confirm").textContent =
      action === "remove"
        ? "Remove from My looks"
        : action === "rename"
          ? "Rename look"
          : exists && action === "save"
            ? "Replace saved look"
            : "Save look";
    element("profile-dialog-help").textContent =
      action === "remove"
        ? "This removes the Library copy only. Your active effects and shell presets stay available. Export JSON first if you want to keep a copy."
        : action === "rename"
          ? "Rename this Library copy. Your active effects and shell presets keep their current names."
          : exists && action === "save"
            ? "A saved profile already uses this name. Replacing it updates the Library copy only; your active effects stay the same."
            : "Keep an editable Library copy. Your active effects stay the same.";
    if (document.fragment_motion && ["save", "copy"].includes(action))
      element("profile-dialog-help").textContent +=
        " My looks and exported JSON keep the complete recipe, including continuous fragment response.";
  }
  for (const [id, action] of Object.entries({
    "store-profile": "save",
    "copy-profile": "copy",
    "rename-profile": "rename",
    "remove-profile": "remove",
  }))
    element(id).onclick = () => profileDialog(action);
  element("profile-save-name").oninput = () => {
    element("profile-dialog-error").textContent = "";
    updateProfileDialog();
  };
  element("profile-cancel").onclick = () => element("profile-dialog").close();
  element("profile-dialog").onclose = () => {
    // Browsers queue close events. A previous dialog may finish closing after
    // another operation has opened; preserve that new operation's context.
    if (!element("profile-dialog").open) pendingProfile = null;
  };
  element("profile-form").onsubmit = (event) => {
    event.preventDefault();
    const input = element("profile-save-name");
    operation(async () => {
      element("profile-confirm").disabled = true;
      try {
        const { action, document: original, saved, entries } = pendingProfile;
        const document =
          action === "remove"
            ? original
            : core.normalizePreset({ ...original, name: input.value.trim() });
        const id = profileId(document.name),
          previous = entries[id];
        if ((action === "copy" || (action === "rename" && id !== saved[0])) && previous)
          throw new Error("That name already belongs to a saved profile. Choose another.");
        if (catalog.connection) {
          if (["rename", "remove"].includes(action))
            await post("/profiles", {
              action,
              id: saved[0],
              expected: saved[1].expected,
              ...(action === "rename" ? { name: document.name } : {}),
            });
          else await post("/store", { document, expected: previous?.expected ?? null });
        } else {
          // Read again before writing so another tab's newer profiles survive.
          // Only the selected name is replaced, renamed or removed.
          const next = JSON.parse(localStorage.getItem("nirifx-my-profiles") || "{}");
          if (!next || typeof next !== "object" || Array.isArray(next))
            throw new Error(
              "Browser profiles could not be read. Export JSON before clearing browser storage.",
            );
          const sourceId = saved && ["rename", "remove"].includes(action) ? saved[0] : id;
          const expected =
            saved && ["rename", "remove"].includes(action)
              ? saved[1].expected
              : (previous?.expected ?? null);
          const observed = Object.hasOwn(next, sourceId)
            ? JSON.stringify(core.normalizePreset(next[sourceId]))
            : null;
          if (
            observed !== expected ||
            (action === "rename" && id !== sourceId && Object.hasOwn(next, id))
          )
            throw new Error("Saved profile changed in another tab. Reload before trying again.");
          if (
            !Object.hasOwn(next, id) &&
            action !== "remove" &&
            action !== "rename" &&
            Object.keys(next).length >= 100
          )
            throw new Error("My looks is full. Remove a profile or export JSON.");
          if (["remove", "rename"].includes(action)) delete next[sourceId];
          if (action !== "remove") next[id] = document;
          localStorage.setItem("nirifx-my-profiles", JSON.stringify(next));
          readBrowserProfiles();
        }
        if (saved && ["rename", "remove"].includes(action) && favorites().includes(saved[0]))
          favorite(saved[0], action === "rename" ? id : null);
        element("profile-dialog").close();
        if (action !== "remove") select(document, "open");
        element("status").textContent =
          (action === "remove" ? "Removed " : action === "rename" ? "Renamed to " : "Saved ") +
          document.name +
          ". Your active look stays the same.";
      } catch (error) {
        element("profile-dialog-error").textContent = error.message;
      } finally {
        element("profile-confirm").disabled = false;
      }
    });
  };
  element("restore-selection").onclick = () =>
    operation(async () => {
      if (native) {
        const reviewedRevision = revision;
        const plan = await post("/rollback-review", {});
        if (revision !== reviewedRevision)
          throw new Error("Selection changed. Review rollback again.");
        review = { rollback: true, expected: plan.plan_sha256 };
        showReview(
          plan,
          plan.activation === "config-written"
            ? "Restore shared effects. "
            : plan.activation === "live-and-next-login"
              ? "Restore your previous effects. "
              : "Restore the previous next-login selection. ",
        );
        return;
      }
      await post("/restore", {});
      invalidate({ schedule: false });
      element("status").textContent = "Restored previous settings.";
      element("review-summary").textContent =
        "Restored your previous settings. Your preview is unchanged.";
    });
  element("native-reopen").onclick = () => {
    if (busy || !nativeListing?.reopen) return;
    select(nativeListing.recipe.document, "open");
    document.dispatchEvent(new Event("nirifx:review"));
    element("status").textContent =
      "Reopened your saved choices. Review any edits before applying them.";
  };
  element("native-session").hidden = !native;
  if (native) {
    element("active-look").hidden = false;
    element("restore-selection").textContent = "Undo last apply";
    element("native-reopen").textContent = "Reopen saved choices";
    document.querySelector('[data-mode="movement"] small').textContent = "shader preview";
    element("pointer-kdl").textContent = "Export NiriFX session config";
  }
  element("movement-availability").textContent = native
    ? "Move controls normal movement and dragging. Swap overrides explicit left/right window swaps. Use Try fragment dragging to preview a continuous response on the sample window."
    : catalog.connection?.target === "standalone"
      ? "Movement can be designed here. Applying it requires a matching NiriFX session with action-preservation support and verified running support."
      : catalog.connection
        ? "Movement can be designed and saved here. This integration applies selected opening, closing and resize overrides only."
        : "Preview movement and save it in JSON. Stock Niri config exports include selected opening, closing and resize overrides only.";
  element("activation-controls").hidden = !catalog.connection;
  element("apply-selection").hidden = !catalog.connection;
  element("restore-selection").hidden = !catalog.connection;
  element("export").textContent = "Download look";
  element("export").classList.toggle("button-primary", !catalog.connection);
  element("export").classList.toggle("button-secondary", !!catalog.connection);
  element("activate-movement").onchange = invalidate;
  element("activate-pointer").onchange = invalidate;
  element("pointer-availability").textContent = !catalog.connection
    ? "Save pointer settings here, then use the local app with a verified pointer-enabled compositor to apply them."
    : native
      ? "Pointer wobble choices are validated against your NiriFX build. Review shows whether they can be applied to this desktop or saved for your next login."
      : pointerReady
        ? "This running compositor supports pointer wobble. Select settings, then explicitly enable them in Review & apply."
        : catalog.connection.pointer?.target_detail ||
          "Pointer activation requires the standalone target and a verified running pointer extension. These settings can still be saved and exported.";
  view(
    catalog.connection?.view === "editor" ||
      new URLSearchParams(location.hash.slice(1)).has("style") ||
      new URLSearchParams(location.search).has("preset"),
  );
  sync();
  listing().catch((error) => {
    reviewFailed(error);
  });
  return {
    sync,
    customize,
    browseLooks({ saved = false } = {}) {
      browseAction = "combo";
      element("library-collection").value = saved ? "customs" : "recommended";
      element("library-search").value = "";
      view(false);
      syncBrowse();
      cards();
    },
    edit: () => view(true),
    sessionChanged({ uncertain = false, recovery = false } = {}) {
      sessionSetupChanged = true;
      sessionMessage = recovery
        ? "Applying effects is locked until the NiriFX session is recovered. You can still edit, save and export."
        : uncertain
          ? "Session setup needs checking. Save your draft and reopen Studio to check the selection before applying effects."
          : "Session updated. Save your draft and reopen Studio before applying effects.";
      invalidate();
      updateNativeButtons();
    },
  };
}
