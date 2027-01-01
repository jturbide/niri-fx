"""Selected checks must not hide renderer changes or pass after failed selection."""

import importlib.util
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ci_scope", ROOT / "scripts/ci_scope.py")
scope = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scope)
COMPLETE_AND_LIGHT = '["niri-fx", "niri-fx-lite"]'
EVERYTHING = (
    "full=true\nrenderer=true\nrelease=true\nnative=true\n"
    'packages=["niri-fx", "niri-fx-git", "niri-fx-lite"]\n'
)


class ScopeTests(unittest.TestCase):
    def test_only_known_documentation_and_media_skip_application_tests(self):
        self.assertTrue(
            scope.documentation_only(
                [
                    "README.md",
                    "docs/gifs/native-swap.gif",
                    "docs/gifs/native-manifest.json",
                    "docs/gallery/posters.json",
                ]
            )
        )
        for path in (
            "niri_fx/model.py",
            "docs/gallery.js",
            "examples/custom.json",
            "pyproject.toml",
            ".github/workflows/checks.yml",
            "scripts/ci_scope.py",
            "future-feature/file.txt",
        ):
            with self.subTest(path=path):
                self.assertFalse(scope.documentation_only(["README.md", path]))
        self.assertFalse(scope.documentation_only([]))

    def test_known_native_and_agent_files_keep_application_checks(self):
        for path in scope.NON_RENDERING_FILES:
            with self.subTest(path=path):
                self.assertTrue(
                    (ROOT / path).is_file(), "Review removed or renamed allowlist paths"
                )
                self.assertEqual(scope.required_checks([path]), (True, False))
                self.assertEqual(
                    scope.required_checks([path, "docs/development/validation.md"]), (True, False)
                )
        self.assertEqual(scope.required_checks(["README.md"]), (False, False))

    def test_python_tests_used_by_browser_tests_keep_the_browser_suites(self):
        used = set()
        queue = []
        for path in (ROOT / "tests").glob("*.mjs"):
            queue += re.findall(r"^(?:from|import) (test_\w+)", path.read_text(), re.M)
        while queue:
            name = f"tests/{queue.pop()}.py"
            if name not in used:
                used.add(name)
                source = (ROOT / name).read_text()
                queue += re.findall(r"^(?:from|import) (test_\w+)", source, re.M)
        self.assertEqual(used, scope.BROWSER_FIXTURES)
        self.assertEqual(scope.required_checks(["tests/test_setup.py"]), (True, False))
        self.assertEqual(scope.required_checks(["packaging/arch/niri-fx/PKGBUILD"]), (True, False))

    def test_packages_follow_what_each_one_can_show(self):
        complete, development, light = scope.ALL_PACKAGES
        for path, expected in (
            ("README.md", []),
            ("niri_fx/studio.js", []),
            ("packaging/arch/README.md", []),
            ("experimental/README.md", []),
            ("tests/test_native_packaging_builder.py", [light]),
            ("packaging/arch/niri-fx-lite/PKGBUILD", [light]),
            ("experimental/niri-swap.patch", [complete, light]),
            ("experimental/future.patch", [complete, light]),
            ("niri_fx/native_install.py", [complete, light]),
            ("scripts/build-niri-movement.py", [complete, light]),
            ("packaging/arch/niri-fx/PKGBUILD", [complete, light]),
            ("packaging/arch/niri-fx-git/PKGBUILD", scope.ALL_PACKAGES),
            ("packaging/arch/future/PKGBUILD", scope.ALL_PACKAGES),
            ("niri_fx/__init__.py", scope.ALL_PACKAGES),
            ("scripts/test-arch-package.sh", scope.ALL_PACKAGES),
            (".github/workflows/arch-package.yml", scope.ALL_PACKAGES),
        ):
            with self.subTest(path=path):
                self.assertEqual(scope.required_packages([path]), expected)
                self.assertEqual(scope.required_packages(["README.md", path]), expected)
        mixed = ["tests/test_native_cli.py", "experimental/niri-swap.patch"]
        self.assertEqual(scope.required_packages(mixed), [complete, light])
        # main builds the package that the pull request did not.
        self.assertEqual(scope.required_packages(mixed, "push"), [development, light])

    def test_every_compositor_input_still_builds_the_compositor(self):
        patches = [str(p.relative_to(ROOT)) for p in (ROOT / "experimental").glob("*.patch")]
        self.assertTrue(patches)
        for path in (
            *patches,
            "experimental/native-compatibility.json",
            "scripts/build-nirifx-session.py",
            "scripts/lib/native_build.py",
            "scripts/fixtures/quickshell/qs",
            "scripts/fixtures/pointer.c",
        ):
            with self.subTest(path=path):
                self.assertTrue(scope.native_build(["README.md", path]))
        for path in ("README.md", "niri_fx/studio.js", "tests/test_setup.py"):
            self.assertFalse(scope.native_build([path]))
        for pattern in scope.NATIVE_PATTERNS:
            self.assertTrue(list(ROOT.glob(pattern)), pattern)

    def test_shared_contracts_rendering_and_unknown_paths_force_the_full_suite(self):
        for path in (
            "niri_fx/cli.py",
            "niri_fx/model.py",
            "niri_fx/pointer.py",
            "niri_fx/profiles.py",
            "niri_fx/catalog.py",
            "niri_fx/parameters.py",
            "niri_fx/effects.py",
            "niri_fx/preview.py",
            "niri_fx/studio.py",
            "niri_fx/library.py",
            "niri_fx/preview.html",
            "niri_fx/effect-core.js",
            "niri_fx/pointer-preview.js",
            "niri_fx/fragment-preview.js",
            "niri_fx/fragment-controls.js",
            "niri_fx/studio.css",
            "niri_fx/shaders/compact.glsl",
            "niri_fx/new-agent-module.py",
            "scripts/ci_scope.py",
            "tests/test_ci_scope.py",
            ".github/workflows/checks.yml",
            "scripts/build-gallery.py",
            "scripts/build-site.py",
            "scripts/browser-smoke.mjs",
            "scripts/lib/browser.mjs",
            "scripts/pointer-preview-reference.py",
            "tests/fixtures/pointer-native-reference.json",
            "tests/pointer-preview.test.mjs",
            "tests/pointer-preview-browser.test.mjs",
            "tests/fragment-motion-render.test.mjs",
            "scripts/fragment-preview-reference.py",
            "tests/fixtures/fragment-native-reference.json",
            "tests/fragment-preview.test.mjs",
            "tests/fragment-preview-browser.test.mjs",
            "tests/fragment-controls-browser.test.mjs",
            "niri_fx/shaders/fragment-motion.glsl",
            "tests/future-native-test.py",
            "scripts/test-new-native-feature.py",
            "experimental/future.patch",
            "docs/gallery/index.html",
            "docs/gallery/gallery.js",
            "docs/gallery/gallery.css",
            "docs/benchmarks/future-result.json",
            "examples/profiles/pointer-preview-gentle.json",
            "niri_fx/__init__.py",
            "pyproject.toml",
            "MANIFEST.in",
            "package.json",
            "tests/helpers.mjs",
            "tests/test_native_library.py",
            "scripts/check-docs.py",
            "future-feature/file.txt",
        ):
            with self.subTest(path=path):
                self.assertEqual(scope.required_checks([path]), (True, True))
                self.assertEqual(
                    scope.required_checks(
                        ["docs/development/validation.md", "niri_fx/agent.py", path]
                    ),
                    (True, True),
                )
        self.assertEqual(scope.required_checks([]), (True, True))

    def test_renamed_code_includes_its_deleted_source_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            def git(*args):
                return (
                    subprocess.check_output(
                        ["git", "-C", directory, *args], stderr=subprocess.DEVNULL
                    )
                    .decode()
                    .strip()
                )

            git("init")
            (root / "runtime.py").write_text("print('fixture')\n")
            git("add", ".")
            base = git("write-tree")
            git("mv", "runtime.py", "README.md")
            head = git("write-tree")
            run = subprocess.run
            with patch.object(
                scope.subprocess, "run", side_effect=lambda *a, **kw: run(*a, cwd=directory, **kw)
            ):
                paths = scope.changed_paths(base, head)
            self.assertEqual(set(paths), {"runtime.py", "README.md"})
            self.assertFalse(scope.documentation_only(paths))
            self.assertEqual(scope.required_checks(paths), (True, True))

    def test_known_file_rename_to_unknown_destination_still_requires_rendering(self):
        # Git's no-renames comparison includes both paths; a new module cannot
        # inherit the old module's reviewed exemption merely by being renamed.
        self.assertEqual(
            scope.required_checks(["niri_fx/agent.py", "niri_fx/automation.py"]), (True, True)
        )

    def test_manual_runs_and_missing_history_always_emit_full_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output"
            for event in ("workflow_dispatch", "release", "push", "pull_request", "future_event"):
                output.write_text("")
                subprocess.run(
                    ["python3", str(ROOT / "scripts/ci_scope.py"), "--event", event],
                    env=os.environ | {"GITHUB_OUTPUT": str(output)},
                    check=True,
                    capture_output=True,
                )
                self.assertEqual(output.read_text(), EVERYTHING)

    def outputs(self, event, ref, paths):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output"
            with (
                patch.object(scope, "changed_paths", return_value=paths),
                patch.dict(os.environ, {"GITHUB_OUTPUT": str(output)}),
                patch("sys.argv", ["ci_scope.py", "--event", event, "--ref", ref]),
                patch("builtins.print"),
            ):
                scope.main()
            return output.read_text()

    def test_manual_and_release_runs_ignore_an_otherwise_cheap_diff(self):
        for event in ("workflow_dispatch", "release"):
            self.assertEqual(self.outputs(event, "main", ["README.md"]), EVERYTHING)
        for event, ref, paths in (
            ("pull_request", "release/0.19.0", ["README.md"]),
            ("pull_request", "release", ["README.md"]),
            ("push", "refs/heads/release/0.19.0", ["README.md"]),
            ("push", "refs/tags/v0.19.0", ["README.md"]),
            # A new version number is a release on any branch.
            ("pull_request", "feat/effects", ["niri_fx/__init__.py"]),
            ("push", "refs/heads/main", ["niri_fx/__init__.py", "README.md"]),
        ):
            with self.subTest(event=event, ref=ref):
                # Only the compositor build follows the files; nothing else may shrink.
                self.assertEqual(
                    self.outputs(event, ref, paths),
                    EVERYTHING.replace("native=true", "native=false"),
                )
                self.assertEqual(
                    self.outputs(event, ref, [*paths, "experimental/niri-swap.patch"]), EVERYTHING
                )

    def test_successful_comparison_emits_every_output(self):
        for paths, full, renderer, native, packages in (
            (["README.md"], "false", "false", "false", "[]"),
            (["niri_fx/agent.py"], "true", "false", "false", "[]"),
            (["niri_fx/model.py"], "true", "true", "false", "[]"),
            (["experimental/niri-movement.patch"], "true", "false", "true", COMPLETE_AND_LIGHT),
            ([], "true", "true", "false", "[]"),
        ):
            with self.subTest(paths=paths):
                self.assertEqual(
                    self.outputs("pull_request", "fix/ui", paths),
                    f"full={full}\nrenderer={renderer}\nrelease=false\n"
                    f"native={native}\npackages={packages}\n",
                )

    def test_optional_builds_always_report_and_reject_missing_results(self):
        for name, step, good, bad in (
            (
                "arch-package",
                "Require every selected package",
                (("success", '["niri-fx"]', "success"), ("success", "[]", "skipped")),
                (
                    ("failure", "", "skipped"),
                    ("success", "", "skipped"),
                    ("success", "[]", "success"),
                    ("success", '["niri-fx"]', "skipped"),
                    ("success", '["niri-fx"]', "failure"),
                    ("success", '["niri-fx"]', "cancelled"),
                ),
            ),
            (
                "native-compatibility",
                "Require the selected compositor build",
                (("success", "true", "success"), ("success", "false", "skipped")),
                (
                    ("failure", "", "skipped"),
                    ("success", "", "skipped"),
                    ("success", "maybe", "skipped"),
                    ("success", "true", "skipped"),
                    ("success", "true", "failure"),
                    ("success", "false", "failure"),
                ),
            ),
        ):
            workflow = (ROOT / f".github/workflows/{name}.yml").read_text()
            # A skipped workflow leaves a required check waiting forever.
            self.assertNotIn("paths:", workflow.split("\njobs:\n", 1)[0])
            result = workflow.split("\n  result:\n", 1)[1]
            self.assertIn("    if: always()\n", result)
            block = result.split(f"      - name: {step}\n", 1)[1].split("        run: |\n", 1)[1]
            script = "\n".join(line[10:] for line in block.splitlines())
            for cases, succeeds in ((good, True), (bad, False)):
                for selection, selected, build in cases:
                    with self.subTest(workflow=name, selected=selected, build=build):
                        checked = subprocess.run(
                            ["bash", "-e", "-c", script],
                            env=os.environ
                            | {
                                "SELECTION_RESULT": selection,
                                "SELECTED": selected,
                                "PATCHES_RESULT": build,
                                "BUILD_RESULT": build,
                            },
                            capture_output=True,
                            timeout=5,
                        )
                        self.assertEqual(checked.returncode == 0, succeeds)

    def test_only_a_known_ordinary_change_may_leave_old_recordings(self):
        workflow = (ROOT / ".github/workflows/checks.yml").read_text()
        block = workflow.split("      - name: Check documentation, media and changelog\n", 1)[1]
        lines = []
        for line in block.split("        run: |\n", 1)[1].splitlines():
            if not line.startswith("          "):
                break
            lines.append(line[10:])
        script = 'python() { printf "%s\\n" "$@"; }\n' + "\n".join(lines)
        for release, allowed in (("false", True), ("true", False), ("", False), ("maybe", False)):
            with self.subTest(release=release):
                shown = subprocess.run(
                    ["bash", "-e", "-c", script],
                    env=os.environ | {"RELEASE_CHECKS": release},
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=5,
                ).stdout
                self.assertEqual("--allow-stale-recordings" in shown, allowed)

    def test_required_workflow_jobs_reject_failed_or_malformed_selection(self):
        # Execute the actual guards instead of testing a second implementation.
        # No YAML dependency is needed for these literal, indented shell blocks.
        workflow = (ROOT / ".github/workflows/checks.yml").read_text()
        guards = workflow.split("      - name: Require successful check selection\n")[1:]
        self.assertEqual(len(guards), 2, "Both validate and browser must keep their guard")
        for block in guards:
            lines = []
            for line in block.split("        run: |\n", 1)[1].splitlines():
                if not line.startswith("          "):
                    break
                lines.append(line[10:])
            for result, full, renderer, succeeds in (
                ("success", "true", "true", True),
                ("success", "true", "false", True),
                ("success", "false", "false", True),
                ("success", "false", "true", False),
                ("success", "", "false", False),
                ("success", "true", "", False),
                ("success", "false", "maybe", False),
                ("failure", "true", "true", False),
                ("cancelled", "false", "false", False),
                ("skipped", "false", "false", False),
            ):
                with self.subTest(result=result, full=full, renderer=renderer):
                    checked = subprocess.run(
                        ["bash", "-e", "-c", "\n".join(lines)],
                        env=os.environ
                        | {
                            "SELECTION_RESULT": result,
                            "FULL_CHECKS": full,
                            "RENDER_CHECKS": renderer,
                        },
                        capture_output=True,
                        timeout=5,
                    )
                    self.assertEqual(checked.returncode == 0, succeeds)

    def test_browser_aggregate_requires_every_selected_suite(self):
        workflow = (ROOT / ".github/workflows/checks.yml").read_text()
        browser = workflow.split("  browser:\n", 1)[1]
        self.assertIn("needs: [changes, browser-tests, browser-render]", browser)
        self.assertIn("    if: always()\n", browser)
        block = browser.split("      - name: Require every selected browser suite\n", 1)[1]
        lines = []
        for line in block.split("        run: |\n", 1)[1].splitlines():
            if not line.startswith("          "):
                break
            lines.append(line[10:])
        states = ("success", "failure", "cancelled", "skipped", "")
        for renderer in ("true", "false", "", "maybe"):
            for tests_result in states:
                for render_result in states:
                    with self.subTest(renderer=renderer, tests=tests_result, render=render_result):
                        expected = "success" if renderer == "true" else "skipped"
                        checked = subprocess.run(
                            ["bash", "-e", "-c", "\n".join(lines)],
                            env=os.environ
                            | {
                                "RENDER_CHECKS": renderer,
                                "BROWSER_TESTS_RESULT": tests_result,
                                "BROWSER_RENDER_RESULT": render_result,
                            },
                            capture_output=True,
                            timeout=5,
                        )
                        self.assertEqual(
                            checked.returncode == 0,
                            renderer in {"true", "false"}
                            and tests_result == expected
                            and render_result == expected,
                        )

    def test_rendering_jobs_cover_all_independent_matrices(self):
        workflow = (ROOT / ".github/workflows/checks.yml").read_text()
        render = workflow.split("  browser-render:\n", 1)[1].split("  browser:\n", 1)[0]
        cases = re.findall(r'suite: (\w+)\n\s+aspect: "([^"]*)"', render)
        self.assertCountEqual(
            cases,
            [("shapes", "0.25"), ("shapes", "1"), ("shapes", "4"), ("motion", ""), ("studio", "")],
        )
        self.assertIn("fail-fast: false", render)
        self.assertIn(
            'render_command=(python scripts/studio-e2e.py --suite "$RENDER_SUITE")', render
        )
        self.assertIn('render_command+=(--shape-aspect "$SHAPE_ASPECT")', render)
        tests = workflow.split("  browser-tests:\n", 1)[1].split("  browser-render:\n", 1)[0]
        self.assertIn("npm run test:browser", tests)
        # Every shard of the total must run, or some files would be skipped unnoticed.
        shards = re.findall(r'"(\d)/(\d)"', tests)
        self.assertEqual(shards, [(str(i + 1), str(len(shards))) for i in range(len(shards))])
        self.assertTrue(shards)
        self.assertIn("fail-fast: false", tests)
        self.assertIn("NIRIFX_TEST_SHARD: ${{ matrix.shard }}", tests)

    def test_invalid_revision_cannot_be_interpreted_as_a_git_option(self):
        with self.assertRaises(ValueError):
            scope.changed_paths("--output=somewhere", "a" * 40)
