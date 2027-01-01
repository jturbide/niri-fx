# Contributing

Small, focused changes are welcome. For a larger feature, open an issue first and describe
what it should do. NiriFX targets Niri only. The [roadmap](ROADMAP.md) lists open work, and
the [development notes](docs/development/README.md) explain the code.

If you use an AI agent, it should also read [AGENTS.md](AGENTS.md).

## Set up

You need Python 3.10 or newer, and Node 22 or newer for the browser code. NiriFX itself has
no Python dependencies; these are development tools. Image tests need Python 3.11.

Fork the repository, then clone your fork. The `--filter` option leaves out old versions of
the recordings, which saves most of the download.

```sh
git clone --filter=blob:none https://github.com/YOUR-NAME/niri-fx.git
cd niri-fx
git remote add upstream https://github.com/jturbide/niri-fx.git
git fetch --filter=blob:none upstream main
git switch -c my-change upstream/main
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements/requirements-dev.txt
npm ci --ignore-scripts
python3 -m niri_fx studio
```

## Checks

```sh
python3 scripts/check.py         # about a minute; add --fix to format your code first
```

It runs the style, unit and documentation checks that your change needs, and says which
slower checks GitHub will run. Install `glslangValidator` if you change a shader. This is
enough to open a pull request. For some changes you can also run more yourself:

| If you change | Also run |
| --- | --- |
| Studio or a shader | `npm run test:browser` and `python3 scripts/studio-e2e.py` (Chromium, up to 15 minutes; `--suite studio`, `shapes` or `motion` runs a part) |
| Installing or first use | `node scripts/test-first-use.mjs`; add `--wheel FILE` for a built package or `--inir-root DIR` for iNiR |
| The guided menu | `python3 scripts/test-terminal.py` |
| The Quickshell or GTK picker | `python3 scripts/test-quickshell-picker.py` or `python3 scripts/test-gtk-picker.py` |
| A compositor patch | The [build and nested tests](docs/development/compositor.md#build-and-test) |
| Pointer or fragment math in a patch | `python3 scripts/pointer-preview-reference.py` or `fragment-preview-reference.py`, then again with `--check` |
| A shader, with Niri installed | `python3 scripts/validate.py --require-glsl --require-niri` |
| A preset, look or recording | `python3 scripts/build-gallery.py` ([recordings](docs/development/recordings.md)) |
| Arch packaging | The [packaging checks](packaging/arch/README.md) |

Nested tests open their own Niri and run inside a Niri session. On another desktop, over SSH
or in CI, put `python3 scripts/run-nested.py --` in front (needs `sway`). Without Quickshell,
install `PySide6-Essentials` and put `scripts/fixtures/quickshell` first on `PATH`. Frame-time
limits in the fragment tests need a GPU. Never replace someone's login compositor to run a
test.

Tests use temporary files. Never point them at your own config.

## Clean up

```sh
python3 scripts/clean.py         # list leftovers; add --delete to delete them
```

It finds merged branches, finished worktrees and clones, and old build and recording output.
It keeps the last 7 days, unmerged or uncommitted work, and any folder with a `.keep` file.
Sign in to `gh` so that it can recognize squash-merged branches.

## Code

- Python: Ruff, 100 columns. JavaScript, CSS and HTML: Prettier and ESLint. QML: `qmlformat`.
- Options and presets are defined once, in Python. The Python and browser versions must give
  the same result.
- Comment on units, limits, ordering and reasons, not on what each line does.
- Test behavior that can break.
- Saving, registering, previewing and applying are separate steps. Every write goes through a
  reviewed plan with undo.
- Built-in looks leave resize, move and drag effects unset. Stock exports never contain
  settings that only the NiriFX session understands.

## Documentation

Each subject has one page. Update that page instead of adding another, and link to it from
elsewhere.

- User guides in `docs/` say what something does and how to use it. Write for someone who has
  never seen NiriFX.
- Design, tests and measurements go in `docs/development/`.
- History goes in the [changelog](CHANGELOG.md), and future work in the [roadmap](ROADMAP.md).
- `docs/presets.md`, `docs/settings.md` and the gallery are generated. Run
  `python3 scripts/build-gallery.py`.
- Say clearly when something needs the NiriFX session or has not been tested.

## Pull requests

- Say what was wrong, what changed and how you checked it.
- Add a line under **Unreleased** in the changelog if users will notice the change.
- Keep personal configs, local paths, tokens, logs and binaries out of the repository. A
  folder named "internal" is still public; use the ignored `artifacts/` folder.
- Use made-up content in screenshots and recordings.

What happens next:

- The maintainer approves the first run of the checks for a new contributor.
- GitHub runs only what your change needs. Documentation takes about 2 minutes, most code 5
  to 7, and a change to the compositor or its package about 15. A file that
  [`ci_scope.py`](scripts/ci_scope.py) does not recognize runs every ordinary check.
- **You do not need to record existing GIFs again** after changing Studio, a shader or a
  compositor patch. The checks list the outdated ones, and the maintainer records them before
  the next release. A new or retuned preset still needs its
  [own recording](docs/development/recordings.md); ask for help if you cannot make one.

Contributions are [MIT](LICENSE), except changes to the Niri patches and the browser previews
derived from them, which are [GPL-3.0-or-later](experimental/COPYING-NIRI). Keep the credit for
any code you bring in. There is no CLA.
