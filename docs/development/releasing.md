# Releasing

NiriFX is in 0.x. A minor version may change commands or file formats, if the changelog says
how to migrate. Presets and saved files from earlier versions should keep working.

## Changelog

Add user-visible changes to **Unreleased** in the same pull request, under Added, Changed,
Fixed or Removed. For a release, move them under the new version and date, and leave an empty
**Unreleased** heading. Keep `pyproject.toml` and `niri_fx/__init__.py` in step.

## Steps

1. Run `python3 scripts/check-docs.py` and record every clip it calls outdated. Then run the
   [checks](../../CONTRIBUTING.md#checks), including `--require-niri` validation and
   the browser suite. For rendering changes, also run the matching nested checks.
2. Build with `python3 -m build`. Install the wheel in a new virtual environment and run
   `render` and `preview` outside the checkout. From the unpacked source archive, build a
   wheel and run `python3 scripts/check-native-compatibility.py matrix`.
3. Look for credentials and private content in the diff, images and archives.
4. Make a signed version commit on a branch and open a pull request. Merge only when
   `lint`, `validate (3.10)`, `validate (3.14)`, `browser`, `Arch niri-fx`,
   `Arch niri-fx-git` and `Arch niri-fx-lite` pass on that exact commit. Changing the
   version number makes GitHub run all of them, except the separate compositor build, which
   follows the files that changed.
5. After the merge, with the maintainer's approval, tag it:

   ```sh
   git switch main && git pull --ff-only
   git verify-commit HEAD
   git tag -s vX.Y.Z -m "NiriFX X.Y.Z"
   git verify-tag vX.Y.Z
   git push origin vX.Y.Z
   ```

6. Create a draft GitHub release named `NiriFX X.Y.Z` with the changelog entry as notes and
   the 0.x prerelease label. Attach the wheel and source archive, check them, then publish.
7. Update the [Arch packages](../../packaging/arch/README.md#publish-an-update).
8. If you built in a folder under `artifacts/`, remove its source copies and archives. Notes,
   logs and Arch packages stay:

   ```sh
   python3 scripts/clean.py --days 0 --delete artifacts/release-X.Y.Z
   ```

There is no PyPI upload. Never skip signing or a required check to finish a release.

A change to the compositor patches also needs an optimized session build, clean patch
application for the pinned Niri commit, and the nested checks. Say in the release notes what
was tested. Passing in a container or a nested window does not mean it works as a real login.

## Before 1.0

From 1.0, the public interface stays compatible through 1.x. That covers the documented
commands and JSON output, saved looks, preset names, undo history and documented picker
APIs. Python modules, shader text and the page structure of Studio are internal. The first
reference cases are in
[`tests/fixtures/compatibility`](../../tests/fixtures/compatibility/v0.19/contract.json).

- [ ] List every stable command, format and API, and label the experimental ones.
- [ ] Keep reference documents and commands that every later 1.x must pass.
- [ ] Test updates between published packages, including saved looks and undo history.
- [ ] Test stale reviews, outside edits, failed writes and recovery.
- [ ] Publish which Niri, Python and shell versions are supported, and for how long.
- [ ] Decide whether the NiriFX session is stable or stays experimental, after the
      [real login checks](../session.md#check-it-before-daily-use).
