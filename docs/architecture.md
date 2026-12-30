# Architecture and maintenance contracts

NiriFX generates compositor configuration from validated parameter data. Its
full session combines the native effects in a patched Niri build; stock Niri
remains available for supported shader actions. Studio previews the same GLSL
source using a synthetic window texture, without a separate particle daemon or
shell-owned effect renderer.

## Dependencies flow toward the effect model

```mermaid
flowchart LR
    Catalog[Model and parameter catalog] --> Documents[Documents and profiles]
    Catalog --> Shaders[Shader generation]
    Documents --> Shaders
    Shaders --> Preview[Offline Studio document]
    Documents --> CLI[CLI and adapters]
    Shaders --> CLI
    Preview --> Server[Optional local Studio server]
    CLI --> Setup[Setup plans and registry writer]
    Setup --> Storage[Atomic file primitives]
```

Arrows mean “supplies data to,” not an execution order. The model, documents and
shader generation import no shell adapter, HTTP server or setup writer. A small
import-boundary test enforces that separation.

| Module | Responsibility and boundary |
| --- | --- |
| [parameters.py](../niri_fx/parameters.py), [model.py](../niri_fx/model.py) | Parameter types, limits, labels, family applicability, GLSL tokens and capability flags. No I/O. |
| [capabilities.py](../niri_fx/capabilities.py) | Separate movement/pointer parser probes, IPC executable identity and running renderer contracts. Read-only checks; never activates effects or substitutes a version string for a contract. |
| [diagnostics.py](../niri_fx/diagnostics.py) | Chooses doctor's inspected configuration and executable from explicit arguments or a verified running retained bundle. Keeps next-login selection separate; never executes paths supplied by an unverified IPC peer. |
| [presets.py](../niri_fx/presets.py) | Named built-in values. All built-ins leave resize off. |
| [catalog.py](../niri_fx/catalog.py) | Curated opening/closing recipes reference existing presets. Shared normalized documents and family labels feed every picker. No I/O. |
| [profiles.py](../niri_fx/profiles.py), [pointer.py](../niri_fx/pointer.py), [motion.py](../niri_fx/motion.py) | Immutable action choices, optional pointer settings and desktop springs. Null optional choices inherit; pointer strength zero explicitly disables deformation. No I/O. |
| [documents.py](../niri_fx/documents.py) | Named JSON validation, bounded reads and serialization. Independent of a shell registry. |
| [agent.py](../niri_fx/agent.py), [agent_data/nirifx/SKILL.md](../niri_fx/agent_data/nirifx/SKILL.md) | Offline operation map, canonical parameter metadata and packaged instructions for CLI consumers. No new transport or writer. |
| [effects.py](../niri_fx/effects.py), [shaders/](../niri_fx/shaders/) | GLSL assembly and KDL exports. Movement and pointer emission require separate explicit flags; combined native settings share one animation block. |
| [preview.py](../niri_fx/preview.py) | Catalog and self-contained HTML assembly from packaged assets. No network or state writes. |
| [effect-core.js](../niri_fx/effect-core.js) | Browser document validation, number formatting, shader expansion and KDL generation. No DOM, storage or WebGL. |
| [library.js](../niri_fx/library.js) | Ready-made selection, combo editing and saved-profile navigation using the Studio document and history. |
| [library.py](../niri_fx/library.py) | Document storage and reviewed activation adapters. Launch arguments fix all paths; Apply and Restore use existing transactions scoped to the same config and adapter. |
| [quick_tuning.py](../niri_fx/quick_tuning.py), [quick-tuning.js](../niri_fx/quick-tuning.js) | Data for the intensity, speed and glow sliders and the Surprise me moods, with pure browser functions that apply them to a look. Slider positions are read from the look and never stored. No DOM or I/O. |
| [studio.js](../niri_fx/studio.js) | UI state, history, action editing, synthetic WebGL preview and user-triggered save/download. |
| [motion-preview.js](../niri_fx/motion-preview.js) | Labelled Canvas move/swap concepts. Not a compositor renderer. |
| [pointer-preview.js](../niri_fx/pointer-preview.js) | Browser adaptation of the native analytical drag spring and inverse texture mapping, plus a deterministic synthetic input trace. No compositor input, layout or configuration writes. |
| [studio.py](../niri_fx/studio.py) | On-demand app launch and authenticated loopback HTTP transport. Delegates validation and writes. |
| [studio_installation.py](../niri_fx/studio_installation.py) | Read-only comparison between the running Studio's retained tool identity and the shared selection. Uses verified receipts; never runs another installation or changes desktop settings. |
| [integration.py](../niri_fx/integration.py) | iNiR base inheritance, ownership-aware registration and backups. Never selects a style. |
| [inir_serializer.py](../niri_fx/inir_serializer.py) | Checks the installed iNiR serializer API, captures one animation replacement and binds review to the executed source bytes. The helper is trusted installed code; this adapter is not an execution sandbox. |
| [picker.py](../niri_fx/picker.py), [qml/](../niri_fx/qml/), [gtk/](../niri_fx/gtk/) | Optional desktop launchers and reusable pickers. Toolkit views call the CLI through argument arrays; no shader renderer or configuration writer is duplicated in the UI. |
| [setup.py](../niri_fx/setup.py), [pack.py](../niri_fx/pack.py) | Inspectable plans, apply/restore snapshots, standalone includes and picker folders. |
| [storage.py](../niri_fx/storage.py) | Staged, flushed file writes and atomic replacement. Callers decide ownership, locking and symlink policy. |
| [native_build.py](../niri_fx/native_build.py), [native_session.py](../niri_fx/native_session.py) | Read-only native build evidence, retained desktop bundles and reviewed selection, rollback and repair of an unusable selection. Reuses setup plans and transactions; shared bundles delegate projection writes to native_shared. |
| [native_shared.py](../niri_fx/native_shared.py) | Shared normal configuration, stock/native effect projections, paired validation and independent frozen recovery. Native runtime paths are isolated by build identity. |
| [native_config.py](../niri_fx/native_config.py) | Bounded include-graph snapshots. Rewrites literal include paths while retaining file boundaries and positional merges; verifies the entire owned graph before selection. |
| [native_customization.py](../niri_fx/native_customization.py) | Validated profile recipes over an immutable baseline, creating a new retained bundle and reviewed next-login selection through setup transactions. Repeated edits replace one overlay rather than growing the include graph. |
| [native_live.py](../niri_fx/native_live.py) | Same-build managed-session reload over verified IPC, process-bound reload receipts and bounded configuration-load confirmation. Keeps immutable bundles and next-login transactions separate from active runtime evidence. |
| [native_install.py](../niri_fx/native_install.py) | Composes full-candidate staging, include snapshots, login-entry files and selector changes into the same reviewed setup transaction. No implicit builds, privileged registration or live restarts. |
| [native_package.py](../niri_fx/native_package.py), [native_upgrade.py](../niri_fx/native_upgrade.py) | Reviewed package adoption and upgrades. Copy pure-Python tools and the compositor into retained storage, keep exact saved shader bytes and shared settings, then select tools before the next-login compositor. Reuse setup transactions. |
| [package_session.py](../niri_fx/package_session.py), [native_tools_launcher.py](../niri_fx/native_tools_launcher.py) | Standard-library login and tools dispatchers. Verify retained ownership, hashes and inventories before execution; package login never adopts a candidate. |
| [native_runtime.py](../niri_fx/native_runtime.py), [native_storage.py](../niri_fx/native_storage.py) | Read-only advertised-session identity and bounded bundle storage inspection. No candidate execution, configuration writes or deletion decisions. |
| [native_cli.py](../niri_fx/native_cli.py), [native_entry.py](../niri_fx/native_entry.py), [native_login.py](../niri_fx/native_login.py) | CLI and staged per-user login entry. A process-bound runtime lease preserves upstream `niri.service` lifecycle; selection cannot restart a desktop. |
| [scripts/lib/browser.mjs](../scripts/lib/browser.mjs) | Isolated Chromium lifecycle and bounded CDP requests for tests, recording and measurement. Not a runtime dependency. |

## One catalog, two execution environments

Python and browser JavaScript intentionally both validate and expand shaders:
offline HTML must work without a Python process. Avoid separately maintained
parameter lists. `preview_catalog()` serializes the Python metadata, defaults,
capabilities and templates; the browser consumes that contract.

`integer` means a user value must be whole. `glsl_type` describes emitted GLSL
syntax: slice-loop bounds need integers, while whole particle counts participate
in float arithmetic. Number formatting uses six decimals with the same tie and
negative-zero behavior in both languages. Unknown shader tokens fail explicitly. `basic` controls initial editor visibility; it never removes values from saved documents. Family-specific resize templates share the two-texture sampling contract. The varied fragment search radius is derived from wave strength in both generators, with its coverage proof beside the shader loop.

Node checks compare every preset's opening, closing and supported resize source
against Python. Browser checks then exercise actual compiled pixels and the real
HTTP save path. Shared [document cases](../tests/fixtures/documents.json) cover
accepted and rejected input on both sides. Changing a schema requires updating
both validators and those cases together.

### Portable pointer settings

A schema 2 profile keeps four shader actions: open, close, resize and movement.
Each stores an effect, `null` (Preserve), or `"off"`. Schema 1 imports migrate
without changing action behavior. Without a fragment response, serialization
keeps schema 2 when no swap override exists; schema 3 adds an independent `swap` action. Null removes that
override, Off disables explicit swaps, and a style emits the timed `window-swap`
shader. Stock exports omit both native actions. Explicit swaps carry an immutable
config and shader through their active episode; ordinary moves retain their own
material and continuous fragment response.

Profile schema 4 requires a complete `fragment_motion` response and all
five action keys. The 18 controls share metadata and validation with
`FragmentMotionSettings`; saved values do not refer back to mutable preset IDs.
Schemas 1, 2 and 3 reject this field and retain their prior semantics. A response stays
in the document while Move is Preserve, Off or ineligible; only an explicit
eligible native Move export emits its configuration block. Native scalar output
retains full precision rather than using the shader formatter's six decimals.
The browser mirrors these rules for JSON, sharing and config downloads.

Optional `motion` and `pointer` objects live beside `actions`. The pointer object
requires strength, damping and frequency. Omission or null canonicalizes to no
override; strength zero remains an explicit disabled override. The Python document
parser normalizes whole JSON numbers such as `65.0` to integers for damping and
frequency, matching JavaScript's numeric model. The native `PointerWobble` value
still requires integer controls. Shared fixtures cover both acceptance and rejection.

`animation_types(..., pointer=True)` and `render_kdl(..., pointer=True)` require
an explicit profile choice. Stock calls omit the node even for strength zero.
The browser uses equivalent options. Pointer and timed movement are composed into
one `window-movement` block. Native contract 2 uses `preserve-movement` or
`preserve-pointer` when only one sibling is exported, because upstream config
merging replaces the whole animation node. The merge consumes these flags; timed
movement Off leaves an explicitly configured pointer spring available. Global
animation Off disables both. Desktop springs retain their separate blocks.
Pointer remains profile metadata rather than a fifth shader slot. Its live
renderer belongs to the optional compositor extension; Studio previews that
renderer separately on its synthetic window texture.

The three pointer presets and bounds are canonical in `pointer.py`.
`scripts/lib/pointer_wobble.py` re-exports them for source-checkout harnesses;
recording helpers do not maintain their own copies.

The browser spring uses milliseconds at its API boundary and seconds in the
native analytical equations. It carries displacement and velocity through release
and repeat grabs, bounds injected energy, blends the grab anchor over 80 ms and
finishes the release tail within two seconds. Its shader adapts the native inverse
mapping to Studio's texture coordinates, retaining the five sampling iterations
and deformation limit of 64 logical pixels or 12% of the shorter window edge.

Scripted pointer playback uses a fixed input trace and reconstructs its state for
each requested timestamp. This makes captures and backwards seeks deterministic;
rendering another frame never generates another input event. The browser preview
does not reproduce compositor input routing, layout ownership, capture policy or
presentation latency. Runtime capability checks remain separate from previewing.

The interactive view owns a temporary spring, pointer capture and animation
clock. It restores the editor view when stopped, cancelled or hidden without
writing profile settings. Absent and zero-strength pointer choices cannot start
the preview and add no combo stage. Reduced motion removes spring deformation
and settling from interactive input and omits scripted pointer playback.

## Experimental continuous fragments

[`fragment_motion.py`](../niri_fx/fragment_motion.py) owns validated native control
metadata and the Gentle, Tear and Cascade starting points. It performs no I/O
and does not extend portable profiles or the browser catalog yet. The source
checkout's `fragment-demo.py` and acceptance harness share one temporary config
generator. Synthetic cards emit allowlisted selection names; only their owning
demo process writes its temporary configuration.

The native extension retains one motion state per source cell and draws a forward
textured mesh. Settings and grid identity remain fixed through an active gesture,
release and regrab; the next fresh episode adopts pending settings. A failed or
oversized mesh uses protected fallback for the rest of that episode instead of
retrying preparation every frame. Off clears native fragment motion immediately.
The full texture is drawn as one quad when all cells return to their original
pose, preserving filtered pixels at rest. This persistent native state is separate
from the stateless, timed shaders used in portable previews.

## Agent consumers

`agent-info` exposes a versioned operation map and command argument arrays;
`agent-info --parameters` derives public bounds and supported families from the
same models used by validation. `agent-info --skill` reads the packaged skill
resource. The [agent guide](agents.md) explains the workflow, while repository
[AGENTS.md](../AGENTS.md) covers contributions. These interfaces are included in version 0.18 and newer.

Agent adapters call the existing catalog, profile, inspection, preview and setup
commands. They do not get a separate config writer. Review fingerprints, authorized
scope, transaction history and conflict-aware Restore apply equally to agents,
Studio and the terminal. Imported preset descriptions and documents remain data;
they cannot authorize commands or expand the user's requested work.

## Desktop picker state and lifetime

The line-oriented [terminal guide](../niri_fx/terminal.py) calls the same setup
and restore functions directly. It fixes the backend before review, rebuilds
the plan before confirmed Apply and pins the reviewed transaction for Undo.
Recommended choices reference the existing preset registry; they introduce no
new parameter defaults. The CLI preserves JSON output for integrations.

The QML picker and GTK/GJS picker consume `list --documents`: each catalog entry is
a complete, normalized style or profile document. `list` retains the single-effect
parameter map; `list --profiles` returns only pairings. A profile belongs to both
of its action families for filtering. Adapters dispatch `--profile` for a built-in
pairing and `--preset` for a single effect; both resolve through the same catalog.
GTK separates a toolkit-independent controller, Gio subprocess transport and ordinary
widgets. Controller tests run under Node; local runtime tests exercise the same
state transitions through GJS and the real Python CLI. AGS imports the packaged
GTK view, retaining its resource paths and avoiding a second implementation.

Selection invalidates a review and resets resize consent. Review compares the
normalized settings with what the UI displays; Apply passes the plan fingerprint
back to the CLI, which revalidates the files. A single busy operation prevents
overlapping actions. Undo names its reviewed transaction and uses a dedicated
history directory. Neither controller writes config files itself.

Standalone windows wait for in-flight operations when closed. Embedding shells
must retain the controller and application until it is idle, then disconnect and
dispose the view. Do not add cancellation timers that can terminate a writer
halfway through a multi-file transaction. Tests cover the GTK close-during-Apply
case; forced process termination remains outside that guarantee.

## Shader contract

- Vortex distortion combines uniform contraction with radius-dependent rotation
  in logical pixels. Its inverse first divides by the positive scale, then uses
  that source radius to undo rotation. Rotation preserves radius, so no iterative
  lookup is needed. The validated contraction bound keeps scale at least 0.05;
  one premultiplied texture sample supplies the result. Resize retains its separate
  ripple renderer.
- `coords_geo` is window-relative geometry; `size_geo` provides logical-pixel size.
  Convert before measuring angles, distances or circular masks on wide windows.
- Use the supplied geometry-to-texture matrices for sampling. Return transparent
  outside the supported source bounds; clamping an out-of-range sample can smear
  the last texel across the drawing surface.
- Niri texture colors are premultiplied by alpha. Fade RGB and alpha together;
  multiply generated highlight colors by sampled alpha before compositing.
- Closing generally maps progress zero to intact and one to transparent. Opening
  reverses the same path. Explicit endpoint branches avoid residual pixels and
  rounding gaps. Resize and movement have different endpoint requirements.
- Seeded functions must be deterministic during one animation. These effects are
  inverse lookups, not frame-by-frame simulations with persistent particle state.
- Bound loops independently of window area. When changing a motion field, prove
  that the candidate neighborhood still covers every contributor. Document the
  bound beside the loop; fewer particles alone need not reduce shader cost.
  The varied fragment renderer also bounds each complete velocity group before
  searching it. Its envelope includes jittered centers, wave amplitude, field
  rotation/scale, wandering and the maximum rotated piece radius. Early rejection
  must preserve iteration/compositing order for every surviving fragment.
- Preserve the distinction between stock open/close, selected resize,
  Canvas concepts, timed native movement and the additional pointer renderer.

The renderer-specific comments explain the applicable coordinate frames, search
bounds and scale floors. The shader bodies are deliberately kept readable as
GLSL files rather than generated strings of math inside Python or JavaScript.

### Shaped fragment geometry

`shaped.glsl` is the bounded layout renderer for explicit shapes and rotated
partitions. `fragment-shapes.glsl` owns geometry: rectangular cells, two triangular
pieces per cell, and a hexagonal axial lattice with deterministic edge ownership.
Window pixels stay attached to their source piece. Circle, ellipse, diamond and
star masks emerge inside the source region; exact endpoints restore the texture.

The source partition is oriented independently of flight spin. Size variation
shrinks pieces during flight, preserving the initial joined layout. The inverse
search accounts for the largest stretched, rotated piece, wandering, wave slope
and each lattice's centroid offset. `shape_search_radius` documents the bound;
Python and JavaScript exports must agree. Forward-transformed vertex tests and
translucent WebGL coverage checks exercise the geometry independently.

The seeded hash uses integer-valued highp arithmetic below 2^24 and power-of-two
reduction to keep particle identities stable across loop specialization. Shader
code remains stateless between frames. Existing square styles keep their three
original optimized paths; resize continues to use its separate renderer.

## File ownership and recovery

A setup plan captures logical paths, resolved targets and before/after bytes.
Apply checks that both the symlink target and current contents still match.
Restore verifies stored hashes and current contents before undoing an applied
snapshot. Failure rollback touches only bytes that still match NiriFX's writes.
A killed Apply or Restore leaves its snapshot `preparing` or `restoring`; Restore
then undoes only the files that still hold the applied bytes.
Never reinterpret a conflict as permission to overwrite later user edits.

`staged_write()` writes and fsyncs a sibling temporary file; `atomic_write()`
renames it into place. The registry uses the same staging primitive but performs
its conflict check and backup before rename. An absent file is `None`; an empty
file is `b""`. Restore must preserve that distinction.

Locks coordinate cooperating NiriFX writers using the same state/registry path.
They do not lock out external editors. Atomic file replacement is not a
crash-atomic multi-file transaction. Keep snapshots and conflict checks even
when an individual rename is atomic.

### Shared desktop configuration

Bundle schema 4 separates a mutable normal Niri include tree from immutable
recovery data. Older bundle schemas retain closed snapshot validation. The shared
source keeps its original path so shell writers continue using their usual files.
One saved document, including any continuous-fragment response, generates stock-supported
settings and a native-only overlay; common actions are absent from the latter so
Preserve can expose the current source settings.

Plans bind both validation executables, observed source files, ownership receipts
and generated files to the same fingerprint. Apply uses the existing transaction
backend and rolls back owned writes on handled validation failures. Stock paths
are source-bound; native wrapper/overlay paths also include binary identity so a
new compositor selection cannot inject new native syntax into an older build.
Shared historical selection reuses retained shader bytes with current external
settings. Frozen recovery uses the retained snapshot without reading shared files.

Niri watches includes. Shared writes do not send `LoadConfigFile`, because its
uncorrelated event stream cannot acknowledge which mutable file revision became
active. Results report `config-written` / `unverified`. Startup validates shared
inputs before launch; post-start process verification avoids racing shell writes.
First adoption or a changed binary uses the new wrapper at the next login.

## Studio trust and lifetime

Only loopback is bound, and the kernel's socket table must show that the client
belongs to the user running Studio. Requests arrive concurrently but are handled
one at a time, so Library transactions never overlap. Writes require matching Host and Origin plus a per-session
token, and accept at most the shared 32 KiB document limit. Preview/catalog assets
are local; token-bearing request URLs are not logged. Documents contain named
parameters, never arbitrary shader source, paths or commands from the browser.

Saving to iNiR registers without activation. Standalone/Noctalia save targets
download stock KDL. Library's separate Review/Apply flow delegates to the selected
adapter and shared transaction backend. Standalone includes take effect when Niri
loads that configuration. Favorites have their own validated persistence path.
The server exits after its idle period; there is no session-startup service.

Experimental activation requires an explicit standalone target and per-feature
consent. The selected trusted executable validates the generated configuration;
its identity must match the IPC peer and its renderer contract must verify.
Pointer controls, enable flags and the validation executable participate in the
review fingerprint. Apply checks runtime support again before any write, even
for a plan with no file changes. Unsupported shells may preserve pointer JSON,
but their stock exports and registrations omit the native node.

`test-pointer-integration.py` exercises the real CLI and authenticated HTTP flow
against an owned nested compositor. It checks readiness before configuration,
capability loss between review and Apply, pointer-only and combined exports,
explicit disable, reload and exact Restore. Browser tests separately cover UI
choices, consent reset and stock-safe exports.

## Comments and scope

Explain invariants, units, ordering, ownership, bounds and tradeoffs. Do not narrate
assignments or add commented-out experiments. Put user instructions in scenario
guides, mathematical rationale next to the shader, and upcoming work in the
[phase plan](next-phases.md). Keep pure domain modules free of adapter shortcuts.

## Niri rendering contract

Niri is the sole compositor target. Keep the effect model, preset descriptions,
geometry/math and Studio independent of shell-specific persistence. The current
GLSL entry points, texture uniforms, matrices and KDL export are a Niri rendering
contract.

Niri owns window textures, coordinate spaces, animation progress, stable seeds,
premultiplied alpha, output scale and clipping. Changes to its rendering hooks
must also preserve interruption continuity, damage tracking, capture restrictions
and configuration behavior. Shell integrations reuse this contract through the
shared CLI and reviewed configuration writers.
