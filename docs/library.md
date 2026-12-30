# Choose and combine window effects

Open `niri-fx studio`, choose a complete look and watch its preview. **Apply look**
uses the reviewed selection; **Customize** opens individual action choices and
detailed tuning. **My looks** holds saved profiles. **Desktop settings** holds
session setup, updates and installation details.

This interface arrived in 0.24. In earlier versions, **Combos → Recommended** opens
complete looks and **Review & apply** starts the activation review. Close and reopen
Studio after updating; an existing window keeps the interface it loaded.

The footer shows the Studio version and **UI build**. Use both when reporting
an issue or comparing the installed app with Web Studio; development builds can
share a version number. After updating the installed tools, close and reopen
Studio. Existing windows keep the editor they loaded.

Local Studio reports when
its shared launcher selects a different installation, including builds with the
same version. Save or export unsaved changes before reopening. **Check installation**
in **About this Studio** refreshes the read-only check and explains the current
installation. See
[tool updates](tool-updates.md#check-an-open-studio) for unfinished migrations and
source installations. The compositor has its own identity under
**Session details and saved recipe** when using a NiriFX session.

![Choose a look, mix actions and export a profile](gifs/workflow-library.gif)

## First use: choose, apply and undo

After [installation](getting-started.md#install-and-open-library), open
`niri-fx studio`. **Looks** opens recommended complete looks. Choose **Fragment
Flow**, or another card, to preview its opening and closing sequence. The
selection changes only the draft. The app checks the proposed changes and shows
their summary beside **Apply look**; expand the file details to inspect the paths.
Changing a choice invalidates the old review immediately. Apply becomes available
when the latest selection has been reviewed.

Press **Apply look**, then open and close a test window to see the result. **Undo
last apply** returns to the settings from before Apply while keeping saved
profiles. Reopening the app with the same target, config and state directory
retains this history. Saving a named copy is optional and does not activate it.

The default connection uses an adopted shared configuration when its normal
source matches, including from stock Niri. Otherwise it recognizes a verified
managed NiriFX session, then detects iNiR's helper or uses standalone Niri.
Shared mode updates watched files through the reviewed Apply action; see
[shared settings](shared-settings.md). With a matching frozen NiriFX session,
Apply loads the reviewed effects immediately and saves them for the
next login. You do not need to open your shell's settings. When a matching session
is unavailable, `niri-fx studio --target native` lets you prepare effects with
an Apply summary that selects them for the next login instead. Choose an
explicit [connection](#one-interface-different-configuration-owners) if several
shells coexist or another tool owns the animation file. Previewing, naming and
saving do not require registration of the built-in catalog.

## Pick a look

**Looks → Recommended** shows five complete combos, beginning with Fragment Flow.
Soft Landing offers a quiet frosted exit; Ribbon Current has flowing strips;
Playful Motion combines a spring with bubbles; Geometric Flow uses triangles and
hexagons. Single-style recommendations and coordinated action sets remain
available through **Customize**, along with collections, **Favorites**, **My looks** and **All effects**.
Searching Recommended searches the full built-in catalog.
Choosing a card replays the actual shader preview without changing your desktop.
Studio reviews the draft automatically in the local app; only Apply writes it.

**Customize → Action settings and optional effects** shows all action choices together, with Pointer wobble below.
Each has **Preserve / NiriFX Style / Off**. Preserve keeps
the underlying desktop or shell configuration; Off disables the selected action.
Choose a preset after selecting NiriFX Style.

Choose **Different styles per action** to mix effects, or **Same style for each
NiriFX Style action** to share a style across actions already set to NiriFX Style.
Preserve and Off choices stay unchanged. If a shared style cannot support a
selected resize or movement action, its existing style stays selected and the
interface explains why. See [action choices](profiles.md#choose-which-actions-to-customize).

Use **Tune** beside an action for its detailed settings. Returning to Looks
keeps those edits. Refined actions show the matching combo name, such as
**Fragment Flow · Open**; **Custom settings** identifies settings that no longer
match a built-in style or combo action. Undo/Redo also works for combo changes. Updated NiriFX builds support a separate Swap style for explicit `swap-window-left`
and `swap-window-right` commands. Dragging and column reordering keep the Move
style. Preserve uses the underlying swap settings, which follow Move when unset.
Older retained builds require an update before applying a separate Swap choice.

**Pointer wobble** controls whole-window bending during dragging independently of the
window style, with a browser preview in version 0.18 and newer. Select **NiriFX Style**, choose Gentle, Rubber Sheet or
Release Settle, then expand its controls to tune strength, damping and frequency.
**Preserve** leaves
the underlying pointer behavior alone; **Off** stores an explicit zero-strength
override. Continuous fragments use Move instead: Pointer wobble Off leaves them
enabled, while Move Off disables fragment dragging and timed Move effects. Changing
the shared window style preserves the separate wobble choice.
See [pointer-driven wobble](pointer-wobble.md) for its compositor requirements.

**NiriFX 0.21:** the Move view also offers **Gentle**, **Tear** and
**Cascade** continuous-fragment cards in Recommended and All effects. Each
selects its movement material and response together. **Fragment response** in
the combo controls offers the same choices; expand **Customize fragment response**
to edit delays, batches, catch-up, spread, rotation, tilt and release timing.
Custom values, JSON, share links and My looks work online, offline and locally.
Move Off, Preserve or an incompatible material keeps these values dormant;
**Timed movement** removes them. Applying continuous behavior requires a
compatible NiriFX session. See [portable responses](profiles.md#portable-fragment-response).

## Preview the sequence

Press **Replay look** to play the selected opening effect, hold the intact
window and finish with its closing effect. Each action uses its own settings and
duration. Resize and movement join the sequence only when explicitly selected in
the combo. Preserve uses no invented animation: its real behavior needs the
desktop context. Off shows the action's endpoint immediately. Previewing leaves
the saved document and your desktop configuration unchanged.

The movement phase uses the NiriFX movement shader on a synthetic path. It
does not test native compositor movement or desktop springs. See the
[movement guide](movement.md) for live support and the
[desktop motion recordings](desktop-motion.md) for workspace, camera and overview
behavior. If the profile explicitly selects pointer drag with strength above
zero, the combo also plays a scripted drag and release before closing. **Preserve** and **Off** add no pointer phase. Use **Tune** to adjust
any shader action before previewing again.

For an interactive pointer preview, choose **Try pointer wobble**, then drag the
sample window, reverse direction and release. **Play drag demo** runs the same
repeatable path used by the combo; Enter or Space also starts it while the canvas
has keyboard focus. **Reset position** recenters the window, and **Return to
effects** or Escape restores the editor view without changing the profile.

These browser previews use the native spring and shader math with synthetic
window content. They do not test compositor input routing, layout, capture
behavior or display latency. With **Reduced motion**, interactive dragging moves
the sample directly without deformation or settling, and combo playback skips
the pointer phase. Previewing is available without a patched compositor.

From 0.23, selecting **Gentle**, **Tear** or **Cascade** under
continuous fragments starts a sample drag. Choose **Try fragment dragging** to
grab the sample yourself, pause, reverse direction and release it. Distant pieces
wait near their previous positions before catching up; regrabbing during settling
keeps their motion. **Play drag demo**, Enter or Space provides a repeatable path.
**Reset position** recenters the sample, and Escape returns to the editor. The
preview uses your saved response settings and native-checked square-mesh math.
Reduced motion moves the sample directly without breakup. It does not verify
desktop input, capture, output scaling or compositor performance.

## Save, export or apply

- **Save to My looks** asks for a name and keeps an editable document without activation.
  An existing name shows **Replace saved look** before replacing that Library copy.
- **Download look** produces a portable JSON style/profile for every supported setup.
- **Export stock Niri config** produces stock Niri shaders. Move, Swap and pointer settings are omitted.
- **Export NiriFX session config** appears when Move, Swap or pointer settings are selected.
  It includes those choices for the matching NiriFX compositor. Neither download activates settings.
- In the installed app, the inline review lists the configuration changes.
  **Apply look** activates exactly that reviewed selection. **Check again** retries a
  failed review. Choosing a different look prepares a new review when the desktop
  connection is ready. If its initial status check failed, **Check again** first
  reconnects and then reviews your latest selection.
- **Undo last apply** restores this app's most recent change for the same setup and config. Later file edits
  cause a conflict rather than being overwritten.

From 0.21, saved profiles, JSON and share links carry action choices,
pointer-wobble settings and the complete **Gentle / Tear / Cascade
continuous-fragment response**. NiriFX config exports include an active response;
stock config exports omit it. See [continuous fragments](fragment-drag.md#native-settings).

Local Studio shows **Session setup** under **Desktop settings**. Install the complete
package if needed, then review and apply a first setup or update there. Package installation
and selecting the next-login runtime are separate steps. Save your draft and
reopen Studio afterward to use the selected tools. Your running desktop stays
unchanged until the next login. See [Arch setup](arch-linux.md).

For frozen configurations, the **NiriFX session** (`native`) target offers live Apply when the running
compositor matches the selected build and verifies the required renderer contracts.
Otherwise, its Apply summary explains that the selection is for the next login. Each selection retains a separate
binary/configuration pair for reviewed rollback. See [managed session editing](native-session.md#choose-effects-in-studio)
for baseline semantics and continuous fragment presets.

The profile name identifies saved looks. Names are case insensitive; spaces,
underscores and hyphens map to the same saved ID. Local profiles live in the
Studio state directory; use `--state` to select a separate library and Apply
history. Web/offline profiles stay in that browser's local storage. Both libraries
hold up to 100 profiles. Export JSON to keep or transfer them; clearing browser
data removes browser-saved profiles.

## Manage My looks

Choose a saved card to reveal **Save a copy**, **Rename saved profile** and
**Remove saved profile**. A copy suggests an unused name and keeps the original.
Rename keeps the settings and favorites; it cannot replace another profile.
Remove asks for confirmation and leaves the current preview available to export
or save again. Cancel or press Escape to leave the saved document untouched.

These actions manage Library copies only. Applied settings, shell registry
entries and Restore snapshots remain separate. A profile imported from a shell
is labeled **from shell**: save a Library copy before managing it here.

Another local Studio session's edits are checked before replacing, renaming or
removing a profile. Browser saves also preserve other entries and reject a
changed profile from another tab. Refresh or reload before trying again after a
conflict. Damaged or unsupported documents are skipped with a message, so valid
profiles remain available; browsing does not repair or remove their data.

Use **Download look** to back up a selected profile or transfer it between the
online Studio and an installed app. **Import preset**, then **Save to My looks**
adds the imported document to the current Library. Browser storage is local to
the current browser and site; it does not sync to another computer.

Resize is explicitly chosen per profile. Movement can be previewed and saved on
every setup. Live activation requires the verified NiriFX compositor and
the separate **Apply movement** checkbox on the standalone target.
Pointer wobble has its own **Apply pointer wobble** checkbox, available
only for a verified running pointer renderer on the standalone target. Choosing
another pointer setting clears that consent. An iNiR or Noctalia adapter applies
stock actions only; its portable JSON retains the NiriFX session choices.

For one recipe across stock Niri and the NiriFX session, use
[shared desktop settings](shared-settings.md). Studio then updates common and
native effects together while your normal desktop settings stay in place.

## One interface, different configuration owners

| Setup | Launch | Apply path |
| --- | --- | --- |
| Plain Niri, Waybar or a custom shell | `niri-fx studio --target standalone` | Existing standalone setup, reviewed include and snapshots |
| iNiR, including iRiS | `niri-fx studio --target inir --active` | Installed iNiR serializer, external registry and watched animation block |
| DankMaterialShell / Material Shell | Use the NiriFX launcher's Studio entry | Standalone include outside DMS-owned files |
| Noctalia 5 with Niri Animations | Connect the folder/file below | Existing picker's preset folder and target file |
| NiriFX session, with any shell | `niri-fx studio` | Reviewed live Apply on a matching build, plus next-login selection |
| Web Studio | [Open online](https://jturbide.github.io/niri-fx/studio/) | Preview, browser-saved profiles and downloads |

All paths share the same FX, presets, profiles and combo builder. No bar or
Quickshell variant is required to use the app. Desktop activation uses Niri's
rendering hooks and the selected configuration owner.

For Noctalia, use the same paths already configured in Niri Animations:

```sh
niri-fx studio --target noctalia \
  --preset-dir ~/.config/niri/nirifx-presets \
  --picker-file ~/.config/niri/animations.kdl
```

The target must already exist and be included directly by your Niri config.
Apply creates a named owned preset and updates the connected target's include,
preserving its global off/slowdown controls. It does not add another configuration
manager. Read the [Noctalia guide](noctalia.md) for first-time connection and its
optional NiriFX shortcut.

Outside a verified managed NiriFX session, the app chooses iNiR automatically
when its helper is installed. If several shells coexist, choose `--target`
explicitly, or launch through the appropriate
shell adapter. With iNiR, use its normal config/registry paths; an unrecognized
custom animation block requires an explicit `--base` instead of guessed timings.

## iRiS access without source changes

Use `niri-fx studio --target inir` or the NiriFX app launcher for Library,
customization and Restore. Preset registration uses iNiR's external registry;
it does not require changes to the shell's QML source.

The earlier compact Window Motion entry patched the iNiR checkout and could
block shell updates. New installation of that prototype is retired. Existing
users can [review and remove just that integration](desktop-updates.md#removing-the-earlier-compact-iris-entry)
while keeping their profiles and active effects. A future embedded entry needs
a supported upstream extension point.
