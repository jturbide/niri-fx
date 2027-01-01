#!/usr/bin/env python3
"""Build a static, click-to-play gallery from the checked recording manifests."""

import argparse
import base64
import hashlib
import html
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from niri_fx.agent import parameter_info
from niri_fx.catalog import (
    COLLECTIONS,
    PROFILE_RECIPES,
    PROFILES,
    RECOMMENDED,
    collection_names,
    title,
)
from niri_fx.catalog import (
    families as style_families,
)
from niri_fx.documents import MAX_DOCUMENT_BYTES, effect_document, load_document, parse_document
from niri_fx.effects import FAMILIES, PRESETS, Effect
from niri_fx.motion import MOTION_PACKS, SPRING_LIMITS
from niri_fx.profiles import Profile
from scripts.lib.pointer_wobble import PRESETS as POINTER_PRESETS
from scripts.lib.pointer_wobble import render_example

OUT = ROOT / "docs/gallery"
STUDIO = "https://jturbide.github.io/niri-fx/studio/"
REFERENCE = ROOT / "docs/presets.md"
SETTINGS = ROOT / "docs/settings.md"
KINDS = {
    "shader": "Studio preview",
    "stock": "Normal Niri",
    "experimental": "NiriFX session",
    "workflow": "Screen recording",
    "concept": "Simulation",
}


def settings(clip, stem):
    """Offer the actual recorded settings, including independent profile actions."""
    panels = clip.get("panels") or (
        [clip] if "effect" in clip or "preset" in clip or "source" in clip else []
    )
    variants = []
    defaults = asdict(Effect())
    for index, panel in enumerate(panels):
        identifier = stem if len(panels) == 1 else f"{stem}-{index + 1}"
        if "source" in panel:
            name, _, effect = parse_document(load_document(ROOT / panel["source"]))
        else:
            name = panel.get("label", panel.get("preset", identifier)).replace("-", " ").title()
            # Comparison captions may contain punctuation unsuitable for a preset
            # registry name. The recording ID remains a stable, portable fallback.
            name = (
                name
                if all(c.isascii() and (c.isalnum() or c in " _-") for c in name)
                else identifier
            )
            name = name[:48]
            effect = Effect(**panel["effect"]) if "effect" in panel else PRESETS[panel["preset"]]
            if "opening_effect" in panel:
                effect = Profile(Effect(**panel["opening_effect"]), effect)
        doc = effect_document(name, effect)
        parse_document(doc)

        def compact(values):
            return (
                values
                if values is None or values == "off"
                else {k: v for k, v in values.items() if v != defaults[k]}
            )

        payload = dict(doc)
        if isinstance(effect, Profile):
            payload["actions"] = {k: compact(v) for k, v in doc["actions"].items()}
        else:
            payload["effect"] = compact(doc["effect"])
        raw = json.dumps(payload, separators=(",", ":")).encode()
        assert len(raw) <= MAX_DOCUMENT_BYTES
        encoded = base64.urlsafe_b64encode(raw).decode().rstrip("=")
        preview_mode = "movement" if stem.startswith("native-swap") else clip.get("mode")
        preview = (
            f"&mode={preview_mode}&action={preview_mode}"
            if preview_mode in {"resize", "movement"}
            else ""
        )
        filename = f"nirifx-{identifier}.json"
        builtin = next((name for name, value in PROFILES.items() if value == effect), None)
        selection = f"--profile {builtin}" if builtin else f"--custom ./{filename}"
        command = f"python3 -m niri_fx studio {selection} --target standalone"
        variants.append(
            {
                "name": name,
                "filename": filename,
                "document": doc,
                "url": STUDIO + "#style=" + encoded + preview,
                "command": command,
            }
        )
    return variants


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pointer_settings(clip):
    """Pointer recordings link to native configuration, not portable Studio JSON."""
    name = clip.get("pointer_preset")
    if name is None:
        return None
    preset = POINTER_PRESETS[name]
    if clip.get("pointer_wobble") != preset.wobble.settings():
        raise ValueError(f"Recorded pointer settings changed: {name}")
    source = ROOT / f"examples/experimental/pointer-wobble-{name}.kdl"
    document = render_example(name)
    if source.read_text() != document:
        raise ValueError(f"Pointer example changed: {name}")
    return {
        "filename": f"nirifx-pointer-{name}.kdl",
        "document": document,
        "command": f"python3 scripts/nested-demo.py --pointer-wobble {name}",
    }


def entries():
    clips = []
    for manifest in ("manifest", "native-manifest", "scenario-manifest"):
        for clip in json.loads((ROOT / f"docs/gifs/{manifest}.json").read_text())["clips"]:
            stem = Path(clip["file"]).stem
            title = stem.removeprefix("preset-").removeprefix("profile-").replace("-", " ").title()
            families = {clip["effect"].get("family", "fragments")} if "effect" in clip else set()
            for panel in clip.get("panels", []):
                families.add(panel["effect"].get("family", "fragments"))
                if "opening_effect" in panel:
                    families.add(panel["opening_effect"].get("family", "fragments"))
            kind = "shader"
            action = clip.get("mode", "workflow")
            if stem.startswith("native-"):
                kind, action = (
                    "experimental",
                    "swap" if "swap" in stem else clip.get("mode", "interruption"),
                )
            elif stem.startswith("stock-"):
                kind, action = "stock", clip.get("mode", "effect")
            elif action in {"move", "swap"}:
                kind = "concept"
            elif stem.startswith("workflow-"):
                kind = "workflow"
            resolved_settings = settings(clip, stem)
            pointer = pointer_settings(clip)
            if pointer:
                families.add("elastic")
                title = "Pointer Wobble: " + POINTER_PRESETS[clip["pointer_preset"]].name
            for variant in resolved_settings:
                families.update(style_families(parse_document(variant["document"])[2]))
            starter = (
                RECOMMENDED.get(stem.removeprefix("preset-"), "")
                if stem.startswith("preset-")
                else ""
            )
            pairing = stem.startswith("profile-") and stem.removeprefix("profile-") in PROFILES
            clips.append(
                {
                    "id": stem,
                    "title": title,
                    "file": clip["file"],
                    "families": sorted(families),
                    "kind": kind,
                    "action": action,
                    "settings": resolved_settings,
                    "pointer": pointer,
                    "starter": starter,
                    "pairing": pairing,
                    "groups": collection_names(
                        stem.removeprefix("preset-").removeprefix("profile-")
                    ),
                }
            )
    # Fragments first, then other effect families; workflows stay discoverable.
    order = list(FAMILIES)
    return sorted(
        clips,
        key=lambda c: (
            min((order.index(f) for f in c["families"]), default=len(order)),
            not bool(c["starter"]),
            list(RECOMMENDED).index(c["id"].removeprefix("preset-"))
            if c["starter"]
            else len(RECOMMENDED),
            not c["id"].startswith("preset-"),
            c["title"],
        ),
    )


def catalog_recordings(clips):
    """Every named style needs one faithful recording and portable download.

    Reject duplicate IDs before generating HTML anchors. Compare resolved action
    data rather than captions, which can differ without changing a preset.
    """
    by_id = {clip["id"]: clip for clip in clips}
    if len(by_id) != len(clips):
        raise ValueError("Recording IDs must be unique")
    for prefix, styles in (("preset", PRESETS), ("profile", PROFILES)):
        for name, style in styles.items():
            identifier = f"{prefix}-{name}"
            clip = by_id.get(identifier)
            if clip is None or len(clip["settings"]) != 1:
                raise ValueError(f"Catalog style needs one recording and download: {identifier}")
            if parse_document(clip["settings"][0]["document"])[2] != style:
                raise ValueError(f"Recorded settings differ from catalog style: {identifier}")
    return by_id


def preset_reference(clips):
    """A lightweight reference generated alongside the visual gallery."""
    recordings = catalog_recordings(clips)
    lines = [
        "# Presets and looks",
        "",
        "<!-- Generated by scripts/build-gallery.py. Do not edit. -->",
        "",
        f"All **{len(PRESETS)} presets** and **{len(PROFILES)} ready-made looks**. A preset is one effect; a look pairs",
        "an opening with a closing. To see them moving side by side, open the",
        "[gallery](https://jturbide.github.io/niri-fx/gallery/). To try one by name:",
        "",
        "```sh",
        "niri-fx studio --preset balanced",
        "niri-fx studio --profile geometric-flow",
        "```",
        "",
        "Open and close effects work in normal Niri. Resize is never turned on by a preset.",
        "Move and swap need the [NiriFX session](session.md).",
        "",
        "| Family | Presets | Resize | Move and swap |",
        "| --- | ---: | --- | --- |",
    ]
    for family, capabilities in FAMILIES.items():
        count = sum(style.family == family for style in PRESETS.values())
        lines.append(
            f"| [{capabilities['label']}](#{family}) | {count} | "
            f"{'Yes' if capabilities['resize'] else 'No'} | "
            f"{'Yes' if capabilities['movement'] else 'No'} |"
        )

    def links(identifier):
        filename = recordings[identifier]["settings"][0]["filename"]
        return f"[GIF](gifs/{identifier}.gif) | [JSON](gallery/presets/{filename})"

    for family, capabilities in FAMILIES.items():
        lines.extend(
            [
                "",
                f"## {capabilities['label']}",
                "",
                "| Preset | Name | Open / close (ms) | Preview | Settings |",
                "| --- | --- | --- | --- | --- |",
            ]
        )
        for name, style in PRESETS.items():
            if style.family == family:
                lines.append(
                    f"| `{name}` | {title(name)} | {style.open_ms} / {style.close_ms} | "
                    + links(f"preset-{name}")
                    + " |"
                )
    lines.extend(
        [
            "",
            "## Looks",
            "",
            "To make your own, see [Studio](studio.md#choose-an-effect-for-each-action). Looks marked",
            "**Yes** also change [workspace and overview timing](effects.md#workspaces-and-overview).",
            "",
            "| Look | Opens with | Closes with | Open / close (ms) | Workspace timing | Preview | Settings |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for name, style in PROFILES.items():
        opening, closing, _ = PROFILE_RECIPES[name]
        lines.append(
            f"| `{name}` | {title(opening)} | {title(closing)} | "
            f"{style.open.open_ms} / {style.close.close_ms} | {'Yes' if style.motion else 'No'} | "
            + links(f"profile-{name}")
            + " |"
        )
    return "\n".join(lines) + "\n"


def settings_reference():
    """Every option, from the metadata that validation, the CLI and Studio use."""
    info = parameter_info()

    def cell(value):
        return str(value).replace("|", "\\|")

    def limits(low, high, choices, unit):
        if choices:
            return ", ".join(f"`{choice}`" for choice in choices)
        separator = "" if unit in {"°", "×"} or unit.startswith(" ") else " " if unit else ""
        return f"{low} to {high}{separator}{unit}"

    def options(selected):
        rows = ["| Option | Label | Values | Default |", "| --- | --- | --- | --- |"]
        for name, spec in selected:
            flag = "--" + name.replace("_", "-")
            if spec["type"] == "boolean":
                flag, values = f"{flag}`, `--no-{name.replace('_', '-')}", "on or off"
                default = "on" if spec["default"] else "off"
            else:
                low, high = spec["limits"] or (None, None)
                values = limits(low, high, spec["choices"], spec["unit"])
                default = f"`{spec['default']}`"
            rows.append(f"| `{flag}` | {cell(spec['label'])} | {values} | {default} |")
        return rows

    effects = info["effects"]
    lines = [
        "# Settings",
        "",
        "<!-- Generated by scripts/build-gallery.py. Do not edit. -->",
        "",
        "Every option, with its range and default. In Studio they are under **Customize**. On the",
        "command line, add them to a preset:",
        "",
        "```sh",
        "niri-fx render --preset balanced --particles 400 --gravity down",
        "```",
        "",
        "In a JSON file, write the same name with underscores, such as `close_ms`. Presets set their",
        "own values, so the default applies only when nothing else does.",
        "",
        "- [All effects](#all-effects)",
    ]
    lines += [f"- [{spec['label']}](#{family})" for family, spec in FAMILIES.items()]
    lines += [
        "- [Continuous fragments](#continuous-fragments)",
        "- [Pointer wobble](#pointer-wobble)",
        "- [Workspace timing](#workspace-timing)",
        "",
        "## All effects",
        "",
    ]
    lines += options((name, spec) for name, spec in effects.items() if not spec["families"])
    for family, capabilities in FAMILIES.items():
        lines += ["", f"## {capabilities['label']}", ""]
        lines += options(
            (name, spec) for name, spec in effects.items() if family in spec["families"]
        )

    lines += [
        "",
        "## Continuous fragments",
        "",
        "For [dragging](effects.md#drag) in the NiriFX session. A saved look keeps all of them in",
        "`fragment_motion`. On the command line, choose a preset with `profile --fragment-preset`.",
        "",
        "| Setting | Values | Default |",
        "| --- | --- | --- |",
    ]
    for name, spec in info["fragment_motion"]["controls"].items():
        values = limits(spec["minimum"], spec["maximum"], spec["choices"], spec["unit"])
        if spec["exclusive_min"]:
            values = "above " + values.replace(" to ", ", up to ")
        lines.append(f"| `{name}` | {values} | `{spec['default']}` |")

    pointer = info["pointer"]
    lines += [
        "",
        "## Pointer wobble",
        "",
        "For [dragging](effects.md#drag) in the NiriFX session. A saved look keeps them in `pointer`.",
        "On the command line, choose a preset with `profile --pointer`. A strength of 0 turns it off.",
        "",
        "| Setting | Values | Default |",
        "| --- | --- | --- |",
    ]
    for name, (low, high) in pointer["limits"].items():
        lines.append(f"| `{name}` | {low} to {high} | `{pointer['defaults'][name]}` |")
    lines.append(
        "| `sheet` | `true` or left out: ripple like cloth instead of bending as one piece | left out |"
    )
    lines += [
        "",
        "With `sheet` and an Elastic resize, the same cloth also bends when the window changes size.",
    ]

    lines += [
        "",
        "## Workspace timing",
        "",
        "Niri springs for `workspace`, `camera` and `overview`, saved in `motion`. Each spring has a",
        "`damping_ratio` ("
        + limits(*SPRING_LIMITS["damping_ratio"], None, "")
        + "), a `stiffness` ("
        + limits(*SPRING_LIMITS["stiffness"], None, "")
        + ") and an `epsilon`",
        f"({SPRING_LIMITS['epsilon'][0]:f}".rstrip("0")
        + f" to {SPRING_LIMITS['epsilon'][1]}). Choose a preset with `profile --desktop-motion`:",
        "",
        "| Preset | Workspace | Camera | Overview |",
        "| --- | --- | --- | --- |",
    ]
    for name, motion in MOTION_PACKS.items():
        springs = " | ".join(
            f"{spring.damping_ratio} / {spring.stiffness}"
            for spring in (motion.workspace, motion.camera, motion.overview)
        )
        lines.append(f"| `{name}` | {springs} |")
    lines += ["", "The columns show damping ratio / stiffness."]
    return "\n".join(lines) + "\n"


def difference(first, second):
    from PIL import ImageChops, ImageStat

    return sum(ImageStat.Stat(ImageChops.difference(first, second)).mean)


def telling_frame(animation):
    """Find the frame that shows an effect: well under way, with the window still readable.

    Among the frames where nothing moves, the most detailed one shows the whole
    window and the plainest one shows the desktop after it closed.
    """
    from PIL import ImageStat

    frames = []
    for index in range(animation.n_frames):
        animation.seek(index)
        frames.append(animation.convert("RGB").resize((100, 70)))
    steps = [difference(*pair) for pair in zip(frames, frames[1:], strict=False)]
    if not steps:
        return 0
    still = [index for index, step in enumerate(steps) if step < 0.35] or [0]
    detail = {index: sum(ImageStat.Stat(frames[index]).stddev) for index in still}
    window, desktop = (frames[choose(detail, key=detail.get)] for choose in (max, min))
    span = difference(window, desktop)
    if span < 2:  # The window never leaves, as in a resize: show the fastest moment.
        return max(range(len(steps)), key=steps.__getitem__)

    def distance(index):
        changed, remaining = (difference(frames[index], end) for end in (window, desktop))
        clear = min(changed, remaining) > 0.12 * span
        return (not clear, abs(changed / (changed + remaining + 0.01) - 0.42))

    return min(range(len(frames)), key=distance)


def save_poster(source, poster):
    from PIL import Image

    with Image.open(source) as animation:
        animation.seek(telling_frame(animation))
        frame = animation.convert("RGB")
        frame.thumbnail((400, 280))
        frame.save(poster, quality=78, method=6)


def document(clips):
    collection_options = "".join(
        f'<option value="{key}">{html.escape(value["label"])}</option>'
        for key, value in COLLECTIONS.items()
    )
    collection_buttons = "".join(
        f'<button type="button" data-collection="{key}">{html.escape(value["label"])}</button>'
        for key, value in COLLECTIONS.items()
    )
    options = "".join(
        f'<option value="{name}">{spec["label"]}</option>' for name, spec in FAMILIES.items()
    )
    kinds = "".join(f'<option value="{key}">{label}</option>' for key, label in KINDS.items())
    cards = []
    for clip in clips:
        name, title = clip["id"], html.escape(clip["title"])
        # Stable content URLs refresh regenerated GIFs/posters through browser
        # caches while unchanged examples remain cacheable across deployments.
        version = digest(ROOT / clip["file"])[:16]
        poster_url = f"posters/{name}.webp?v={version}"
        animation_url = f"../gifs/{name}.gif?v={version}"
        families = " ".join(clip["families"])
        labels = " · ".join(FAMILIES[f]["label"] for f in clip["families"]) or "Workflow"
        controls, extras = [], []
        for variant in clip["settings"]:
            label = (
                f"<strong>{html.escape(variant['name'])}</strong>"
                if len(clip["settings"]) > 1
                else ""
            )
            try_label = (
                "Edit open/close style"
                if clip["kind"] in {"experimental", "concept"}
                else "Try in Studio"
            )
            controls.append(
                f'''<div class="style-links">{label}<a href="{variant["url"]}" data-studio>{try_label}</a></div>'''
            )
            extras.append(
                f'''<div class="style-links">{label}<a href="presets/{variant["filename"]}" download="{variant["filename"]}">Download JSON</a><button type="button" data-command="{html.escape(variant["command"], quote=True)}">Copy local command</button></div>'''
            )
        if pointer := clip.get("pointer"):
            extras.append(
                f'''<div class="style-links"><a href="https://github.com/jturbide/niri-fx/blob/main/docs/effects.md#drag">Try the pointer prototype</a><a href="presets/{pointer["filename"]}" download="{pointer["filename"]}">Download experimental KDL</a><button type="button" data-command="{html.escape(pointer["command"], quote=True)}">Copy demo command</button></div>'''
            )
        collections = "starter" if clip["starter"] else "profiles" if clip["pairing"] else ""
        recommendation = (
            f'<p class="starter-note">{html.escape(clip["starter"])}</p>' if clip["starter"] else ""
        )
        groups = " ".join(clip["groups"])
        cards.append(f'''<article data-collection="{collections}" data-groups="{groups}" data-families="{families}" data-kind="{clip["kind"]}" data-action="{clip["action"]}" data-search="{title.lower()} {families} {groups}">
<img id="{name}" src="{poster_url}" data-poster="{poster_url}" data-animation="{animation_url}" alt="{title}" loading="lazy" width="400" height="280">
<div class="card-body"><h2>{title}</h2>{recommendation}<p>{html.escape(labels)} · {KINDS[clip["kind"]]}</p>
<div class="card-actions"><button type="button" data-play="{name}" aria-controls="{name}" aria-pressed="false">Play</button>{"".join(controls)}</div>
<details class="more"><summary>More<span class="visually-hidden"> for {title}</span></summary><div class="style-links"><a href="{animation_url}">Open GIF</a><a href="#{name}" aria-label="Link to {title}">Link</a></div>{"".join(extras)}</details></div></article>''')
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Explore NiriFX window animations: fragments, slices, wobble, hexagons, ink, pixels and more. Search the gallery and play one example at a time.">
<title>NiriFX · Effect gallery</title><link rel="stylesheet" href="gallery.css"><script src="gallery.js" defer></script></head>
<body><header><a class="brand" href="https://github.com/jturbide/niri-fx">NiriFX</a><nav><a href="{STUDIO}">Open Studio</a> · <a href="#use-on-niri">Use on Niri</a></nav></header>
<main><h1>Find your next effect.</h1><p class="intro">Point at a card to see it move. Opening, closing and resize work in normal Niri; movement needs the NiriFX session.</p>
<form role="search" onsubmit="return false"><label>Search<input type="search" id="search" placeholder="Try explosion, resize, ink…"></label>
<div class="collections" role="group" aria-label="Browse collections"><button type="button" data-collection="starter">Start here ({len(RECOMMENDED)})</button><button type="button" data-collection="profiles">Ready-made looks ({len(PROFILES)})</button>{collection_buttons}<button type="button" data-collection="all">All {len(clips)} examples</button></div>
<details class="filters"><summary>More filters</summary><div class="filter-options"><label>Collection<select id="collection"><option value="starter">Start here</option><option value="profiles">Ready-made looks</option><option value="all">All examples</option>{collection_options}</select></label>
<label>Family<select id="family"><option value="">All families</option>{options}</select></label>
<label>Scenario<select id="action"><option value="">All scenarios</option><option value="effect">Open / close</option><option value="desktop">Workspace / camera / overview</option><option value="resize">Resize</option><option value="swap">Swap</option><option value="movement">Movement</option><option value="pointer">Pointer drag</option><option value="interruption">Interruption</option><option value="workflow">Workflow</option><option value="move">Move concept</option></select></label>
<label>Recorded in<select id="kind"><option value="">Anywhere</option>{kinds}</select></label></div></details></form>
<p id="count" role="status" aria-live="polite">{len(clips)} examples</p><button id="pause-all" type="button" hidden>Pause playback</button> <button id="share-view" type="button">Share this view</button>
<div id="copy-result" hidden><label id="copy-label" for="copy-text">Copy</label><input id="copy-text" readonly><p id="copy-note" role="status"></p></div>
<section id="gallery" aria-label="Animation examples">{"".join(cards)}</section><p id="empty" hidden>No examples match. <button type="button" data-collection="all">Show all examples</button></p>
<p class="legend">Shader previews use synthetic content in Studio. Stock clips run in Niri; experimental clips need the NiriFX session, and most were recorded on Niri 26.04. Concepts are simulations.</p>
<section id="use-on-niri" class="getting-started" aria-labelledby="use-heading"><h2 id="use-heading">Found a look you like?</h2>
<p>Previewing does not change your desktop. Opening, closing and optional resize work on stock Niri. Choose the setup you already use:</p>
<div class="setup-links"><a href="https://github.com/jturbide/niri-fx/blob/main/docs/getting-started.md">Plain Niri or Waybar</a><a href="https://github.com/jturbide/niri-fx/blob/main/docs/shells.md#inir-and-iris">iNiR / iRiS</a><a href="https://github.com/jturbide/niri-fx/blob/main/docs/shells.md#dankmaterialshell">DankMaterialShell</a><a href="https://github.com/jturbide/niri-fx/blob/main/docs/shells.md#noctalia">Noctalia</a></div>
<p>For a simple first try, <a href="https://github.com/jturbide/niri-fx#quick-start">get NiriFX</a> and run <code>niri-fx</code>. Choose the same preset name in the terminal guide, review the files, then apply. Run it again and choose Undo to restore your previous settings. A shell picker can manage selection instead. Quickshell is optional.</p>
<p>For a customized look, download its JSON and use <strong>Copy local command</strong> to open it in local Studio. <a href="https://github.com/jturbide/niri-fx/blob/main/docs/studio.md#from-the-online-studio-to-your-desktop">Follow the download-to-desktop guide.</a></p>
<p>Made your own? <a href="https://github.com/jturbide/niri-fx/issues/new?template=share_style.yml">Share a style</a> or <a href="https://github.com/jturbide/niri-fx/issues/new?template=compatibility_report.yml">report your setup</a> to help improve NiriFX.</p></section>
<noscript>Use Open GIF to view an animation. Search and in-page playback require JavaScript.</noscript></main>
<footer>Original NiriFX effects and sample artwork · <a href="https://github.com/jturbide/niri-fx">Source and documentation</a></footer></body></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check generated HTML and poster hashes without image dependencies",
    )
    args = parser.parse_args()
    clips = entries()
    references = {REFERENCE: preset_reference(clips), SETTINGS: settings_reference()}
    expected = document(clips)
    index, metadata = OUT / "index.html", OUT / "posters.json"
    previous = json.loads(metadata.read_text()) if metadata.exists() else {}
    documents = {
        v["filename"]: json.dumps(v["document"], indent=2) + "\n"
        for c in clips
        for v in c["settings"]
    }
    configurations = {
        c["pointer"]["filename"]: c["pointer"]["document"] for c in clips if c["pointer"]
    }
    if args.check:
        for path, text in references.items():
            assert path.read_text() == text, f"{path.name} changed; run scripts/build-gallery.py"
        assert index.read_text() == expected, (
            "Gallery catalog changed; run scripts/build-gallery.py"
        )
        assert set(previous) == {clip["id"] for clip in clips}, "Gallery poster list is stale"
        for clip in clips:
            values = previous[clip["id"]]
            assert values == {
                "source": digest(ROOT / clip["file"]),
                "poster": digest(OUT / "posters" / (clip["id"] + ".webp")),
            }, f"Stale gallery poster: {clip['id']}"
        assert {p.name for p in (OUT / "presets").glob("*.json")} == set(documents), (
            "Gallery downloads are stale"
        )
        for filename, source in documents.items():
            assert (OUT / "presets" / filename).read_text() == source, (
                f"Stale gallery download: {filename}"
            )
        assert {p.name for p in (OUT / "presets").glob("*.kdl")} == set(configurations), (
            "Gallery native configurations are stale"
        )
        for filename, source in configurations.items():
            assert (OUT / "presets" / filename).read_text() == source, (
                f"Stale gallery native configuration: {filename}"
            )
    else:
        (OUT / "posters").mkdir(parents=True, exist_ok=True)
        files = {
            clip["id"]: (ROOT / clip["file"], OUT / "posters" / (clip["id"] + ".webp"))
            for clip in clips
        }
        checksums = {name: digest(source) for name, (source, _) in files.items()}
        stale = [
            pair
            for name, pair in files.items()
            if previous.get(name, {}).get("source") != checksums[name] or not pair[1].exists()
        ]
        with ProcessPoolExecutor() as workers:
            for _ in workers.map(save_poster, *zip(*stale, strict=True)) if stale else ():
                pass  # Reading each result reports a failed poster.
        current = {
            name: {"source": checksums[name], "poster": digest(poster)}
            for name, (_, poster) in files.items()
        }
        index.write_text(expected)
        for path, text in references.items():
            path.write_text(text)
        metadata.write_text(json.dumps(current, indent=2) + "\n")
        (OUT / "presets").mkdir(exist_ok=True)
        for filename, source in documents.items():
            (OUT / "presets" / filename).write_text(source)
        for filename, source in configurations.items():
            (OUT / "presets" / filename).write_text(source)
    print(
        f"Checked {len(clips)} click-to-play examples"
        if args.check
        else f"Built {len(clips)} examples: docs/gallery/index.html"
    )


if __name__ == "__main__":
    main()
