#!/usr/bin/env python3
"""Check local documentation links, release versions and recorded GIF metadata."""

import argparse
import hashlib
import json
import os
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


# Comparisons with builds for an earlier Niri cannot be recorded again: nobody can
# build both sides from the current patches. This one change to the session helper
# only strips terminal colors when it reads the log after a recording, so it cannot
# alter the picture. Any other change to the file outdates the clips as usual.
READS_LOG_ONLY = {
    "scripts/lib/nested.py": (
        "c357b923bd4d11e31335cbc57a4c4c2ac4bd8e9af99108ea70dd77f890b7cd1e",
        "998663e993103af30be9248ef19411b4928c86483813fdd2392b78acbfcb6623",
    )
}


def same_capture(clip, source, recorded, current):
    return clip.get("revision") in EARLIER_RECORDINGS and READS_LOG_ONLY.get(source) == (
        recorded,
        current,
    )


# scripts/prove-identical-output.mjs draws every catalog effect with an earlier and
# the current shader source. Clips recorded from exactly that earlier source stay
# valid until either side changes again. Workflow clips show the Studio interface,
# which that comparison does not cover. The script also lists pages where only the
# address of an outside link changed; no clip can show that, so all of them stay valid.
IDENTICAL_OUTPUT = "docs/gifs/identical-output.json"
INTERFACE_RECORDINGS = "docs/gifs/workflow-"


def same_drawn_output(clip, source, recorded, current):
    """Whether a pixel comparison covers this exact change to a drawing source."""
    if not (ROOT / IDENTICAL_OUTPUT).is_file():
        return False
    proof = json.loads((ROOT / IDENTICAL_OUTPUT).read_text())
    change = {"recorded": recorded, "current": current}
    if proof.get("link_targets", {}).get(source) == change:
        return True
    return (
        not clip["file"].startswith(INTERFACE_RECORDINGS) and proof["sources"].get(source) == change
    )


def same_movement(recorded, current):
    """Swap clips show only movement, so opening and closing settings may change."""
    from niri_fx.effects import movement_shader

    return movement_shader(recorded) == movement_shader(current)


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


def recording_sources(clip, errors, stale=None):
    """Invalidate captured clips when their source or compositor changes.

    Clips that only need recording again go to ``stale`` when it is given. Provenance
    that never matched stays an error.
    """
    stale = errors if stale is None else stale
    name = clip["file"]
    for source, digest in clip.get("sources", {}).items():
        path = ROOT / source
        current = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        if current != digest:
            if source in GENERATOR_SOURCES and same_recorded_shader(clip):
                continue
            if current and (
                same_drawn_output(clip, source, digest, current)
                or same_capture(clip, source, digest, current)
            ):
                continue
            stale.append(f"Recording source changed; regenerate {name}: {source}")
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
                stale.append(f"Native patch changed; regenerate {name}: {patch}")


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
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument(
        "--allow-stale-recordings",
        action="store_true",
        help="Only list clips whose sources changed; a release must record them again",
    )
    options = options.parse_args()
    errors = []
    stale = [] if options.allow_stale_recordings else errors
    docs = sorted(
        set(ROOT.glob("*.md"))
        | set((ROOT / "docs").rglob("*.md"))
        | set((ROOT / "examples").rglob("*.md"))
        | set((ROOT / "experimental").glob("*.md"))
        | set((ROOT / ".github").rglob("*.md"))
    )
    links = 0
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
                # A small README preview keeps the label rules of its recording.
                shown.add(str(dest.relative_to(ROOT)).replace("/small/", "/"))
            if not dest.is_relative_to(ROOT) or not dest.exists():
                errors.append(f"{doc.relative_to(ROOT)}: missing/outside local target {target}")
            elif (
                url.fragment
                and dest.suffix == ".md"
                and unquote(url.fragment) not in anchors(dest.read_text())
            ):
                errors.append(f"{doc.relative_to(ROOT)}: missing heading {target}")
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
    from niri_fx.effects import PRESETS, Effect
    from niri_fx.profiles import Profile

    readme = (ROOT / "README.md").read_text()
    for summary in (
        f"**{len(PRESETS)} presets**",
        f"**{len(PROFILES)} ready-made looks**",
    ):
        if summary not in readme:
            errors.append(f"README catalog summary is stale; expected {summary}")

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
    for command in re.findall(r"^python3 -m niri_fx preview .+$", commands, re.M):
        args = parser().parse_args(shlex.split(command)[3:])
        if args.custom:
            args.custom = ROOT / args.custom
        name = args.output.stem
        if name not in examples or asdict(selected_effect(args)) != examples[name]:
            errors.append(f"Example preview command differs from saved JSON: {name}")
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
        recording_sources(clip, errors, stale)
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
        if not same_movement(Effect(**clip["effect"]), PRESETS[clip["preset"]]):
            errors.append(f"Native preset settings changed: {clip['preset']}")
        recording_sources(clip, errors, stale)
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
        recording_sources(clip, errors, stale)
    recording_labels(pages, [*native, *scenarios], errors)
    gifs = list((ROOT / "docs/gifs").glob("*.gif"))
    listed = {clip["file"] for clip in manifest["clips"]} | {"docs/gifs/native-swap.gif"}
    listed |= {clip["file"] for clip in native}
    listed |= {clip["file"] for clip in scenarios}
    if {str(gif.relative_to(ROOT)) for gif in gifs} != listed:
        errors.append("GIF files and manifest differ (native swap is recorded separately)")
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
    previews = subprocess.run(
        [sys.executable, str(ROOT / "scripts/build-readme-previews.py"), "--check"],
        capture_output=True,
        text=True,
    )
    if previews.returncode:
        errors.append((previews.stdout + previews.stderr).strip())
    if options.allow_stale_recordings and stale:
        print("\n".join(stale))
        clips = len({line.split("regenerate ", 1)[1].split(":", 1)[0] for line in stale})
        print(
            f"{'::notice::' if os.environ.get('GITHUB_ACTIONS') == 'true' else ''}"
            f"{clips} recordings are older than their sources. "
            "That is fine here: they are recorded again before the next release."
        )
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
