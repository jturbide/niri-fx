#!/usr/bin/env python3
"""Check local documentation links, release versions and recorded GIF metadata."""

import hashlib
import json
import re
import shlex
import subprocess
import sys
from dataclasses import asdict, replace
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
# Native clips recorded before a compositor base change stay valid evidence for that
# base only. Their exact patch hashes remain checked, and every page that shows one must
# say which Niri version it was recorded on. Drop an entry once its clips are re-recorded.
EARLIER_RECORDINGS = {
    "8ed0da44d974c32c6877d2f4630c314da0717ecb": {
        "version": "26.04",
        "patch_sha256": "53e92291068cb02f7eeb3e9ea93e53c12a3e11840ff552c21c8c73763264cce3",
        "pointer_patch_sha256": "033d2b90a75ab608e6c8bfe223fa26d93fbb94b5ac403e5a6cf1bc475f5ac0c3",
    }
}


# Before/after comparisons with a compositor build that no longer matches the
# current Niri revision. Their reports keep the hash of the exact shader both
# sides ran, so changes elsewhere in the generator do not outdate the clip.
GENERATOR_SOURCES = {"niri_fx/effects.py", "niri_fx/presets.py"}
RECORDED_RESIZE_SHADERS = {
    "docs/gifs/native-resize-material-fragments-comparison.gif": (
        "docs/benchmarks/resize-material-continuity.json",
        (0, 2),
        "balanced",
        0.9,
    ),
    "docs/gifs/native-resize-material-triangles-comparison.gif": (
        "docs/benchmarks/resize-material-continuity.json",
        (1, 3),
        "triangle-shatter",
        0.9,
    ),
    "docs/gifs/native-resize-close-comparison.gif": (
        "docs/benchmarks/resize-close.json",
        (0, 1),
        "triangle-shatter",
        0.75,
    ),
}


def same_recorded_shader(clip):
    """Whether the generator still produces the shader shown on both sides."""
    if clip["file"] not in RECORDED_RESIZE_SHADERS or clip.get("revision") not in (
        EARLIER_RECORDINGS
    ):
        return False
    from niri_fx.effects import PRESETS, resize_shader

    report, sides, preset, strength = RECORDED_RESIZE_SHADERS[clip["file"]]
    clips = json.loads((ROOT / report).read_text())["clips"]
    effect = replace(PRESETS[preset], resize=True, resize_ms=1500, resize_strength=strength)
    current = hashlib.sha256(resize_shader(effect).encode()).hexdigest()
    return all(clips[side]["shader_sha256"] == current for side in sides)


# scripts/prove-identical-output.mjs draws every catalog effect with an earlier and
# the current shader source. Clips recorded from exactly that earlier source stay
# valid until either side changes again. Workflow clips show the Studio interface,
# which that comparison does not cover.
IDENTICAL_OUTPUT = "docs/gifs/identical-output.json"
INTERFACE_RECORDINGS = "docs/gifs/workflow-"


def same_drawn_output(clip, source, recorded, current):
    """Whether a pixel comparison covers this exact change to a drawing source."""
    if clip["file"].startswith(INTERFACE_RECORDINGS) or not (ROOT / IDENTICAL_OUTPUT).is_file():
        return False
    proven = json.loads((ROOT / IDENTICAL_OUTPUT).read_text())["sources"].get(source)
    return proven == {"recorded": recorded, "current": current}


def without_fences(text):
    return re.sub(r"^```[^\n]*\n.*?^```\s*$", "", text, flags=re.M | re.S)


def anchors(text):
    seen = {}
    result = set()
    for heading in re.findall(r"^#{1,6}\s+(.+?)\s*#*\s*$", without_fences(text), re.M):
        slug = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        result.add(f"{slug}-{count}" if count else slug)
    return result


def recording_sources(clip, errors):
    """Invalidate captured clips when their source or compositor changes."""
    name = clip["file"]
    for source, digest in clip.get("sources", {}).items():
        path = ROOT / source
        current = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        if current != digest:
            if source in GENERATOR_SOURCES and same_recorded_shader(clip):
                continue
            if current and same_drawn_output(clip, source, digest, current):
                continue
            errors.append(f"Recording source changed; regenerate {name}: {source}")
    for key, patch in (
        ("patch_sha256", "niri-movement.patch"),
        ("pointer_patch_sha256", "niri-pointer-wobble.patch"),
    ):
        if key in clip:
            earlier = EARLIER_RECORDINGS.get(clip.get("revision"))
            if earlier:
                if clip[key] != earlier[key]:
                    errors.append(f"Recording does not match its Niri revision: {name}: {patch}")
                continue
            digest = hashlib.sha256((ROOT / "experimental" / patch).read_bytes()).hexdigest()
            if digest != clip[key]:
                errors.append(f"Native patch changed; regenerate {name}: {patch}")


def recording_labels(pages, clips, errors):
    """Require a visible version label wherever an earlier native recording is shown."""
    versions = {
        clip["file"]: EARLIER_RECORDINGS[clip["revision"]]["version"]
        for clip in clips
        if "patch_sha256" in clip and clip.get("revision") in EARLIER_RECORDINGS
    }
    for page, (text, gifs) in pages.items():
        for version in sorted({versions[gif] for gif in gifs if gif in versions}):
            if f"recorded on Niri {version}" not in " ".join(text.split()):
                errors.append(f"{page}: label native clips as recorded on Niri {version}")


def recorded_documents(clip, profile_sources, errors):
    """Count explicitly demonstrated profiles, bound to the guarded capture inputs.

    A workflow can import several profiles. Merely listing a dependency in
    ``sources`` does not claim it was shown; the recorder declares those inputs
    separately after checking their imported values during capture.
    """
    if "document_sources" not in clip:
        return set()
    name = clip["file"]
    documents = clip["document_sources"]
    if (
        not isinstance(documents, list)
        or not documents
        or any(not isinstance(source, str) for source in documents)
        or len(documents) != len(set(documents))
    ):
        errors.append(f"Recording needs unique document source paths: {name}")
        return set()
    capture = clip.get("capture")
    if (
        not isinstance(capture, dict)
        or type(capture.get("schema")) is not int
        or capture.get("schema") != 1
        or any(
            not isinstance(capture.get(key), str) or not re.fullmatch(r"[0-9a-f]{64}", capture[key])
            for key in ("preview_sha256", "inputs_sha256")
        )
    ):
        errors.append(f"Document showcase needs guarded capture provenance: {name}")
        return set()
    sources = clip.get("sources")
    if not isinstance(sources, dict):
        errors.append(f"Document showcase needs recorded source hashes: {name}")
        return set()
    verified = set()
    for source in documents:
        if source not in profile_sources:
            errors.append(f"Document showcase needs a valid profile example: {name}: {source}")
            continue
        path = ROOT / source
        digest = sources.get(source)
        try:
            matches = (
                isinstance(digest, str)
                and re.fullmatch(r"[0-9a-f]{64}", digest)
                and path.is_file()
                and path.resolve() == path
                and hashlib.sha256(path.read_bytes()).hexdigest() == digest
            )
        except OSError:
            matches = False
        if not matches:
            errors.append(f"Document showcase source missing or changed: {name}: {source}")
            continue
        verified.add(source)
    return verified


def main():
    errors = []
    docs = sorted(
        set(ROOT.glob("*.md"))
        | set((ROOT / "docs").rglob("*.md"))
        | set((ROOT / "examples").rglob("*.md"))
        | set((ROOT / "experimental").glob("*.md"))
        | set((ROOT / ".github").rglob("*.md"))
    )
    links = 0
    referenced_gifs = set()
    pages = {}
    for doc in docs:
        shown = set()
        text = without_fences(doc.read_text())
        targets = re.findall(r"!?\[[^\]]*\]\(([^\s)]+)(?:\s+\"[^\"]*\")?\)", text)
        targets += re.findall(r"(?:src|href)=[\"']([^\"']+)[\"']", text)
        for target in targets:
            url = urlsplit(target.strip("<>"))
            if url.scheme or url.netloc:
                continue
            links += 1
            dest = (doc.parent / unquote(url.path)).resolve() if url.path else doc
            if dest.suffix == ".gif" and dest.is_relative_to(ROOT):
                shown.add(str(dest.relative_to(ROOT)))
            if not dest.is_relative_to(ROOT) or not dest.exists():
                errors.append(f"{doc.relative_to(ROOT)}: missing/outside local target {target}")
            elif (
                url.fragment
                and dest.suffix == ".md"
                and unquote(url.fragment) not in anchors(dest.read_text())
            ):
                errors.append(f"{doc.relative_to(ROOT)}: missing heading {target}")
        referenced_gifs |= shown
        pages[str(doc.relative_to(ROOT))] = (text, shown)

    from niri_fx import __version__

    package_version = re.search(
        r'^version = "([^"]+)"$', (ROOT / "pyproject.toml").read_text(), re.M
    )
    if not package_version or package_version[1] != __version__:
        errors.append("Package and runtime versions differ")
    changelog = (ROOT / "CHANGELOG.md").read_text()
    if not re.search(r"^## Unreleased$", changelog, re.M):
        errors.append("Changelog needs an Unreleased section")
    if not re.search(
        rf"^## {re.escape(__version__)} [-—] \d{{4}}-\d{{2}}-\d{{2}}$", changelog, re.M
    ):
        errors.append(f"Changelog needs a dated entry for {__version__}")

    manifest = json.loads((ROOT / "docs/gifs/manifest.json").read_text())
    from niri_fx.catalog import PROFILES
    from niri_fx.cli import parser, selected_effect
    from niri_fx.documents import load_document, parse_document
    from niri_fx.effects import FAMILIES, PRESETS, Effect
    from niri_fx.profiles import Profile

    readme = (ROOT / "README.md").read_text()
    for summary in (
        f"**{len(PRESETS)} presets**",
        f"**{len(FAMILIES)} effect families**",
        f"**{len(PROFILES)} ready-made profiles**",
    ):
        if summary not in readme:
            errors.append(f"README catalog summary is stale; expected {summary}")

    visual_catalog = without_fences((ROOT / "docs/catalog.md").read_text())
    for prefix, styles in (("preset", PRESETS), ("profile", PROFILES)):
        for name in styles:
            if f"](gifs/{prefix}-{name}.gif)" not in visual_catalog:
                errors.append(f"Visual catalog needs its preview: {prefix}-{name}")

    examples = {}
    profile_sources = set()
    for source in sorted((ROOT / "examples").rglob("*.json")):
        try:
            document = parse_document(load_document(source))[2]
        except ValueError as error:
            errors.append(f"Invalid example {source.relative_to(ROOT)}: {error}")
            continue
        if source.stem in examples:
            errors.append(f"Example names must be unique: {source.stem}")
        examples[source.stem] = asdict(document)
        if isinstance(document, Profile):
            profile_sources.add(str(source.relative_to(ROOT)))
        if source.stem in PRESETS and examples[source.stem] != asdict(PRESETS[source.stem]):
            errors.append(f"Built-in example differs from its preset: {source.stem}")
    for name, profile in PROFILES.items():
        if examples.get(name) != asdict(profile):
            errors.append(f"Built-in profile needs its matching example: {name}")
        if not any(clip["file"] == f"docs/gifs/profile-{name}.gif" for clip in manifest["clips"]):
            errors.append(f"Built-in profile needs a dedicated recording: {name}")
    commands = "\n".join(doc.read_text() for doc in (ROOT / "examples").rglob("*.md"))
    commands = commands.replace("\\\n", "")
    checked_examples = set()
    for command in re.findall(r"^python3 -m niri_fx preview .+$", commands, re.M):
        args = parser().parse_args(shlex.split(command)[3:])
        if args.custom:
            args.custom = ROOT / args.custom
        name = args.output.stem
        if name not in examples or asdict(selected_effect(args)) != examples[name]:
            errors.append(f"Example preview command differs from saved JSON: {name}")
        checked_examples.add(name)
    if checked_examples != set(examples):
        errors.append("Every example needs a matching documented preview command")
    recorded = {clip["file"]: clip for clip in manifest["clips"]}
    if len(recorded) != len(manifest["clips"]):
        errors.append("GIF manifest has duplicate file entries")
    # Coverage is an obligation of adding a preset, not just a check that the
    # remaining old recordings still match. Profiles also need an importable demo.
    for preset in PRESETS:
        path = f"docs/gifs/preset-{preset}.gif"
        clip = recorded.get(path, {})
        if clip.get("preset") != preset:
            errors.append(f"Preset needs a dedicated recording: {preset}")
        elif "effect" not in clip:
            errors.append(f"Preset recording needs exact parameter metadata: {preset}")
    showcases = json.loads((ROOT / "docs/gifs/showcases.json").read_text())["clips"]
    showcased_sources = set()
    for spec in showcases:
        expected = []
        for panel in spec["panels"]:
            if "source" in panel:
                showcased_sources.add(panel["source"])
                document = parse_document(load_document(ROOT / panel["source"]))[2]
                effect = (
                    (
                        getattr(document, spec["mode"])
                        if spec["mode"] in {"resize", "movement"}
                        else document.close
                    )
                    if isinstance(document, Profile)
                    else document
                )
                origin = {"source": panel["source"]}
                if isinstance(document, Profile) and spec["mode"] == "effect":
                    origin["opening_effect"] = asdict(document.open)
            else:
                effect = replace(PRESETS[panel["preset"]], **panel["overrides"])
                origin = {"preset": panel["preset"]}
            expected.append({"effect": asdict(effect), **origin, "label": panel["label"]})
        actual = recorded.get(f"docs/gifs/{spec['name']}.gif", {}).get("panels")
        if actual is not None:
            actual = [
                {
                    **panel,
                    "effect": asdict(Effect(**panel["effect"])),
                    **(
                        {"opening_effect": asdict(Effect(**panel["opening_effect"]))}
                        if "opening_effect" in panel
                        else {}
                    ),
                }
                for panel in actual
            ]
        if actual != expected:
            errors.append(f"Showcase settings changed; regenerate {spec['name']}.gif")
    # Native overlap recordings carry a complete profile and its source hash.
    # Their combined compositor behavior cannot be faithfully shown by a single
    # canvas action; count these checked native clips as profile showcases.
    for clip in json.loads((ROOT / "docs/gifs/scenario-manifest.json").read_text())["clips"]:
        if clip.get("source") in profile_sources and clip["source"] in clip.get("sources", {}):
            showcased_sources.add(clip["source"])
        showcased_sources.update(recorded_documents(clip, profile_sources, errors))
    for source in sorted(profile_sources - showcased_sources):
        errors.append(f"Profile example needs a showcase: {source}")
    for clip in manifest["clips"]:
        recording_sources(clip, errors)
        if (
            "preset" in clip
            and "effect" in clip
            and asdict(Effect(**clip["effect"])) != asdict(PRESETS[clip["preset"]])
        ):
            errors.append(f"Preset recording settings changed: {clip['preset']}")
        dest = ROOT / clip["file"]
        if not dest.exists() or dest.stat().st_size != clip["bytes"]:
            errors.append(f"GIF manifest size differs: {clip['file']}")
    native = json.loads((ROOT / "docs/gifs/native-manifest.json").read_text())["clips"]
    for clip in native:
        dest = ROOT / clip["file"]
        if not dest.exists() or dest.stat().st_size != clip["bytes"]:
            errors.append(f"Native GIF manifest size differs: {clip['file']}")
        if asdict(Effect(**clip["effect"])) != asdict(PRESETS[clip["preset"]]):
            errors.append(f"Native preset settings changed: {clip['preset']}")
        recording_sources(clip, errors)
    scenarios = json.loads((ROOT / "docs/gifs/scenario-manifest.json").read_text())["clips"]
    if len({clip["name"] for clip in scenarios}) != len(scenarios):
        errors.append("Scenario manifest has duplicate names")
    for clip in scenarios:
        dest = ROOT / clip["file"]
        if clip["file"] != f"docs/gifs/{clip['name']}.gif":
            errors.append(f"Scenario file/name mismatch: {clip['name']}")
        if not dest.is_file() or dest.stat().st_size != clip["bytes"]:
            errors.append(f"Scenario GIF manifest size differs: {clip['file']}")
        if not clip.get("backend") or not clip.get("checks"):
            errors.append(f"Scenario needs renderer and acceptance metadata: {clip['name']}")
        if "preset" in clip:
            expected = replace(PRESETS[clip["preset"]], **clip.get("overrides", {}))
            if asdict(Effect(**clip["effect"])) != asdict(expected):
                errors.append(f"Scenario settings changed; regenerate {clip['name']}.gif")
        recording_sources(clip, errors)
    recording_labels(pages, [*native, *scenarios], errors)
    gifs = list((ROOT / "docs/gifs").glob("*.gif"))
    listed = {clip["file"] for clip in manifest["clips"]} | {"docs/gifs/native-swap.gif"}
    listed |= {clip["file"] for clip in native}
    listed |= {clip["file"] for clip in scenarios}
    if {str(gif.relative_to(ROOT)) for gif in gifs} != listed:
        errors.append("GIF files and manifest differ (native swap is recorded separately)")
    # Current catalog summaries must track the actual media, while historical
    # release entries retain their original counts.
    for relative in ("docs/showcases.md", "docs/gifs/README.md", "docs/validation.md"):
        summary = (ROOT / relative).read_text()
        for label, pattern, expected in (
            ("GIF", r"\*\*(\d+) GIFs\*\*", len(gifs)),
            ("preset", r"\*\*(\d+) (?:built-in )?presets\*\*", len(PRESETS)),
        ):
            count = re.search(pattern, summary)
            if not count or int(count[1]) != expected:
                errors.append(f"{relative}: current {label} count must be {expected}")
    for path in sorted(listed - referenced_gifs):
        errors.append(f"GIF needs a documentation link: {path}")
    for gif in gifs:
        with gif.open("rb") as stream:
            if stream.read(6) not in (b"GIF87a", b"GIF89a"):
                errors.append(f"Invalid GIF header: {gif.relative_to(ROOT)}")
    gallery = subprocess.run(
        [sys.executable, str(ROOT / "scripts/build-gallery.py"), "--check"],
        capture_output=True,
        text=True,
    )
    if gallery.returncode:
        errors.append("Gallery is stale or invalid: " + gallery.stderr.strip())
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(
        f"Checked {len(docs)} documents, {links} local links, {len(gifs)} GIFs and version {__version__}"
    )
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main())
