#!/usr/bin/env python3
"""Select the checks a change needs; unknown paths always get the full suite."""

import argparse
import json
import os
import re
import subprocess
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath

# These files are not runtime inputs to the skipped GLSL/browser suites. Native
# pointer math still shares a browser contract: always-on Node tests check the
# patch's Rust/GLSL against the recorded traces and browser adapter. Regenerating
# those traces or changing the adapter requires full rendering checks below.
# Keep exact paths: new tools need review before skipping rendering. Native
# changes also need CONTRIBUTING's compositor checks; WebGL cannot certify them.
NON_RENDERING_FILES = {
    "niri_fx/agent.py",
    "niri_fx/agent_data/nirifx/SKILL.md",
    "AGENTS.md",
    "LICENSE",
    ".editorconfig",
    ".gitignore",
    ".github/FUNDING.yml",
    ".github/dependabot.yml",
    ".github/workflows/arch-package.yml",
    ".github/workflows/gallery.yml",
    ".github/workflows/native-compatibility.yml",
    # The browser jobs install neither of these; lint and unit tests use them.
    "package-lock.json",
    "requirements/requirements-dev.txt",
    "eslint.config.mjs",
    "docs/gifs/identical-output.json",
    "docs/gifs/small/sources.json",
    "experimental/native-compatibility.json",
    "experimental/niri-movement.patch",
    "experimental/niri-pointer-wobble.patch",
    "experimental/README.md",
    "experimental/COPYING-NIRI",
    "scripts/build-niri-movement.py",
    "scripts/build-nirifx-session.py",
    "scripts/check.py",
    "scripts/clean.py",
    "scripts/check-arch-package.py",
    "scripts/check-arch-session-package.py",
    "scripts/check-native-compatibility.py",
    "scripts/inspect-native-build.py",
    "scripts/nested-demo.py",
    "scripts/measure-native-movement.py",
    "scripts/record-classic-looks.py",
    "scripts/record-desktop-motion.py",
    "scripts/record-movement-scenarios.py",
    "scripts/record-native-gif.py",
    "scripts/record-resize-close.py",
    "scripts/test-arch-lite-package.sh",
    "scripts/test-arch-package.sh",
    "scripts/test-arch-session-dependencies.sh",
    "scripts/test-arch-session-package.sh",
    "scripts/test-fragment-concurrency.py",
    "scripts/test-fragment-drag.py",
    "scripts/test-fragment-fallback.py",
    "scripts/test-fragment-presets.py",
    "scripts/test-fragment-privacy.py",
    "scripts/test-fragment-texture-reuse.py",
    "scripts/test-interruptions.py",
    "scripts/test-movement.py",
    "scripts/test-native-baseline.py",
    "scripts/test-native-swap.py",
    "scripts/test-pointer-hardening.py",
    "scripts/test-pointer-integration.py",
    "scripts/test-pointer-ownership.py",
    "scripts/test-pointer-wobble.py",
    "scripts/test-resize-close.py",
    "scripts/test-stock-scenarios.py",
    "scripts/lib/arch_session_acceptance.py",
    "scripts/lib/arch_session_dependencies.py",
    "scripts/lib/movement.py",
    "scripts/lib/native_build.py",
    "scripts/lib/native_candidates.py",
    "scripts/lib/native_selection.py",
    "scripts/lib/fragment.py",
    "scripts/lib/nested.py",
    "scripts/lib/pointer.py",
    "scripts/lib/pointer_scene.py",
    "scripts/lib/pointer_wobble.py",
    "scripts/fixtures/movement.qml",
    "scripts/fixtures/pointer-card.qml",
    "scripts/fixtures/pointer.c",
    "scripts/fixtures/resize-close.qml",
    "scripts/fixtures/resize-margins.c",
    "scripts/fixtures/window.qml",
    "docs/benchmarks/native-baseline.json",
    "docs/benchmarks/native-continuity.json",
    "docs/benchmarks/native-output-feedback.json",
    "docs/benchmarks/pointer-hardening.json",
    "docs/benchmarks/pointer-ownership.json",
    "docs/benchmarks/pointer-wobble.json",
    "docs/benchmarks/resize-close.json",
}
# Python tests cannot change what a browser draws, except these: Studio's browser
# tests start a server from the first one, which imports the others.
BROWSER_FIXTURES = {
    "tests/test_native_library.py",
    "tests/test_native_session.py",
}

# Packages to build in a clean Arch container. The two complete packages compile the
# same compositor from the same commit, so a pull request builds one of them unless
# the difference between them may have changed. A push to main builds the other.
COMPLETE, DEVELOPMENT, LIGHT = "niri-fx", "niri-fx-git", "niri-fx-lite"
ALL_PACKAGES = [COMPLETE, DEVELOPMENT, LIGHT]
# The first matching pattern decides. Keep the exceptions before the general rules.
PACKAGE_RULES = (
    ("packaging/arch/README.md", []),
    ("experimental/README.md", []),
    # The light package runs the whole Python suite on Arch without a compiler.
    ("packaging/arch/niri-fx-lite/*", [LIGHT]),
    ("scripts/test-arch-lite-package.sh", [LIGHT]),
    ("experimental/COPYING-NIRI", [LIGHT]),
    ("tests/test_arch*.py", [LIGHT]),
    ("tests/test_native*.py", [LIGHT]),
    ("tests/test_experimental_build.py", [LIGHT]),
    ("packaging/arch/niri-fx/*", [COMPLETE, LIGHT]),
    ("experimental/*", [COMPLETE, LIGHT]),
    ("niri_fx/native_*.py", [COMPLETE, LIGHT]),
    ("niri_fx/package_session.py", [COMPLETE, LIGHT]),
    ("scripts/build-nirifx-session.py", [COMPLETE, LIGHT]),
    ("scripts/build-niri-movement.py", [COMPLETE, LIGHT]),
    ("scripts/lib/native_*.py", [COMPLETE, LIGHT]),
    ("packaging/*", ALL_PACKAGES),
    ("niri_fx/__init__.py", ALL_PACKAGES),
    ("pyproject.toml", ALL_PACKAGES),
    ("MANIFEST.in", ALL_PACKAGES),
    ("scripts/lib/arch_*.py", ALL_PACKAGES),
    ("scripts/check-arch*.py", ALL_PACKAGES),
    ("scripts/test-arch*.sh", ALL_PACKAGES),
    (".github/workflows/arch-package.yml", ALL_PACKAGES),
    ("scripts/ci_scope.py", ALL_PACKAGES),
)
# Compile the patched compositor, run Niri's own tests and the nested checks.
NATIVE_PATTERNS = (
    ".github/workflows/native-compatibility.yml",
    "experimental/*.patch",
    "experimental/native-compatibility.json",
    "niri_fx/native_build.py",
    "scripts/build-niri-movement.py",
    "scripts/build-nirifx-session.py",
    "scripts/check-native-compatibility.py",
    "scripts/ci_scope.py",
    "scripts/lib/native_build.py",
    "scripts/lib/native_candidates.py",
    "scripts/lib/nested.py",
    "scripts/run-nested.py",
    "scripts/lib/fragment.py",
    "scripts/lib/pointer*.py",
    "scripts/fixtures/pointer*",
    "scripts/fixtures/quickshell/*",
    "scripts/test-fragment-*.py",
    "scripts/test-native-swap.py",
    "tests/test_native_compatibility.py",
)


def documentation_only(paths):
    """Unknown files, examples and executable gallery assets require the full suite."""
    if not paths:
        return False
    root_docs = {
        "README.md",
        "ROADMAP.md",
        "CHANGELOG.md",
        "CONTRIBUTING.md",
        "SECURITY.md",
        "THIRD_PARTY.md",
        ".github/pull_request_template.md",
    }
    for name in paths:
        path = PurePosixPath(name)
        if name in root_docs or name.startswith(".github/ISSUE_TEMPLATE/"):
            continue
        if name.startswith("docs/") and path.suffix in {
            ".md",
            ".gif",
            ".png",
            ".svg",
            ".webp",
            ".mp4",
            ".webm",
        }:
            continue
        if name in {
            "docs/gifs/manifest.json",
            "docs/gifs/native-manifest.json",
            "docs/gifs/scenario-manifest.json",
            "docs/gallery/posters.json",
        }:
            continue
        return False
    return True


def non_rendering(name):
    """Files that lint, unit, package or compositor checks cover without a browser."""
    if name in BROWSER_FIXTURES or name == "tests/test_ci_scope.py":
        return False
    return (
        name in NON_RENDERING_FILES
        or name.startswith("packaging/")
        or fnmatchcase(name, "tests/test_*.py")
    )


def required_checks(paths):
    """Return (application, renderer); unknown or mixed changes require both."""
    if documentation_only(paths):
        return False, False
    if paths and all(non_rendering(path) or documentation_only([path]) for path in paths):
        return True, False
    return True, True


def required_packages(paths, event="pull_request"):
    """Return the Arch packages to build, in a stable order."""
    needed = set()
    for path in paths:
        for pattern, packages in PACKAGE_RULES:
            if fnmatchcase(path, pattern):
                needed.update(packages)
                break
    if event == "push" and COMPLETE in needed:
        needed = (needed - {COMPLETE}) | {DEVELOPMENT}
    return [package for package in ALL_PACKAGES if package in needed]


def native_build(paths):
    return any(fnmatchcase(path, pattern) for path in paths for pattern in NATIVE_PATTERNS)


def release_ref(ref):
    """PR head refs are plain branch names; push refs are fully qualified."""
    branch = ref.removeprefix("refs/heads/")
    return ref.startswith("refs/tags/") or branch == "release" or branch.startswith("release/")


def changed_paths(base, head):
    # --no-renames exposes both the removed and added path. A renamed source
    # file must not disappear behind a documentation-looking destination.
    if not all(re.fullmatch(r"[0-9a-f]{40,64}", revision or "") for revision in (base, head)):
        raise ValueError("Missing or invalid comparison revision")
    result = subprocess.run(
        ["git", "diff", "--name-only", "--no-renames", "-z", base, head],
        check=True,
        capture_output=True,
        timeout=20,
    )
    return [os.fsdecode(path) for path in result.stdout.split(b"\0") if path]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="")
    parser.add_argument("--head", default="")
    parser.add_argument("--event", required=True)
    parser.add_argument("--ref", default="", help="PR head branch or full push ref")
    args = parser.parse_args()
    full, renderer = True, True
    packages, native, release = ALL_PACKAGES, True, True
    reason = "Manual or unrecognized event: run the complete suite."
    if args.event in {"pull_request", "push"}:
        try:
            paths = changed_paths(args.base, args.head)
            # A new version number marks a release whatever its branch is called.
            release = release_ref(args.ref) or "niri_fx/__init__.py" in paths
            native = native_build(paths)
            if release:
                reason = "Release: run the complete suite and require current recordings."
            else:
                packages = required_packages(paths, args.event)
                full, renderer = required_checks(paths)
                if renderer:
                    reason = (
                        "Renderer, editor, shared contracts or unknown paths changed: "
                        "run the complete suite."
                    )
                elif full:
                    reason = (
                        "No browser input changed: keep unit, package, lint and docs checks; "
                        "skip portable rendering and Studio E2E."
                    )
                else:
                    reason = (
                        "Only documentation/media changed: keep lint, Node and "
                        "documentation checks."
                    )
        except (ValueError, OSError, subprocess.SubprocessError):
            # Missing history is never evidence that testing is unnecessary.
            full, renderer = True, True
            packages, native, release = ALL_PACKAGES, True, True
            reason = "Comparison unavailable: run the complete suite."
    reason += f" Arch packages: {', '.join(packages) or 'none'}."
    reason += f" Compositor build: {'yes' if native else 'no'}."
    print(reason)
    if output := os.environ.get("GITHUB_OUTPUT"):
        with Path(output).open("a") as stream:
            stream.write(f"full={'true' if full else 'false'}\n")
            stream.write(f"renderer={'true' if renderer else 'false'}\n")
            stream.write(f"release={'true' if release else 'false'}\n")
            stream.write(f"native={'true' if native else 'false'}\n")
            stream.write(f"packages={json.dumps(packages)}\n")
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(summary).open("a") as stream:
            stream.write(f"## Check selection\n\n{reason}\n")


if __name__ == "__main__":
    main()
