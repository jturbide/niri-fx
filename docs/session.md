# The NiriFX session

Niri has no way for a config file to animate moving, swapping or dragging windows. The
NiriFX session adds that. It is Niri 26.12 with four patches, installed next to your
normal Niri and chosen at the login screen.

> **Status:** experimental. It builds, installs and runs in nested windows and
> automated tests. It has not been tested yet as a real login with several monitors,
> screen sharing and suspend. Keep your normal **Niri** login entry, and see
> [what to check](#check-it-before-daily-use) first.

## Set it up on Arch Linux

1. Install the package. It compiles Niri, so allow some time and memory.

   ```sh
   paru -S niri-fx
   ```

2. Open **NiriFX Studio** from your normal Niri session. Under **Desktop settings**,
   choose **Review setup**, then **Apply for next login**.
3. Choose your effects. Under **Customize**, set **Move**, **Swap** or **Pointer
   wobble** to **NiriFX Style**, then press **Apply look**.
4. Log out and choose **NiriFX (package)** at the login screen.

Setup copies your current Niri config, so your shell, shortcuts and monitors come along.
It does not turn on any effect by itself.

The same setup from a terminal. The first command only shows the plan; the second applies
it, using the `plan_sha256` value from the first:

```sh
/usr/bin/niri-fx native adopt --config ~/.config/niri/config.kdl
/usr/bin/niri-fx native adopt --config ~/.config/niri/config.kdl \
  --apply --expect-plan PLAN_SHA256
```

## Set it up on other distributions

You need systemd, your distribution's Niri package, Rust 1.88 or newer, and
[Niri's build dependencies](https://niri-wm.github.io/niri/Getting-Started.html#building).

1. Install the NiriFX tools from a [release file](getting-started.md#from-a-release-file)
   and keep that folder: the login entry uses it. Below, `niri-fx` means
   `~/.local/share/niri-fx/venv/bin/niri-fx`.
2. In a source checkout of the same version, build the compositor. The last lines print
   the folder it created.

   ```sh
   python3 scripts/build-nirifx-session.py
   ```

3. Review the installation, then run it again with
   `--apply --expect-plan PLAN_SHA256`:

   ```sh
   niri-fx native install --candidate /path/to/printed/folder \
     --config ~/.config/niri/config.kdl
   ```

4. Copy the login entry where your display manager looks for it:

   ```sh
   sudo install -Dm644 ~/.local/share/niri-fx/native/session/niri-fx.desktop \
     /usr/local/share/wayland-sessions/niri-fx.desktop
   ```

5. Log out and choose **NiriFX**.

## Change effects

Use Studio as usual. When you are logged in to the NiriFX session, **Apply look** changes
the effects right away and keeps them for the next login. From normal Niri it prepares
them for the next NiriFX login. The summary beside the button says which one applies.

## Keep one set of desktop settings

Setup copies your Niri config once. Later changes to your normal config do not reach the
NiriFX session unless you share it.

To share it, open Studio, choose **Share normal Niri settings** under **Desktop
settings**, review, then press **Share settings** and reopen Studio. From then on both
sessions follow your normal Niri config. NiriFX adds one `include` line to it for the
effects normal Niri supports, and keeps move, swap and drag effects in a separate file
that only the NiriFX session reads.

If the NiriFX session does not understand a newer Niri setting, choose **Review frozen
recovery**, then **Use recovery** in Studio. It goes back to the saved copy for the next
login and leaves your normal config alone.

## Update

**Arch package:** update the package, then open Studio and choose **Review update**. Or:

```sh
/usr/bin/niri-fx native adopt
/usr/bin/niri-fx native adopt --apply --expect-plan PLAN_SHA256
```

Use the full `/usr/bin/niri-fx` path here, because plain `niri-fx` may still start the
version your session uses. Without this step the session keeps its previous version. Your
effects and settings are kept. The new compositor starts at the next login.

**Other installations:** keep the old tools folder and install the new release file into a
new one. Then update the tools:

```sh
/path/to/new-venv/bin/niri-fx native tools-update \
  --registered-entry /usr/local/share/wayland-sessions/niri-fx.desktop
```

Review, then repeat with `--apply --expect-plan PLAN_SHA256`. The first time, also add
`--bootstrap-runtime /path/to/old-venv` and follow the steps it prints. To update the
compositor, build and install it again as above.

## Go back

- **To normal Niri:** log out and choose **Niri**.
- **To the previous version or effects:** press **Undo last apply** in Studio, then
  **Restore previous**. Or run
  `niri-fx native rollback`, then again with `--apply --expect-plan PLAN_SHA256`.
- **To the previous tools:** `niri-fx native tools-rollback --registered-entry FILE`,
  where `FILE` is the login entry. For the Arch package it is
  `/usr/share/wayland-sessions/niri-fx-packaged.desktop`.

If Studio says the next login's build is missing or damaged, choose **Review recovery**.
It selects the previous version, or clears the selection so you can set up again.

## Free disk space

Each change of effects keeps its own copy of the compositor so you can go back. To delete
the ones nothing uses anymore, close Studio and run:

```sh
niri-fx native cleanup
niri-fx native cleanup --apply --expect-plan PLAN_SHA256
```

This cannot be undone. The current, running and previous versions are always kept.
`niri-fx native status` lists what is installed and what each copy is for.

## Check it before daily use

These need a real login and have not been verified on real hardware yet. If you try them,
a [compatibility report](https://github.com/jturbide/niri-fx/issues/new?template=compatibility_report.yml)
helps.

- [ ] Your shell, monitors, shortcuts and input settings load.
- [ ] Windows stay usable while opening, closing, resizing, moving and swapping.
- [ ] Dragging works: pause, change direction, drop.
- [ ] Windows move correctly between monitors with different sizes and scales.
- [ ] Unplugging and replugging a monitor leaves windows reachable.
- [ ] Screen sharing works, and windows you block from capture stay hidden.
- [ ] Lock, unlock, suspend and resume work.
- [ ] Logging out and choosing normal **Niri** works.
